#!/usr/bin/env python3
"""Build one evidence-linked JSON Lines record per Flamengo player, offline."""
import argparse
import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = ("passes", "assists", "shots", "xg")


def photos_by_player(path):
    if not path.is_file():
        return {}
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1 or not isinstance(manifest.get("players"), dict):
        raise ValueError("invalid player media manifest")
    photos = {}
    for photo in manifest["players"].values():
        player_id = photo["player_id"]
        if player_id in photos:
            raise ValueError(f"duplicate media for {player_id}")
        relative = Path(photo["local_path"])
        if relative.is_absolute() or ".." in relative.parts or relative.parts[:2] != ("docs", "media"):
            raise ValueError(f"media path must be under docs/media: {relative}")
        photos[player_id] = {
            key: photo[key] for key in (
                "local_path", "file_url", "license", "license_url", "attribution_required",
                "attribution", "photo_date", "photo_context", "sha256", "transform",
            ) if key in photo
        }
    return photos


def group_records(records, *keys):
    groups = defaultdict(list)
    for record in records:
        groups[tuple(record[key] for key in keys)].append(record)
    return groups


def dossiers(db_path, media_path):
    photos = photos_by_player(Path(media_path))
    with closing(sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row

        def read(query):
            return [dict(row) for row in db.execute(query)]

        players = read("SELECT * FROM players ORDER BY player_id")
        matches = read("SELECT * FROM matches ORDER BY date, match_id")
        coverage = {row["match_id"]: row for row in read("SELECT * FROM player_coverage")}
        appearances = group_records(read("SELECT * FROM player_appearances"), "player_id", "match_id")
        events = group_records(read("""SELECT * FROM player_events
            ORDER BY minute, coalesce(stoppage_time,0), event_type, related_player_id"""), "player_id", "match_id")
        metrics = group_records(read("""SELECT * FROM player_metrics
            ORDER BY metric, source_id, scope, unit"""), "player_id", "match_id")
    by_match = {match["match_id"]: match for match in matches}
    participation = defaultdict(set)
    for index in (appearances, events, metrics):
        for player_id, match_id in index:
            match = by_match[match_id]
            participation[player_id].add((match["competition"], match["season"]))
    for player in players:
        player_id = player["player_id"]
        source_urls = {player["source_url"]}
        entries = []
        for match in matches:
            match_id = match["match_id"]
            key = player_id, match_id
            declaration = coverage.get(match_id, {})
            observed = (key in appearances or key in events or key in metrics)
            same_scope = (match["competition"], match["season"]) in participation[player_id]
            if not observed and not (declaration and same_scope):
                continue
            perf = appearances.get(key)
            app = perf[0] if perf else None
            game_events = events.get(key, [])
            game_metrics = metrics.get(key, [])
            by_event = Counter(row["event_type"] for row in game_events)
            card_coverage = declaration.get("cards")
            sources = {match["source_url"]}
            for evidence in (*([app] if app else []), *game_events, *game_metrics):
                sources.add(evidence["source_url"])
            source_urls.update(sources)
            metric_groups = group_records(game_metrics, "metric")
            entries.append({
                "match_id": match_id,
                "date": match["date"],
                "competition": match["competition"],
                "season": match["season"],
                "opponent": match["opponent"],
                "venue_side": match["venue_side"],
                "match_goals_for": match["goals_for"],
                "match_goals_against": match["goals_against"],
                "played": True if app else False if declaration.get("appearances") == "complete" else None,
                "appearance": ({key: app[key] for key in (
                    "starter", "captain", "on_minute", "on_stoppage_time", "off_minute",
                    "off_stoppage_time", "source_url",
                )} if app else None),
                "coverage": {key: declaration.get(key) for key in ("appearances", "goals", "cards")},
                "stats": {
                    "goals": (by_event["goal"] + by_event["penalty_goal"]
                              if declaration.get("goals") == "complete" else None),
                    "own_goals": by_event["own_goal"] if declaration.get("goals") == "complete" else None,
                    "yellow_cards": by_event["yellow_card"] if card_coverage == "complete" else None,
                    "red_cards": by_event["red_card"] if card_coverage == "complete" else None,
                    **{name: metric_groups.get((name,)) for name in METRICS},
                },
                "observed_cards": ({
                    "yellow_cards": by_event["yellow_card"], "red_cards": by_event["red_card"],
                } if card_coverage in ("complete", "observed", "partial")
                    or by_event["yellow_card"] or by_event["red_card"] else None),
                "events": game_events,
                "licensed_metrics": game_metrics,
                "source_urls": sorted(sources),
            })
        yield {
            "schema_version": 1, "player_id": player_id, "player": player["player"],
            "team": player["team"], "photo": photos.get(player_id),
            "matches": entries, "source_urls": sorted(source_urls),
        }


def write_dossiers(db_path, media_path, output_path):
    records = list(dossiers(db_path, media_path))
    contents = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n"
                       for row in records)
    Path(output_path).write_text(contents, encoding="utf-8")
    return len(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=ROOT / "data" / "flamengo.sqlite")
    parser.add_argument("--media", type=Path, default=ROOT / "data" / "player_media.json")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "player_dossiers.jsonl")
    args = parser.parse_args()
    try:
        count = write_dossiers(args.db, args.media, args.output)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"Player dossiers build failed: {exc}\n")
    print(f"Player dossiers built with {count} players.")


if __name__ == "__main__":
    main()
