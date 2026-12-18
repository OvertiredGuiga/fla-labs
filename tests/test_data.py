"""Offline integrity and reconciliation checks for the released Flamengo snapshot."""

import csv
import hashlib
import json
import sqlite3
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT / "scripts"))
from build_sqlite import (  # noqa: E402
    APPEARANCE_COLUMNS, CUP, EVENT_COLUMNS, LEAGUE, MATCH_COLUMNS,
    METRIC_COLUMNS, PLAYER_COLUMNS, SOURCE_COLUMNS, build_sqlite,
)


class InvalidInputTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.output = self.folder / "flamengo.sqlite"
        self.source = {
            "source_id": "test-source",
            "source_url": "https://example.test/matches",
            "competition": LEAGUE,
            "season": 2025,
            "license": "CC0-1.0",
            "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
            "coverage": {
                "expected_flamengo_matches": 1,
                "finished_flamengo_matches": 1,
                "unscored_flamengo_matches": 0,
                "status": "complete",
            },
        }
        self.row = dict(zip(MATCH_COLUMNS, (
            "test-match", "2025-05-01", LEAGUE, 2025, "Opponent", "Flamengo",
            1, 2, "away", "Opponent", 2, 1, "W", "test-source", self.source["source_url"],
        )))
        self.metric_sources = []
        self.write_fixture([self.row])

    def write_csv(self, filename, columns, rows):
        with (self.folder / filename).open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)

    def write_fixture(self, rows):
        (self.folder / "sources.json").write_text(json.dumps({
            "schema_version": 1, "sources": [self.source], "metric_sources": self.metric_sources,
        }), encoding="utf-8")
        self.write_csv("matches.csv", MATCH_COLUMNS, rows)

    def write_player_fixtures(self):
        player = dict(zip(PLAYER_COLUMNS, ("test-player", "Test Player", "Flamengo", self.row["source_url"])))
        appearance = {key: self.row[key] for key in ("match_id", "date", "competition", "opponent")}
        appearance.update(player, starter=1, captain=0, on_minute=0, on_stoppage_time="",
                          off_minute="", off_stoppage_time="")
        event = {key: appearance[key] for key in
                 ("match_id", "date", "competition", "team", "opponent", "player_id", "player", "source_url")}
        event.update(event_type="yellow_card", minute=40, stoppage_time="", credited_team="", related_player_id="")
        self.write_csv("players.csv", PLAYER_COLUMNS, [player])
        self.write_csv("player_appearances.csv", APPEARANCE_COLUMNS, [appearance])
        self.write_csv("player_events.csv", EVENT_COLUMNS, [event])
        return player, appearance, event

    def test_refuses_missing_and_invalid_scores(self):
        for value in ("", "-1", "1.5"):
            with self.subTest(value=value):
                self.write_fixture([dict(self.row, home_goals=value)])
                with self.assertRaisesRegex(ValueError, "home_goals"):
                    build_sqlite(self.folder)

    def test_refuses_wrong_side_result_opponent_and_relative_score(self):
        for column, value in (
            ("venue_side", "home"), ("result", "L"), ("opponent", "Flamengo"),
            ("goals_for", 1), ("goals_against", 2),
        ):
            with self.subTest(column=column):
                self.write_fixture([dict(self.row, **{column: value})])
                with self.assertRaisesRegex(ValueError, column):
                    build_sqlite(self.folder)

    def test_refuses_duplicate_id_and_fixture(self):
        self.write_fixture([self.row, self.row])
        with self.assertRaisesRegex(ValueError, "duplicate match_id"):
            build_sqlite(self.folder)
        self.write_fixture([self.row, dict(self.row, match_id="different-id")])
        with self.assertRaisesRegex(ValueError, "duplicate fixture"):
            build_sqlite(self.folder)

    def test_refuses_bad_provenance_and_noncanonical_team(self):
        for column, bad_value, message in (
            ("source_id", "unknown", "unknown source_id"),
            ("competition", "Different League", "disagrees with source"),
            ("away_team", "CR Flamengo", "exactly one team"),
            ("date", "2025-02-30", "YYYY-MM-DD"),
        ):
            with self.subTest(column=column):
                self.write_fixture([dict(self.row, **{column: bad_value})])
                with self.assertRaisesRegex(ValueError, message):
                    build_sqlite(self.folder)

    def test_refuses_false_coverage_counts(self):
        self.source["coverage"]["finished_flamengo_matches"] = 0
        self.write_fixture([self.row])
        with self.assertRaisesRegex(ValueError, "expected 0 finished matches, read 1"):
            build_sqlite(self.folder)

    def test_failed_rebuild_preserves_last_good_database(self):
        self.assertEqual(build_sqlite(self.folder), (1, 1))
        previous = self.output.read_bytes()
        self.write_fixture([dict(self.row, away_goals="")])
        with self.assertRaisesRegex(ValueError, "away_goals"):
            build_sqlite(self.folder)
        self.assertEqual(self.output.read_bytes(), previous)

    def test_sqlite_also_enforces_signed_result(self):
        build_sqlite(self.folder)
        with closing(sqlite3.connect(self.output)) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE matches SET result = 'L'")


    def test_optional_cup_validates_competition_and_rejects_reused_ids(self):
        key = "copa_do_brasil_matches.csv"
        self.write_csv(key, MATCH_COLUMNS, [dict(self.row, match_id="cup-match")])
        with self.assertRaisesRegex(ValueError, "competition must be"):
            build_sqlite(self.folder)
        self.write_csv(key, MATCH_COLUMNS, [dict(self.row, competition=CUP)])
        with self.assertRaisesRegex(ValueError, "distinct match IDs"):
            build_sqlite(self.folder)
        self.write_csv(key, MATCH_COLUMNS, [dict(self.row, competition=CUP, match_id="cup-match")])
        build_sqlite(self.folder)
        with closing(sqlite3.connect(self.output)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM matches").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM all_match_results").fetchone()[0], 2)


    def test_refuses_partial_player_files(self):
        self.write_player_fixtures()
        (self.folder / "player_events.csv").unlink()
        with self.assertRaisesRegex(ValueError, "missing companion player CSV"):
            build_sqlite(self.folder)

    def test_refuses_own_goal_credited_to_players_team(self):
        _, _, event = self.write_player_fixtures()
        self.write_csv("player_events.csv", EVENT_COLUMNS, [
            dict(event, event_type="own_goal", credited_team="Flamengo"),
        ])
        with self.assertRaisesRegex(ValueError, "invalid credited_team"):
            build_sqlite(self.folder)

    def test_refuses_metrics_without_explicit_scope_and_redistribution(self):
        self.write_player_fixtures()
        metric = dict(zip(METRIC_COLUMNS, (
            "test-match", "test-player", "test_metric", "1", "count",
            "metric-source", self.source["source_url"], "full_match",
        )))
        self.write_csv("player_metrics.csv", METRIC_COLUMNS, [metric])
        with self.assertRaisesRegex(ValueError, "not authorized"):
            build_sqlite(self.folder)
        license_source = {key: self.source[key] for key in (
            "source_url", "competition", "season", "license", "license_url",
        )}
        self.metric_sources = [dict(license_source, source_id="metric-source", redistribution_allowed=False)]
        self.write_fixture([self.row])
        with self.assertRaisesRegex(ValueError, "redistribution_allowed=true"):
            build_sqlite(self.folder)
        self.metric_sources[0]["redistribution_allowed"] = True
        self.write_fixture([self.row])
        self.write_csv("player_metrics.csv", METRIC_COLUMNS, [dict(metric, scope="")])
        with self.assertRaisesRegex(ValueError, "scope"):
            build_sqlite(self.folder)
        self.write_csv("player_metrics.csv", METRIC_COLUMNS, [dict(metric, value="NaN")])
        with self.assertRaisesRegex(ValueError, "expected a finite number"):
            build_sqlite(self.folder)
        self.write_csv("player_metrics.csv", METRIC_COLUMNS, [metric])
        self.assertEqual(build_sqlite(self.folder), (1, 2))
        with closing(sqlite3.connect(self.output)) as db:
            self.assertEqual(db.execute("SELECT metric, value, unit, scope FROM player_metrics").fetchone(),
                             ("test_metric", 1.0, "count", "full_match"))


class ReleasedSnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.db_file = Path(temp.name) / "flamengo.sqlite"
        cls.number_matches, cls.number_sources = build_sqlite(DATA, cls.db_file)
        cls.db = sqlite3.connect(cls.db_file)
        cls.addClassCleanup(cls.db.close)
        cls.db.row_factory = sqlite3.Row

    def test_exact_csv_jsonl_and_sqlite_parity(self):
        with (DATA / "matches.csv").open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            self.assertEqual(tuple(reader.fieldnames), MATCH_COLUMNS)
            csv_records = [
                {
                    key: int(value) if key in {
                        "season", "home_goals", "away_goals", "goals_for", "goals_against",
                    } else value
                    for key, value in row.items()
                }
                for row in reader
            ]
        json_records = [
            json.loads(line)
            for line in (DATA / "matches.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        sql_records = [dict(row) for row in self.db.execute("SELECT * FROM matches")]
        for records in (csv_records, json_records, sql_records):
            self.assertEqual(len(records), self.number_matches)
            self.assertEqual(len({row["match_id"] for row in records}), self.number_matches)
        by_id = lambda records: {row["match_id"]: row for row in records}
        self.assertEqual(by_id(csv_records), by_id(json_records))
        self.assertEqual(by_id(csv_records), by_id(sql_records))

    def test_integrity_and_metadata(self):
        self.assertEqual(tuple(self.db.execute("PRAGMA integrity_check").fetchone()), ("ok",))
        self.assertFalse(self.db.execute("PRAGMA foreign_key_check").fetchall())
        sqlite_rows = self.db.execute("SELECT * FROM sources").fetchall()
        self.assertEqual(len(sqlite_rows), self.number_sources)
        manifest = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
        source_metadata = manifest["sources"] + manifest.get("metric_sources", [])
        self.assertEqual({row["source_id"]: row for row in source_metadata},
                         {row["source_id"]: json.loads(row["metadata_json"]) for row in sqlite_rows})
        self.assertEqual(tuple(sqlite_rows[0].keys()), SOURCE_COLUMNS)
        for source in source_metadata:
            with self.subTest(source=source["source_id"]):
                if "raw_path" not in source:
                    continue
                raw = ROOT / source["raw_path"]
                self.assertTrue(raw.is_relative_to(DATA / "raw"))
                self.assertEqual(hashlib.sha256(raw.read_bytes()).hexdigest(), source["raw_sha256"])
                if source.get("upstream_blob_sha"):
                    blob = raw.read_bytes()
                    git_header = f"blob {len(blob)}\0".encode()
                    self.assertEqual(hashlib.sha1(git_header + blob).hexdigest(), source["upstream_blob_sha"])

    def test_2025_brasileirao_matches_cbf_aggregate(self):
        # Independent official check, not an additional source of redistributed records:
        # https://www.cbf.com.br/futebol-brasileiro/tabelas/campeonato-brasileiro/serie-a/2025
        summary = self.db.execute(
            """SELECT matches_played, wins, draws, losses,
                      goals_for, goals_against, goal_difference, points
               FROM season_summary WHERE competition = ? AND season = ?""",
            (LEAGUE, 2025),
        ).fetchone()
        self.assertIsNotNone(summary)
        self.assertEqual(tuple(summary), (38, 23, 10, 5, 78, 27, 51, 79))

    def test_brasileirao_2026_coverage_and_no_padded_fixtures(self):
        summary = self.db.execute(
            """SELECT expected_flamengo_matches, finished_flamengo_matches,
                      unscored_flamengo_matches, coverage_status
               FROM sources WHERE competition = ? AND season = ?""",
            (LEAGUE, 2026),
        ).fetchone()
        self.assertIsNotNone(summary)
        count = self.db.execute(
            "SELECT count(*) FROM matches WHERE competition = ? AND season = ?", (LEAGUE, 2026),
        ).fetchone()[0]
        self.assertEqual(summary["expected_flamengo_matches"], 38)
        self.assertEqual(count, summary["finished_flamengo_matches"])
        self.assertLessEqual(count, 38)
        if count < 38:
            self.assertEqual(summary["unscored_flamengo_matches"], 38 - count)
            self.assertIn("partial", summary["coverage_status"])

    def test_rank_is_recent_first_with_nonleague_points_unavailable(self):
        ranks = self.db.execute(
            """SELECT competition, season, match_rank, date, match_id
                 FROM recent_form ORDER BY competition, season, match_rank"""
        ).fetchall()
        self.assertEqual(len(ranks), self.number_matches)
        groups = Counter()
        last = {}
        for competition, season, rank, day, match_id in ranks:
            group = competition, season
            groups[group] += 1
            self.assertEqual(rank, groups[group])
            if group in last:
                self.assertGreater(last[group], (day, match_id))
            last[group] = day, match_id
        self.assertFalse(self.db.execute(
            "SELECT 1 FROM season_summary WHERE competition <> ? AND points IS NOT NULL",
            (LEAGUE,),
        ).fetchall())

    def test_world_cup_goal_reference_reproduces_match_scores(self):
        key = ("date", "competition", "home_team", "away_team")
        totals, known_matches = Counter(), set()
        match_rows = self.db.execute(
            "SELECT * FROM matches WHERE competition='FIFA Club World Cup' AND season=2025",
        ).fetchall()
        with (DATA / "world_cup_goals.csv").open(encoding="utf-8", newline="") as file:
            for goal in csv.DictReader(file):
                match = tuple(goal[column] for column in key)
                known_matches.add(match)
                totals[match, goal["scoring_team"]] += 1
        self.assertEqual(len(match_rows), 4)
        self.assertEqual(sum(totals.values()), 14)
        for row in match_rows:
            match = tuple(row[column] for column in key)
            self.assertIn(match, known_matches)
            for side in ("home", "away"):
                self.assertEqual(totals[match, row[f"{side}_team"]], row[f"{side}_goals"])

    def test_player_tables_export_and_coverage(self):
        player_path = DATA / "players.csv"
        if not player_path.is_file():
            self.assertEqual(self.db.execute("SELECT COUNT(*) FROM players").fetchone()[0], 0)
            return
        integer_columns = {
            "starter", "captain", "on_minute", "on_stoppage_time", "off_minute",
            "off_stoppage_time", "minute", "stoppage_time",
        }
        for table in ("players", "player_appearances", "player_events"):
            with self.subTest(table=table):
                with (DATA / f"{table}.csv").open(encoding="utf-8", newline="") as file:
                    csv_rows = [
                        tuple(int(value) if value and key in integer_columns else value or None
                              for key, value in row.items())
                        for row in csv.DictReader(file)
                    ]
                self.assertTrue(csv_rows)
                self.assertEqual(Counter(csv_rows),
                                 Counter(tuple(row) for row in self.db.execute(f"SELECT * FROM {table}")))
        coverage = json.loads((DATA / "player_coverage.json").read_text(encoding="utf-8"))["matches"]
        sql_coverage = {}
        for record in self.db.execute("SELECT * FROM player_coverage"):
            row = dict(record)
            sql_coverage[row.pop("match_id")] = row
        self.assertEqual(coverage, sql_coverage)
        self.assertTrue(all(row == {"appearances": "complete", "goals": "complete", "cards": "observed"}
                            for row in sql_coverage.values()))
        match_counts = self.db.execute(
            "SELECT match_id, SUM(starter) FROM player_appearances GROUP BY match_id",
        ).fetchall()
        self.assertEqual(len(match_counts), 4)
        self.assertTrue(all(row[1] == 11 for row in match_counts))
        # The only Flamengo own goal in the World Cup is credited against Flamengo.
        own_goal = self.db.execute(
            "SELECT player, credited_team, opponent FROM player_events WHERE event_type = 'own_goal'",
        ).fetchall()
        self.assertEqual(len(own_goal), 1)
        self.assertIn("PULGAR", own_goal[0]["player"].upper())
        self.assertNotEqual(own_goal[0]["credited_team"], "Flamengo")
        self.assertEqual(own_goal[0]["credited_team"], own_goal[0]["opponent"])
        scored = self.db.execute(
            """SELECT m.match_id, m.goals_for,
                      SUM(p.event_type IN ('goal','penalty_goal')) AS scored
                 FROM matches m JOIN player_events p USING(match_id)
                WHERE m.competition='FIFA Club World Cup' AND m.season=2025
                GROUP BY m.match_id, m.goals_for""",
        ).fetchall()
        self.assertEqual(len(scored), 4)
        self.assertTrue(all(row["goals_for"] == row["scored"] for row in scored))

    def test_copa_results_are_complete_csv_copy_with_separate_license(self):
        path = DATA / "copa_do_brasil_matches.csv"
        main_count = self.db.execute("SELECT count(*) FROM matches").fetchone()[0]
        if not path.is_file():
            self.assertEqual(self.db.execute("SELECT count(*) FROM all_match_results").fetchone()[0], main_count)
            return
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            self.assertEqual(tuple(reader.fieldnames), MATCH_COLUMNS)
            csv_rows = {row["match_id"]: row for row in reader}
        sql_rows = {
            row["match_id"]: {key: str(value) for key, value in dict(row).items()}
            for row in self.db.execute("SELECT * FROM copa_do_brasil_matches")
        }
        self.assertEqual(sql_rows, csv_rows)
        self.assertEqual(Counter(row["season"] for row in csv_rows.values()),
                         Counter({"2023": 10, "2024": 10, "2025": 4, "2026": 2}))
        self.assertFalse(self.db.execute("SELECT 1 FROM matches WHERE competition = ?", (CUP,)).fetchall())
        data = self.db.execute(
            """SELECT license, count(*) FROM all_match_results WHERE competition = ? GROUP BY license""", (CUP,),
        ).fetchall()
        self.assertEqual([tuple(row) for row in data], [("CC-BY-4.0", 26)])
        self.assertEqual(self.db.execute("SELECT count(*) FROM all_match_results").fetchone()[0], main_count+26)
        second_leg = self.db.execute(
            """SELECT result, goals_for, goals_against FROM copa_do_brasil_matches WHERE date='2025-08-06'"""
        ).fetchone()
        self.assertEqual(tuple(second_leg), ("W", 1, 0))

    def test_optional_layers_validate_coverage_and_exact_goals(self):
        if not (DATA / "brazil_player_sample.csv").is_file():
            return
        totals = {
            row["source_layer"]: tuple(row)[1:] for row in self.db.execute(
                """SELECT source_layer, count(*), count(DISTINCT match_id),
                          count(DISTINCT player_id), sum(goals)
                     FROM player_match_observations GROUP BY source_layer"""
            )
        }
        self.assertEqual(totals["brazilian-soccer-data"], (597, 38, 43, 78))
        self.assertEqual(totals["libertadores-final-wikipedia"], (14, 1, 14, 1))
        self.assertEqual(totals["openfootball-club-worldcup"], (65, 4, 24, 8))
        for row in self.db.execute(
            """SELECT b.match_id, sum(b.started) AS starters, sum(b.goals) AS player_goals,
                      min(m.goals_for) AS team_goals
                 FROM brazil_player_sample b JOIN matches m USING (match_id)
                GROUP BY b.match_id"""
        ):
            self.assertEqual(row["starters"], 11)
            self.assertEqual(row["player_goals"], row["team_goals"])
        aggregate_cards = self.db.execute(
            "SELECT sum(yellow_cards), sum(red_cards) FROM brazil_player_sample"
        ).fetchone()
        self.assertEqual(tuple(aggregate_cards), (78, 5))
        self.assertEqual(self.db.execute(
            "SELECT count(*) FROM libertadores_player_events_sample"
        ).fetchone()[0], 21)
        final = self.db.execute(
            """SELECT count(DISTINCT match_id), sum(recorded_yellow_cards), sum(yellow_cards),
                      count(on_field_minutes_including_stoppage), min(license)
                 FROM player_match_observations WHERE source_layer = 'libertadores-final-wikipedia'"""
        ).fetchone()
        self.assertEqual(tuple(final), (1, 3, None, 0, "CC-BY-SA-4.0"))

    def test_optional_layers_link_source_ids_without_expanding_coverage(self):
        if not (DATA / "brazil_player_sample.csv").is_file():
            return
        count = self.db.execute(
            "SELECT count(DISTINCT player_id) FROM player_match_observations"
        ).fetchone()[0]
        self.assertEqual(count, 43)
        for name, expected in (("jorginho", 3), ("danilo", 3), ("jorge-carrascal", 2)):
            coverage = self.db.execute(
                """SELECT count(DISTINCT competition) FROM player_match_observations WHERE player_id=?""",
                (f"flamengo-{name}",),
            ).fetchone()[0]
            self.assertEqual(coverage, expected)
        row = self.db.execute(
            """SELECT player_id, source_player_id, link_method FROM player_identity_links
                WHERE source_layer='brazilian-soccer-data' AND normalized_name='jorginho'"""
        ).fetchone()
        self.assertEqual(tuple(row), ("flamengo-jorginho", "305435", "exact_normalized_name_flamengo_2025"))
        row = self.db.execute(
            """SELECT player_id, source_player_id, link_method FROM player_identity_links
                WHERE source_layer='brazilian-soccer-data' AND normalized_name='saul niguez'"""
        ).fetchone()
        self.assertEqual(tuple(row), ("cbf-924966", "924966", "source_id_only"))

    def test_dossiers_rebuild_and_preserve_unknown_fields(self):
        path = DATA / "player_dossiers.jsonl"
        if not path.is_file():
            return
        from build_player_dossiers import write_dossiers

        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / path.name
            count = write_dossiers(self.db_file, DATA / "player_media.json", output)
            self.assertEqual(output.read_bytes(), path.read_bytes())
            self.assertEqual(count, self.db.execute("SELECT count(*) FROM players").fetchone()[0])
            by_id = {row["player_id"]: row for row in map(json.loads, output.read_text().splitlines())}
        self.assertEqual(len(by_id), 24)
        self.assertEqual(len(by_id["flamengo-jorginho"]["matches"]), 4)
        self.assertTrue(any(row["photo"] is None for row in by_id.values()))
        self.assertTrue(any(row["photo"] is not None for row in by_id.values()))
        for player in by_id.values():
            if player["photo"] is not None:
                self.assertTrue((ROOT / player["photo"]["local_path"]).is_file())
            days = [row["date"] for row in player["matches"]]
            self.assertEqual(days, sorted(days))
            for match in player["matches"]:
                for metric in ("passes", "assists", "shots", "xg", "yellow_cards", "red_cards"):
                    self.assertIsNone(match["stats"][metric])
                self.assertEqual(match["coverage"]["cards"], "observed")
                self.assertIsNotNone(match["observed_cards"])
        pulgar = by_id["flamengo-erick-pulgar"]
        against_bayern = next(match for match in pulgar["matches"] if "Bayern" in match["opponent"])
        self.assertEqual(against_bayern["stats"]["goals"], 0)
        self.assertEqual(against_bayern["stats"]["own_goals"], 1)

    def test_player_metrics_missing_not_invented(self):
        path = DATA / "player_metrics.csv"
        if not path.is_file():
            self.assertEqual(self.db.execute("SELECT COUNT(*) FROM player_metrics").fetchone()[0], 0)

    def test_participation_counts_and_team_denominators_are_scoped(self):
        if not (DATA / "brazil_player_sample.csv").is_file():
            return
        sql = (ROOT / "examples" / "player_participation.sql").read_text(encoding="utf-8")
        result = self.db.execute(sql).fetchall()
        jorginho = {r["competition"]: r for r in result if r["player_id"] == "flamengo-jorginho"}
        expected = {
            LEAGUE: (18, 38, 38, 1, 47.37),
            "Copa Libertadores": (1, 1, 13, 0, 100.0),
            "FIFA Club World Cup": (4, 4, 4, 1, 100.0),
        }
        self.assertEqual(set(jorginho), set(expected))
        for competition, values in expected.items():
            with self.subTest(competition=competition):
                self.assertEqual(
                    tuple(jorginho[competition][col] for col in (
                        "observed_player_games", "scope_team_games", "campaign_team_games_in_results",
                        "has_full_campaign_player_coverage", "observed_share_in_scope_pct",
                    )), values,
                )
        self.assertEqual({r["competition"] for r in result if r["player_id"] == "cbf-924966"}, {LEAGUE})
        copa = [r for r in result if r["competition"] == CUP]
        if (DATA / "copa_do_brasil_matches.csv").is_file():
            self.assertEqual({r["season"]: r["campaign_team_games_in_results"] for r in copa},
                             {2023: 10, 2024: 10, 2025: 4, 2026: 2})
        for r in copa:
            self.assertEqual(r["row_kind"], "no_player_data")
            for col in ("player_id", "observed_player_games", "scope_team_games",
                        "has_full_campaign_player_coverage", "observed_share_in_scope_pct"):
                self.assertIsNone(r[col])
        no_2026_players = [r for r in result if r["competition"] == LEAGUE and r["season"] == 2026]
        self.assertEqual(len(no_2026_players), 1)
        self.assertEqual(no_2026_players[0]["campaign_team_games_in_results"], 28)
        self.assertEqual(no_2026_players[0]["team_calendar_coverage"], "partial")
        self.assertIsNone(no_2026_players[0]["observed_player_games"])

    def test_sql_examples_execute(self):
        examples = {path.stem: path for path in (ROOT / "examples").glob("*.sql")}
        self.assertTrue({"season_summary", "recent_form", "head_to_head"} <= examples.keys())
        for name, path in examples.items():
            with self.subTest(name=name):
                query = path.read_text(encoding="utf-8")
                cursor = self.db.execute(query)
                self.assertIsNotNone(cursor.description)
                cursor.fetchall()


if __name__ == "__main__":
    unittest.main()
