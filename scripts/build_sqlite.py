#!/usr/bin/env python3
"""Validate a Flamengo snapshot and rebuild the SQLite distribution."""

import argparse
import csv
import json
import math
import os
import re
import sqlite3
import sys
import tempfile
import unicodedata
from collections import Counter
from contextlib import closing
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
TEAM = "Flamengo"
LEAGUE = "Brasileirão Série A"
CUP = "Copa do Brasil"
MATCH_COLUMNS = (
    "match_id", "date", "competition", "season", "home_team", "away_team",
    "home_goals", "away_goals", "venue_side", "opponent", "goals_for",
    "goals_against", "result", "source_id", "source_url",
)
SOURCE_COLUMNS = (
    "source_id", "source_url", "competition", "season", "license", "license_url",
    "upstream_path", "raw_path", "raw_sha256", "upstream_blob_sha", "upstream_commit",
    "expected_flamengo_matches", "finished_flamengo_matches", "unscored_flamengo_matches",
    "first_match_date", "last_match_date", "coverage_status", "metadata_json",
)
PLAYER_COLUMNS = (
    "player_id", "player", "team", "source_url",
)
APPEARANCE_COLUMNS = (
    "match_id", "date", "competition", "team", "opponent", "player_id", "player",
    "starter", "captain", "on_minute", "on_stoppage_time",
    "off_minute", "off_stoppage_time", "source_url",
)
EVENT_COLUMNS = (
    "match_id", "date", "competition", "team", "opponent", "player_id", "player",
    "event_type", "minute", "stoppage_time", "credited_team", "related_player_id", "source_url",
)
COVERAGE_COLUMNS = ("match_id", "appearances", "goals", "cards")
METRIC_COLUMNS = (
    "match_id", "player_id", "metric", "value", "unit", "source_id", "source_url", "scope",
)
BRAZIL_COLUMNS = (
    "match_id", "date", "competition", "season", "team", "opponent", "source_match_code",
    "cbf_player_id", "shirt_number", "player_name", "player_label_source", "started",
    "on_field_minutes_including_stoppage", "goals", "yellow_cards", "red_cards",
)
LIBERTADORES_COLUMNS = EVENT_COLUMNS + ("verification_url",)
IDENTITY_COLUMNS = (
    "source_layer", "source_player_id", "player_id", "player_name", "normalized_name", "link_method",
)
BRAZIL_LAYER = "brazilian-soccer-data"
LIBERTADORES_LAYER = "libertadores-final-wikipedia"
WORLD_LAYER = "openfootball-club-worldcup"
GOAL_EVENTS = {"goal", "penalty_goal", "own_goal"}
EVENT_TYPES = GOAL_EVENTS | {"yellow_card", "red_card", "substitution_in", "substitution_out"}
SCHEMA = """
PRAGMA user_version = 4;
CREATE TABLE sources (
    source_id TEXT NOT NULL PRIMARY KEY,
    source_url TEXT NOT NULL,
    competition TEXT NOT NULL,
    season INTEGER NOT NULL,
    license TEXT NOT NULL,
    license_url TEXT NOT NULL,
    upstream_path TEXT,
    raw_path TEXT,
    raw_sha256 TEXT,
    upstream_blob_sha TEXT,
    upstream_commit TEXT,
    expected_flamengo_matches INTEGER CHECK (expected_flamengo_matches >= 0),
    finished_flamengo_matches INTEGER CHECK (finished_flamengo_matches >= 0),
    unscored_flamengo_matches INTEGER CHECK (unscored_flamengo_matches >= 0),
    first_match_date TEXT,
    last_match_date TEXT,
    coverage_status TEXT,
    metadata_json TEXT NOT NULL,
    UNIQUE (source_id, competition, season)
);
CREATE TABLE matches (
    match_id TEXT NOT NULL PRIMARY KEY,
    date TEXT NOT NULL,
    competition TEXT NOT NULL,
    season INTEGER NOT NULL,
    home_team TEXT NOT NULL,
    away_team TEXT NOT NULL,
    home_goals INTEGER NOT NULL CHECK (typeof(home_goals) = 'integer' AND home_goals >= 0),
    away_goals INTEGER NOT NULL CHECK (typeof(away_goals) = 'integer' AND away_goals >= 0),
    venue_side TEXT NOT NULL CHECK (venue_side IN ('home','away')),
    opponent TEXT NOT NULL,
    goals_for INTEGER NOT NULL CHECK (typeof(goals_for) = 'integer' AND goals_for >= 0),
    goals_against INTEGER NOT NULL CHECK (typeof(goals_against) = 'integer' AND goals_against >= 0),
    result TEXT NOT NULL CHECK (result IN ('W','D','L')),
    source_id TEXT NOT NULL,
    source_url TEXT NOT NULL,
    UNIQUE (date, competition, season, home_team, away_team),
    FOREIGN KEY (source_id, competition, season) REFERENCES sources (source_id, competition, season),
    CHECK (
        (venue_side = 'home' AND home_team = 'Flamengo' AND away_team <> 'Flamengo'
            AND opponent = away_team AND goals_for = home_goals AND goals_against = away_goals)
        OR (venue_side = 'away' AND away_team = 'Flamengo' AND home_team <> 'Flamengo'
            AND opponent = home_team AND goals_for = away_goals AND goals_against = home_goals)
    ),
    CHECK (result = CASE WHEN goals_for > goals_against THEN 'W'
                         WHEN goals_for < goals_against THEN 'L' ELSE 'D' END)
);
CREATE TABLE copa_do_brasil_matches (
    match_id TEXT NOT NULL PRIMARY KEY,
    date TEXT NOT NULL,
    competition TEXT NOT NULL CHECK (competition = 'Copa do Brasil'),
    season INTEGER NOT NULL,
    home_team TEXT NOT NULL,
    away_team TEXT NOT NULL,
    home_goals INTEGER NOT NULL CHECK (typeof(home_goals) = 'integer' AND home_goals >= 0),
    away_goals INTEGER NOT NULL CHECK (typeof(away_goals) = 'integer' AND away_goals >= 0),
    venue_side TEXT NOT NULL CHECK (venue_side IN ('home','away')),
    opponent TEXT NOT NULL,
    goals_for INTEGER NOT NULL CHECK (typeof(goals_for) = 'integer' AND goals_for >= 0),
    goals_against INTEGER NOT NULL CHECK (typeof(goals_against) = 'integer' AND goals_against >= 0),
    result TEXT NOT NULL CHECK (result IN ('W','D','L')),
    source_id TEXT NOT NULL,
    source_url TEXT NOT NULL,
    UNIQUE (date, competition, season, home_team, away_team),
    CHECK (
        (venue_side = 'home' AND home_team = 'Flamengo' AND away_team <> 'Flamengo'
            AND opponent = away_team AND goals_for = home_goals AND goals_against = away_goals)
        OR (venue_side = 'away' AND away_team = 'Flamengo' AND home_team <> 'Flamengo'
            AND opponent = home_team AND goals_for = away_goals AND goals_against = home_goals)
    ),
    CHECK (result = CASE WHEN goals_for > goals_against THEN 'W'
                         WHEN goals_for < goals_against THEN 'L' ELSE 'D' END)
);
CREATE VIEW all_match_results AS
SELECT m.*, 'matches' AS source_dataset, s.license, s.license_url
  FROM matches AS m JOIN sources AS s USING (source_id)
UNION ALL
SELECT c.*, 'copa_do_brasil_matches', 'CC-BY-4.0', 'https://creativecommons.org/licenses/by/4.0/'
  FROM copa_do_brasil_matches AS c;
CREATE INDEX cup_matches_lookups ON copa_do_brasil_matches(season, date DESC, match_id DESC);
CREATE INDEX matches_lookups ON matches(competition, season, date DESC, match_id DESC);
CREATE INDEX matches_by_source ON matches(source_id);
CREATE TABLE players (
    player_id TEXT NOT NULL PRIMARY KEY, player TEXT NOT NULL,
    team TEXT NOT NULL CHECK (team = 'Flamengo'), source_url TEXT NOT NULL
);
CREATE TABLE player_appearances (
    match_id TEXT NOT NULL REFERENCES matches(match_id), date TEXT NOT NULL,
    competition TEXT NOT NULL, team TEXT NOT NULL CHECK (team = 'Flamengo'),
    opponent TEXT NOT NULL, player_id TEXT NOT NULL REFERENCES players(player_id), player TEXT NOT NULL,
    starter INTEGER NOT NULL CHECK (starter IN (0,1)),
    captain INTEGER NOT NULL CHECK (captain IN (0,1)),
    on_minute INTEGER CHECK (on_minute >= 0),
    on_stoppage_time INTEGER CHECK (on_stoppage_time IS NULL OR (on_stoppage_time >= 0 AND on_minute IS NOT NULL)),
    off_minute INTEGER CHECK (off_minute >= 0),
    off_stoppage_time INTEGER CHECK (off_stoppage_time IS NULL OR (off_stoppage_time >= 0 AND off_minute IS NOT NULL)),
    source_url TEXT NOT NULL, PRIMARY KEY (match_id, player_id)
);
CREATE TABLE player_events (
    match_id TEXT NOT NULL REFERENCES matches(match_id), date TEXT NOT NULL,
    competition TEXT NOT NULL, team TEXT NOT NULL CHECK (team = 'Flamengo'),
    opponent TEXT NOT NULL, player_id TEXT NOT NULL REFERENCES players(player_id), player TEXT NOT NULL,
    event_type TEXT NOT NULL CHECK (event_type IN (
      'goal','penalty_goal','own_goal','yellow_card','red_card','substitution_in','substitution_out'
    )),
    minute INTEGER NOT NULL CHECK (minute >= 0),
    stoppage_time INTEGER CHECK (stoppage_time >= 0), credited_team TEXT,
    related_player_id TEXT REFERENCES players(player_id), source_url TEXT NOT NULL
);
CREATE UNIQUE INDEX player_event_identity ON player_events(
    match_id, player_id, event_type, minute, coalesce(stoppage_time, -1),
    coalesce(related_player_id, '')
);
CREATE INDEX player_events_by_player ON player_events(player_id, event_type, match_id);
CREATE INDEX player_appearances_by_player ON player_appearances(player_id, match_id);
CREATE TABLE player_coverage (
    match_id TEXT NOT NULL PRIMARY KEY REFERENCES matches(match_id),
    appearances TEXT, goals TEXT, cards TEXT
);
CREATE TABLE player_metrics (
    match_id TEXT NOT NULL REFERENCES matches(match_id),
    player_id TEXT NOT NULL REFERENCES players(player_id),
    metric TEXT NOT NULL, value REAL NOT NULL, unit TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES sources(source_id), source_url TEXT NOT NULL, scope TEXT NOT NULL,
    PRIMARY KEY (match_id, player_id, metric, source_id, scope)
);
CREATE TABLE brazil_player_sample (
    match_id TEXT NOT NULL REFERENCES matches(match_id), date TEXT NOT NULL,
    competition TEXT NOT NULL, season INTEGER NOT NULL, team TEXT NOT NULL,
    opponent TEXT NOT NULL, source_match_code TEXT NOT NULL, cbf_player_id TEXT NOT NULL,
    shirt_number INTEGER NOT NULL, player_name TEXT NOT NULL, player_label_source TEXT NOT NULL,
    started INTEGER NOT NULL CHECK (started IN (0,1)),
    on_field_minutes_including_stoppage INTEGER NOT NULL CHECK (on_field_minutes_including_stoppage >= 0),
    goals INTEGER NOT NULL CHECK (goals >= 0), yellow_cards INTEGER NOT NULL CHECK (yellow_cards >= 0),
    red_cards INTEGER NOT NULL CHECK (red_cards >= 0), PRIMARY KEY (match_id, cbf_player_id)
);
CREATE TABLE libertadores_player_events_sample (
    match_id TEXT NOT NULL REFERENCES matches(match_id), date TEXT NOT NULL, competition TEXT NOT NULL,
    team TEXT NOT NULL, opponent TEXT NOT NULL, player_id TEXT NOT NULL, player TEXT NOT NULL,
    event_type TEXT NOT NULL, minute INTEGER NOT NULL CHECK (minute >= 0), stoppage_time INTEGER,
    credited_team TEXT, related_player_id TEXT, source_url TEXT NOT NULL, verification_url TEXT NOT NULL
);
CREATE TABLE player_source_identities (
    source_layer TEXT NOT NULL, source_player_id TEXT NOT NULL, player_id TEXT NOT NULL,
    player_name TEXT NOT NULL, normalized_name TEXT NOT NULL, link_method TEXT NOT NULL,
    PRIMARY KEY (source_layer, source_player_id)
);
CREATE INDEX player_source_by_player ON player_source_identities(player_id);
CREATE VIEW player_identity_links AS SELECT * FROM player_source_identities;
CREATE VIEW player_match_observations AS
WITH wc_events AS (
    SELECT match_id, player_id,
           SUM(event_type IN ('goal','penalty_goal')) AS goals,
           SUM(event_type = 'own_goal') AS own_goals,
           SUM(event_type = 'yellow_card') AS yellows,
           SUM(event_type = 'red_card') AS reds
      FROM player_events GROUP BY match_id, player_id
), libertadores_observed AS (
    SELECT match_id, player_id, MAX(player) AS player, MAX(source_url) AS source_url,
           MAX(verification_url) AS verification_url, MAX(event_type = 'starter') AS started,
           SUM(event_type IN ('goal','penalty_goal')) AS goals,
           SUM(event_type = 'yellow_card') AS yellows,
           SUM(event_type = 'red_card') AS reds
      FROM libertadores_player_events_sample GROUP BY match_id, player_id
)
SELECT a.player_id, a.player AS player_name, a.player_id AS source_player_id,
       m.match_id, m.date, m.competition, m.season, m.opponent,
       'openfootball-club-worldcup' AS source_layer, a.source_url,
       NULL AS verification_url, 'CC0-1.0' AS license,
       'https://creativecommons.org/publicdomain/zero/1.0/' AS license_url,
       'fifa-club-world-cup-2025' AS coverage_scope, a.starter AS started,
       NULL AS on_field_minutes_including_stoppage,
       CASE WHEN c.goals = 'complete' THEN COALESCE(e.goals,0) END AS goals,
       CASE WHEN c.goals = 'complete' THEN COALESCE(e.own_goals,0) END AS own_goals,
       CASE WHEN c.cards = 'complete' THEN COALESCE(e.yellows,0) END AS yellow_cards,
       CASE WHEN c.cards = 'complete' THEN COALESCE(e.reds,0) END AS red_cards,
       CASE WHEN c.cards IN ('complete','observed','partial') THEN COALESCE(e.yellows,0) END AS recorded_yellow_cards,
       CASE WHEN c.cards IN ('complete','observed','partial') THEN COALESCE(e.reds,0) END AS recorded_red_cards,
       c.appearances AS appearance_coverage, c.goals AS goal_coverage, c.cards AS card_coverage
  FROM player_appearances a JOIN matches m USING (match_id)
  LEFT JOIN player_coverage c USING (match_id) LEFT JOIN wc_events e ON e.match_id=a.match_id AND e.player_id=a.player_id
UNION ALL
SELECT i.player_id, b.player_name, b.cbf_player_id, b.match_id, b.date, b.competition, b.season, b.opponent,
       'brazilian-soccer-data', 'https://doi.org/10.5281/zenodo.15207727',
       'https://www.cbf.com.br/futebol-brasileiro/tabelas/campeonato-brasileiro/serie-a/2025',
       'CC-BY-4.0', 'https://creativecommons.org/licenses/by/4.0/', 'brasileirao-serie-a-2025',
       b.started, b.on_field_minutes_including_stoppage, b.goals, NULL, b.yellow_cards, b.red_cards,
       b.yellow_cards, b.red_cards, 'complete', 'complete', 'complete'
  FROM brazil_player_sample b JOIN player_source_identities i
    ON i.source_layer='brazilian-soccer-data' AND i.source_player_id=b.cbf_player_id
UNION ALL
SELECT l.player_id, l.player, l.player_id, m.match_id, m.date, m.competition, m.season, m.opponent,
       'libertadores-final-wikipedia', l.source_url, l.verification_url,
       'CC-BY-SA-4.0', 'https://creativecommons.org/licenses/by-sa/4.0/', 'libertadores-2025-final-only',
       l.started, NULL, l.goals, NULL, NULL, NULL, l.yellows, l.reds, 'complete', 'complete', 'observed'
  FROM libertadores_observed l JOIN matches m USING (match_id);
CREATE VIEW season_summary AS
SELECT competition, season,
       count(*) AS matches_played,
       sum(result = 'W') AS wins,
       sum(result = 'D') AS draws,
       sum(result = 'L') AS losses,
       sum(goals_for) AS goals_for,
       sum(goals_against) AS goals_against,
       sum(goals_for - goals_against) AS goal_difference,
       CASE WHEN competition = 'Brasileirão Série A'
            THEN sum(CASE result WHEN 'W' THEN 3 WHEN 'D' THEN 1 ELSE 0 END)
       END AS points
  FROM matches
 GROUP BY competition, season;
CREATE VIEW recent_form AS
SELECT m.*, row_number() OVER (
    PARTITION BY competition, season ORDER BY date DESC, match_id DESC
) AS match_rank
FROM matches AS m;
"""


def nonempty(value, label):
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{label}: expected nonempty trimmed text")
    return value


def integer(value, label):
    if isinstance(value, bool) or not (
        isinstance(value, int) or isinstance(value, str) and re.fullmatch(r"[0-9]+", value)
    ):
        raise ValueError(f"{label}: expected a nonnegative integer")
    result = int(value)
    if not 0 <= result <= 2**63 - 1:
        raise ValueError(f"{label}: outside SQLite integer range")
    return result


def season_year(value, label):
    result = integer(value, label)
    if not 1000 <= result <= 9999:
        raise ValueError(f"{label}: expected a four-digit year")
    return result


def iso_date(value, label):
    value = nonempty(value, label)
    try:
        if date.fromisoformat(value).isoformat() == value:
            return value
    except ValueError:
        pass
    raise ValueError(f"{label}: expected a date written as YYYY-MM-DD")


def http_url(value, label):
    value = nonempty(value, label)
    parts = urlsplit(value)
    if parts.scheme not in ("https", "http") or not parts.hostname or parts.username is not None:
        raise ValueError(f"{label}: expected a public HTTP(S) reference URL")
    return value


def read_sources(path, key="sources", allow_empty=False):
    with path.open(encoding="utf-8") as handle:
        registry = json.load(handle)
    if not isinstance(registry, dict) or type(registry.get("schema_version")) is not int or registry["schema_version"] != 1:
        raise ValueError("sources.json: expected schema_version=1")
    entries = registry.get(key, [] if allow_empty else None)
    if not isinstance(entries, list) or not entries and not allow_empty:
        raise ValueError(f"sources.json: expected a {'possibly empty' if allow_empty else 'nonempty'} {key} list")
    sources = {}
    for index, raw in enumerate(entries, start=1):
        label = f"sources.json {key} item {index}"
        if not isinstance(raw, dict):
            raise ValueError(f"{label}: expected an object")
        source_id = nonempty(raw.get("source_id"), f"{label}.source_id")
        if source_id in sources:
            raise ValueError(f"{label}: duplicate source_id {source_id!r}")
        label += f" ({source_id})"
        if key == "metric_sources" and raw.get("redistribution_allowed") is not True:
            raise ValueError(f"{label}: metric source requires redistribution_allowed=true")
        coverage = raw.get("coverage", {})
        if not isinstance(coverage, dict):
            raise ValueError(f"{label}.coverage: expected an object")
        row = {
            "source_id": source_id,
            "source_url": http_url(raw.get("source_url"), f"{label}.source_url"),
            "competition": nonempty(raw.get("competition"), f"{label}.competition"),
            "season": season_year(raw.get("season"), f"{label}.season"),
            "license": nonempty(raw.get("license"), f"{label}.license"),
            "license_url": http_url(raw.get("license_url"), f"{label}.license_url"),
            "metadata_json": json.dumps(raw, ensure_ascii=False, sort_keys=True, allow_nan=False),
        }
        for key in ("upstream_path", "raw_path", "raw_sha256", "upstream_blob_sha", "upstream_commit"):
            row[key] = nonempty(raw[key], f"{label}.{key}") if raw.get(key) is not None else None
        for key in ("expected_flamengo_matches", "finished_flamengo_matches", "unscored_flamengo_matches"):
            row[key] = integer(coverage[key], f"{label}.{key}") if coverage.get(key) is not None else None
        for key in ("first_match_date", "last_match_date"):
            row[key] = iso_date(coverage[key], f"{label}.{key}") if coverage.get(key) is not None else None
        row["coverage_status"] = (
            nonempty(coverage["status"], f"{label}.status") if coverage.get("status") is not None else None
        )
        expected, finished, unscored = (row[key] for key in SOURCE_COLUMNS[11:14])
        if expected is not None and finished is not None and finished > expected:
            raise ValueError(f"{label}: finished count exceeds expected count")
        if expected is not None and finished is not None and unscored is not None and finished + unscored > expected:
            raise ValueError(f"{label}: finished and unscored counts exceed expected count")
        sources[source_id] = row
    return sources


def read_matches(path, sources, expected_competition=None):
    rows, ids, fixtures = [], set(), set()
    counts = Counter()
    observed_bounds = {}
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        if tuple(reader.fieldnames or ()) != MATCH_COLUMNS:
            raise ValueError(f"{path.name}: header does not match the declared schema")
        for row in reader:
            label = f"{path.name} row {reader.line_num}"
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{label}: incorrect number of columns")
            for key in MATCH_COLUMNS:
                if key in ("home_goals", "away_goals", "goals_for", "goals_against"):
                    row[key] = integer(row[key], f"{label}.{key}")
                elif key == "season":
                    row[key] = season_year(row[key], f"{label}.{key}")
                elif key == "date":
                    row[key] = iso_date(row[key], f"{label}.{key}")
                elif key == "source_url":
                    row[key] = http_url(row[key], f"{label}.{key}")
                else:
                    row[key] = nonempty(row[key], f"{label}.{key}")
            match_id = row["match_id"]
            if match_id in ids:
                raise ValueError(f"{label}: duplicate match_id {match_id!r}")
            ids.add(match_id)
            fixture = tuple(row[key] for key in ("date", "competition", "season", "home_team", "away_team"))
            if fixture in fixtures:
                raise ValueError(f"{label}: duplicate fixture {fixture!r}")
            fixtures.add(fixture)
            source_id = row["source_id"]
            if expected_competition is not None and row["competition"] != expected_competition:
                raise ValueError(f"{label}: competition must be {expected_competition!r}")
            if sources is not None:
                source = sources.get(source_id)
                if source is None:
                    raise ValueError(f"{label}: unknown source_id {source_id!r}")
                if (row["competition"], row["season"]) != (source["competition"], source["season"]):
                    raise ValueError(f"{label}: competition or season disagrees with source {source_id!r}")
            is_home = row["home_team"] == TEAM
            is_away = row["away_team"] == TEAM
            if is_home == is_away:
                raise ValueError(f"{label}: exactly one team must be {TEAM!r}")
            side = "home" if is_home else "away"
            other = "away" if is_home else "home"
            opponent = row[f"{other}_team"]
            goals_for, goals_against = row[f"{side}_goals"], row[f"{other}_goals"]
            result = "W" if goals_for > goals_against else "L" if goals_for < goals_against else "D"
            for key, expected in (
                ("venue_side", side), ("opponent", opponent), ("goals_for", goals_for),
                ("goals_against", goals_against), ("result", result),
            ):
                if row[key] != expected:
                    raise ValueError(f"{label}.{key}: expected {expected!r}, got {row[key]!r}")
            counts[source_id] += 1
            day = row["date"]
            first, last = observed_bounds.get(source_id, (day, day))
            observed_bounds[source_id] = (min(first, day), max(last, day))
            rows.append(row)
    if not rows:
        raise ValueError(f"{path.name}: no finished matches")
    for source_id, source in (sources or {}).items():
        finished = source["finished_flamengo_matches"]
        if finished is not None and counts[source_id] != finished:
            raise ValueError(f"{source_id}: expected {finished} finished matches, read {counts[source_id]}")
        # Dates in source coverage may describe only finished rows or all upstream fixtures.
        if source_id in observed_bounds:
            first, last = observed_bounds[source_id]
            if source["first_match_date"] and first < source["first_match_date"]:
                raise ValueError(f"{source_id}: match predates declared coverage")
            if source["last_match_date"] and last > source["last_match_date"]:
                raise ValueError(f"{source_id}: match exceeds declared coverage")
    return rows


def auxiliary_rows(path, columns):
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        if tuple(reader.fieldnames or ()) != columns:
            raise ValueError(f"{path.name}: header does not match the declared schema")
        for row in reader:
            label = f"{path.name} row {reader.line_num}"
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{label}: incorrect number of columns")
            yield label, row


def optional_int(row, key, label):
    return integer(row[key], f"{label}.{key}") if row[key] != "" else None


def read_players(data_dir, matches):
    files = {
        "players": (data_dir / "players.csv", PLAYER_COLUMNS),
        "player_appearances": (data_dir / "player_appearances.csv", APPEARANCE_COLUMNS),
        "player_events": (data_dir / "player_events.csv", EVENT_COLUMNS),
    }
    found = [path for path, _ in files.values() if path.is_file()]
    if not found:
        return [], [], []
    if len(found) != len(files):
        missing = ", ".join(path.name for path, _ in files.values() if not path.is_file())
        raise ValueError(f"missing companion player CSV: {missing}")
    players, appearances, events = {}, [], []
    appeared, logged = set(), set()
    for label, row in auxiliary_rows(*files["players"]):
        for key in ("player_id", "player", "team"):
            row[key] = nonempty(row[key], f"{label}.{key}")
        row["source_url"] = http_url(row["source_url"], f"{label}.source_url")
        if row["team"] != TEAM or row["player_id"] in players:
            raise ValueError(f"{label}: expected unique Flamengo player_id")
        players[row["player_id"]] = row
    for table, collection in (("player_appearances", appearances), ("player_events", events)):
        for label, row in auxiliary_rows(*files[table]):
            match, player = matches.get(row["match_id"]), players.get(row["player_id"])
            if match is None or player is None:
                raise ValueError(f"{label}: unknown match_id or player_id")
            for key in ("date", "competition", "opponent"):
                if row[key] != match[key]:
                    raise ValueError(f"{label}.{key}: disagrees with match {row['match_id']!r}")
            if row["team"] != TEAM or row["player"] != player["player"]:
                raise ValueError(f"{label}: team or player name disagrees with players.csv")
            row["source_url"] = http_url(row["source_url"], f"{label}.source_url")
            if table == "player_appearances":
                identity = row["match_id"], row["player_id"]
                if identity in appeared:
                    raise ValueError(f"{label}: duplicate player appearance")
                appeared.add(identity)
                for key in ("starter", "captain"):
                    row[key] = integer(row[key], f"{label}.{key}")
                    if row[key] not in (0, 1):
                        raise ValueError(f"{label}.{key}: expected 0 or 1")
                for key in ("on_minute", "on_stoppage_time", "off_minute", "off_stoppage_time"):
                    row[key] = optional_int(row, key, label)
                for side in ("on", "off"):
                    if row[f"{side}_stoppage_time"] is not None and row[f"{side}_minute"] is None:
                        raise ValueError(f"{label}: stoppage time requires a main minute")
            else:
                event = row["event_type"]
                if event not in EVENT_TYPES:
                    raise ValueError(f"{label}: unknown event_type {event!r}")
                row["minute"] = integer(row["minute"], f"{label}.minute")
                row["stoppage_time"] = optional_int(row, "stoppage_time", label)
                row["credited_team"] = row["credited_team"] or None
                row["related_player_id"] = row["related_player_id"] or None
                if row["related_player_id"] is not None and row["related_player_id"] not in players:
                    raise ValueError(f"{label}: unknown related_player_id")
                credit = match["opponent"] if event == "own_goal" else TEAM if event in GOAL_EVENTS else None
                if row["credited_team"] != credit:
                    raise ValueError(f"{label}: invalid credited_team for {event}")
                identity = tuple(row[key] for key in (
                    "match_id", "player_id", "event_type", "minute", "stoppage_time", "related_player_id",
                ))
                if identity in logged:
                    raise ValueError(f"{label}: duplicate player event")
                logged.add(identity)
            collection.append(row)
    return list(players.values()), appearances, events


def read_player_coverage(path, matches):
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as handle:
        raw = json.load(handle)
    if (
        not isinstance(raw, dict) or type(raw.get("schema_version")) is not int
        or raw["schema_version"] != 1 or not isinstance(raw.get("matches"), dict)
    ):
        raise ValueError("player_coverage.json: expected schema_version=1 and a matches object")
    result = []
    for match_id, item in raw["matches"].items():
        if match_id not in matches or not isinstance(item, dict):
            raise ValueError(f"player_coverage.json: invalid metadata for match_id {match_id!r}")
        row = {"match_id": match_id}
        for key in COVERAGE_COLUMNS[1:]:
            value = item.get(key)
            if value is not None:
                nonempty(value, f"player_coverage.json {match_id}.{key}")
                if value not in ("complete", "partial", "observed", "unavailable"):
                    raise ValueError(f"player_coverage.json {match_id}.{key}: invalid coverage status")
            row[key] = value
        result.append(row)
    return result


def read_metrics(path, metric_sources, matches, players):
    if not path.is_file():
        return []
    player_ids = {row["player_id"] for row in players}
    rows, identities = [], set()
    for label, row in auxiliary_rows(path, METRIC_COLUMNS):
        for key in METRIC_COLUMNS:
            row[key] = nonempty(row[key], f"{label}.{key}")
        row["source_url"] = http_url(row["source_url"], f"{label}.source_url")
        source = metric_sources.get(row["source_id"])
        if source is None:
            raise ValueError(f"{label}: source not authorized in sources.json metric_sources")
        match = matches.get(row["match_id"])
        if match is None or row["player_id"] not in player_ids:
            raise ValueError(f"{label}: unknown match_id or player_id")
        if (source["competition"], source["season"]) != (match["competition"], match["season"]):
            raise ValueError(f"{label}: match competition or season is outside declared source scope")
        try:
            row["value"] = float(row["value"])
        except (ValueError, OverflowError):
            raise ValueError(f"{label}.value: expected a finite number") from None
        if not math.isfinite(row["value"]):
            raise ValueError(f"{label}.value: expected a finite number")
        identity = tuple(row[key] for key in ("match_id", "player_id", "metric", "source_id", "scope"))
        if identity in identities:
            raise ValueError(f"{label}: duplicate player metric")
        identities.add(identity)
        rows.append(row)
    return rows



def normalized_player(name):
    # Accent/case/spacing only: no fuzzy name, surname, substring or shirt-number matching.
    folded = unicodedata.normalize("NFKD", name).casefold()
    return " ".join("".join(char for char in folded if not unicodedata.combining(char)).split())


def read_optional_layers(data_dir, matches, players):
    brazil, libertadores, identities = [], [], []
    brazil_ids, lib_ids = {}, {}
    seen = set()

    def match_for(label, row, competition):
        match = matches.get(row["match_id"])
        if match is None or match["competition"] != competition or match["season"] != 2025:
            raise ValueError(f"{label}: unknown or out-of-scope match")
        if any(row[key] != match[key] for key in ("competition", "date", "opponent")) or row["team"] != TEAM:
            raise ValueError(f"{label}: match details disagree with matches.csv")
        return match

    def save_identity(label, index, source_player_id, name):
        if source_player_id in index and normalized_player(index[source_player_id]) != normalized_player(name):
            raise ValueError(f"{label}: one source player ID has inconsistent names")
        index.setdefault(source_player_id, name)

    path = data_dir / "brazil_player_sample.csv"
    if path.is_file():
        for label, row in auxiliary_rows(path, BRAZIL_COLUMNS):
            for key in BRAZIL_COLUMNS:
                if key in ("season", "shirt_number", "started", "on_field_minutes_including_stoppage", "goals",
                           "yellow_cards", "red_cards"):
                    row[key] = integer(row[key], f"{label}.{key}")
                else:
                    row[key] = nonempty(row[key], f"{label}.{key}")
            match_for(label, row, LEAGUE)
            if row["season"] != 2025 or row["started"] not in (0, 1) or not re.fullmatch(r"[0-9]+", row["cbf_player_id"]):
                raise ValueError(f"{label}: invalid season, starter or source player ID")
            key = row["match_id"], row["cbf_player_id"]
            if key in seen:
                raise ValueError(f"{label}: duplicate league appearance")
            seen.add(key)
            save_identity(label, brazil_ids, row["cbf_player_id"], row["player_name"])
            brazil.append(row)
    path = data_dir / "libertadores_player_events_sample.csv"
    seen.clear()
    if path.is_file():
        for label, row in auxiliary_rows(path, LIBERTADORES_COLUMNS):
            for key in ("player_id", "player", "event_type"):
                row[key] = nonempty(row[key], f"{label}.{key}")
            match_for(label, row, "Copa Libertadores")
            if row["date"] != "2025-11-29" or row["event_type"] not in EVENT_TYPES | {"starter"}:
                raise ValueError(f"{label}: event falls outside the supported final sample")
            row["minute"] = integer(row["minute"], f"{label}.minute")
            row["stoppage_time"] = optional_int(row, "stoppage_time", label)
            for key in ("credited_team", "related_player_id"):
                row[key] = nonempty(row[key], f"{label}.{key}") if row[key] else None
            for key in ("source_url", "verification_url"):
                row[key] = http_url(row[key], f"{label}.{key}")
            event = row["event_type"]
            credit = row["opponent"] if event == "own_goal" else TEAM if event in GOAL_EVENTS else None
            if row["credited_team"] != credit:
                raise ValueError(f"{label}: bad scoring credit")
            identity = tuple(row[key] for key in ("match_id", "player_id", "event_type", "minute", "stoppage_time"))
            if identity in seen:
                raise ValueError(f"{label}: duplicate final event")
            seen.add(identity)
            save_identity(label, lib_ids, row["player_id"], row["player"])
            libertadores.append(row)
    for row in libertadores:
        related = row["related_player_id"]
        if related and related not in lib_ids:
            raise ValueError(f"final event has unknown related_player_id {related!r}")

    project_names = {row["player_id"]: row["player"] for row in players}
    project_by_name = {}
    for names, layer in ((project_names, WORLD_LAYER), (lib_ids, LIBERTADORES_LAYER)):
        for player_id, name in sorted(names.items()):
            norm = normalized_player(name)
            if player_id in project_names and normalized_player(project_names[player_id]) != norm:
                raise ValueError(f"inconsistent identity across project sources: {player_id}")
            project_by_name.setdefault(norm, set()).add(player_id)
            identities.append(dict(zip(IDENTITY_COLUMNS, (layer, player_id, player_id, name, norm, "project_id"))))
    brazil_name_frequency = Counter(normalized_player(name) for name in brazil_ids.values())
    for source_id, name in sorted(brazil_ids.items()):
        norm = normalized_player(name)
        candidates = project_by_name.get(norm, set())
        unique = brazil_name_frequency[norm] == 1 and len(candidates) == 1
        player_id = next(iter(candidates)) if unique else f"cbf-{source_id}"
        method = "exact_normalized_name_flamengo_2025" if unique else "source_id_only"
        identities.append(dict(zip(IDENTITY_COLUMNS, (BRAZIL_LAYER, source_id, player_id, name, norm, method))))
    return brazil, libertadores, identities


def insert_rows(db, table, columns, rows):
    fields = ", ".join(columns)
    placeholders = ", ".join(f":{key}" for key in columns)
    db.executemany(f"INSERT INTO {table} ({fields}) VALUES ({placeholders})", rows)


def build_sqlite(data_dir, output=None):
    data_dir = Path(data_dir)
    output = Path(output) if output is not None else data_dir / "flamengo.sqlite"
    source_file, match_file = data_dir / "sources.json", data_dir / "matches.csv"
    cup_file = data_dir / "copa_do_brasil_matches.csv"
    cup_manifest = data_dir / "copa_do_brasil_sources.json"
    if output.resolve() in {path.resolve() for path in (source_file, match_file, cup_file, cup_manifest)}:
        raise ValueError("output must not overwrite an input file")
    sources = read_sources(source_file)
    matches = read_matches(match_file, sources)
    match_lookup = {row["match_id"]: row for row in matches}
    cup_sources = read_sources(cup_manifest) if cup_manifest.is_file() else None
    if cup_sources is not None and any(src["license"] not in {"CC-BY-4.0", "CC BY 4.0"} for src in cup_sources.values()):
        raise ValueError("Copa do Brasil manifest must use CC BY 4.0 sources")
    cup_matches = read_matches(cup_file, cup_sources, CUP) if cup_file.is_file() else []
    if any(row["match_id"] in match_lookup for row in cup_matches):
        raise ValueError("Copa do Brasil and core match files must have distinct match IDs")
    players, appearances, events = read_players(data_dir, match_lookup)
    player_coverage = read_player_coverage(data_dir / "player_coverage.json", match_lookup)
    brazil, libertadores, identities = read_optional_layers(data_dir, match_lookup, players)
    metric_sources = read_sources(source_file, "metric_sources", allow_empty=True)
    if sources.keys() & metric_sources.keys():
        raise ValueError("sources.json: source_id must be unique across source lists")
    metrics = read_metrics(data_dir / "player_metrics.csv", metric_sources, match_lookup, players)
    sources.update(metric_sources)
    with tempfile.NamedTemporaryFile(prefix=f".{output.name}.", dir=output.parent, delete=False) as file:
        temp_path = Path(file.name)
    try:
        with closing(sqlite3.connect(temp_path)) as db, db:
            db.execute("PRAGMA foreign_keys = ON")
            db.executescript(SCHEMA)
            insert_rows(db, "sources", SOURCE_COLUMNS, sources.values())
            insert_rows(db, "matches", MATCH_COLUMNS, matches)
            insert_rows(db, "copa_do_brasil_matches", MATCH_COLUMNS, cup_matches)
            insert_rows(db, "players", PLAYER_COLUMNS, players)
            insert_rows(db, "player_appearances", APPEARANCE_COLUMNS, appearances)
            insert_rows(db, "player_events", EVENT_COLUMNS, events)
            insert_rows(db, "player_coverage", COVERAGE_COLUMNS, player_coverage)
            insert_rows(db, "player_metrics", METRIC_COLUMNS, metrics)
            insert_rows(db, "brazil_player_sample", BRAZIL_COLUMNS, brazil)
            insert_rows(db, "libertadores_player_events_sample", LIBERTADORES_COLUMNS, libertadores)
            insert_rows(db, "player_source_identities", IDENTITY_COLUMNS, identities)
            if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("SQLite integrity check failed")
            if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
                raise ValueError("SQLite foreign key check failed")
        temp_path.chmod(0o644)
        os.replace(temp_path, output)
    finally:
        temp_path.unlink(missing_ok=True)
    return len(matches), len(sources)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--output", type=Path, help="defaults to DATA_DIR/flamengo.sqlite")
    args = parser.parse_args(argv)
    try:
        matches, sources = build_sqlite(args.data_dir, args.output)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        print(f"SQLite build failed: {exc}", file=sys.stderr)
        return 1
    print(f"SQLite built with {matches} finished matches and {sources} sources.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
