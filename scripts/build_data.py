#!/usr/bin/env python3
"""Build the Flamengo match tables offline from pinned OpenFootball snapshots."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/sources.json"
FIELDS = (
    "match_id", "date", "competition", "season", "home_team", "away_team",
    "home_goals", "away_goals", "venue_side", "opponent", "goals_for",
    "goals_against", "result", "source_id", "source_url",
)
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MONTHS = {m: i for i, m in enumerate(
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1
)}
DATE_LINE = re.compile(r"(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\w{3}) (\d{1,2})(?: (\d{4}))?")
LEADING_TIME = re.compile(r"^\d{1,2}:\d{2}\s+")
SCORE = re.compile(r"\s+(\d+)[-–](\d+)\b")
PAREN_SCORE = re.compile(r"\(\s*(\d+)[-–](\d+)(?:\s*,\s*\d+[-–]\d+)?\s*\)")
FLAMENGO_ALIASES = frozenset({"flamengo", "cr flamengo", "flamengo rj", "clube de regatas do flamengo"})
UNPLAYED_NOTATIONS = re.compile(r"\[(?:awarded|abandoned|cancelled|canceled|walkover|w\.o\.)\]", re.I)


@dataclass(frozen=True)
class Fixture:
    date: str
    home: str
    away: str
    score: tuple[int, int] | None
    status: str


def normalize_team(name: str) -> str:
    name = " ".join(name.split())
    alias = re.sub(r"\s+\(BRA\)$", "", name, flags=re.I).casefold()
    return "Flamengo" if alias in FLAMENGO_ALIASES else name


def is_flamengo(home: str, away: str) -> bool:
    if not home or not away or home == away:
        raise ValueError(f"Invalid fixture teams: {home!r}, {away!r}")
    return (home == "Flamengo") != (away == "Flamengo")


def text_date(parts: re.Match[str], default_year: int) -> str:
    day = date(int(parts[4]) if parts[4] else default_year, MONTHS[parts[2]], int(parts[3]))
    if WEEKDAYS[day.weekday()] != parts[1]:
        raise ValueError(f"Weekday mismatch: {parts[0]!r} for {day.isoformat()}")
    return day.isoformat()


def text_fixtures(content: str, season: int) -> list[Fixture]:
    fixtures = []
    day_parts: re.Match[str] | None = None
    for n, raw_line in enumerate(content.splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith(("#", "=")):
            continue
        match_day = DATE_LINE.fullmatch(line)
        if match_day:
            day_parts = match_day
            continue
        if line.startswith(("▪", "•")):
            day_parts = None
            continue
        # Only the specific Flamengo men's club; not other clubs that share the name.
        if "flamengo" not in line.casefold():
            continue
        match_line = LEADING_TIME.sub("", line)
        if " v " not in match_line or day_parts is None:
            raise ValueError(f"Unrecognized Flamengo fixture on line {n}: {line!r}")
        home_text, away_and_score = match_line.split(" v ", 1)
        score_match = SCORE.search(away_and_score)
        away_text = away_and_score[:score_match.start()] if score_match else away_and_score
        home, away = normalize_team(home_text), normalize_team(away_text)
        if not is_flamengo(home, away):
            raise ValueError(f"Unrecognized Flamengo club name on line {n}: {line!r}")
        match_date = text_date(day_parts, season)
        if UNPLAYED_NOTATIONS.search(line):
            status, score = "administrative", None
        elif not score_match:
            status, score = "unscored", None
        else:
            status = "finished"
            score = int(score_match[1]), int(score_match[2])
            tail = away_and_score[score_match.end():].strip()
            if tail.startswith("pen."):
                # Football.TXT writes the shoot-out score before "pen.". Use the
                # explicit a.e.t. value, otherwise the full-time score from
                # the first parenthetical pair. Never use the shoot-out tally.
                extra = SCORE.match(" " + tail.removeprefix("pen.").lstrip())
                if extra and "a.e.t." in tail:
                    score = int(extra[1]), int(extra[2])
                else:
                    in_play = PAREN_SCORE.search(tail)
                    if not in_play:
                        raise ValueError(f"Missing match score before shoot-out on line {n}: {line!r}")
                    score = int(in_play[1]), int(in_play[2])
            elif tail and not (
                re.fullmatch(r"\(\s*\d+[-–]\d+(?:\s*,\s*\d+[-–]\d+)?\s*\)", tail)
                or re.fullmatch(r"a\.e\.t\.(?:\s*\([^)]*\))?", tail)
            ):
                raise ValueError(f"Unrecognized score annotation on line {n}: {line!r}")
        fixtures.append(Fixture(match_date, home, away, score, status))
    return fixtures


def goal_pair(value: object) -> tuple[int, int]:
    if not isinstance(value, list) or len(value) != 2 or any(type(g) is not int or g < 0 for g in value):
        raise ValueError(f"Invalid score: {value!r}")
    return value[0], value[1]


def json_fixtures(content: str) -> list[Fixture]:
    fixtures = []
    for item in json.loads(content)["matches"]:
        home = normalize_team(item["team1"])
        away = normalize_team(item["team2"])
        if not is_flamengo(home, away):
            continue
        match_date = date.fromisoformat(item["date"]).isoformat()
        score_obj = item.get("score")
        if isinstance(score_obj, dict):
            # Extra-time scores include the entire match. Shoot-outs do not count.
            score_obj = score_obj.get("et", score_obj.get("ft"))
        status = "finished" if score_obj is not None else "unscored"
        fixtures.append(Fixture(match_date, home, away, goal_pair(score_obj) if status == "finished" else None, status))
    return fixtures


def serialize_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def make_record(item: Fixture, source: dict) -> dict:
    if item.score is None:
        raise ValueError("A fixture with no verified played score cannot become a record")
    home_goals, away_goals = item.score
    at_home = item.home == "Flamengo"
    goals_for, goals_against = item.score if at_home else item.score[::-1]
    fixture_key = (source["competition"], source["season"], item.date, item.home, item.away)
    return dict(zip(FIELDS, (
        hashlib.sha256(serialize_json(fixture_key).encode("utf-8")).hexdigest()[:20],
        item.date, source["competition"], source["season"], item.home, item.away,
        home_goals, away_goals, "home" if at_home else "away",
        item.away if at_home else item.home, goals_for, goals_against,
        "W" if goals_for > goals_against else "L" if goals_for < goals_against else "D",
        source["source_id"], source["source_url"],
    )))


def source_fixtures(source: dict) -> list[Fixture]:
    raw_path = (ROOT / source["raw_path"]).resolve()
    if not raw_path.is_relative_to(ROOT / "data/raw"):
        raise ValueError(f"Snapshot path outside data/raw: {raw_path}")
    raw_bytes = raw_path.read_bytes()
    if hashlib.sha256(raw_bytes).hexdigest() != source["raw_sha256"]:
        raise ValueError(f"Snapshot SHA256 mismatch: {source['raw_path']}")
    git_header = f"blob {len(raw_bytes)}\0".encode()
    if hashlib.sha1(git_header + raw_bytes).hexdigest() != source["upstream_blob_sha"]:
        raise ValueError(f"Upstream Git blob mismatch: {source['raw_path']}")
    content = raw_bytes.decode("utf-8")
    if source["format"] == "football-txt":
        return text_fixtures(content, source["season"])
    if source["format"] == "openfootball-json":
        return json_fixtures(content)
    raise ValueError(f"Unsupported source format: {source['format']}")


def source_coverage(fixtures: list[Fixture], source: dict) -> dict:
    finished = sorted(f.date for f in fixtures if f.status == "finished")
    unscored = sum(f.status == "unscored" for f in fixtures)
    excluded = sum(f.status == "administrative" for f in fixtures)
    if not finished or len(fixtures) != len(finished) + unscored + excluded:
        raise ValueError(f"Invalid fixture states for {source['source_id']}")
    if source["competition"] == "Brasileirão Série A":
        expected = 38
        distinct_pairs = {(f.home, f.away) for f in fixtures}
        if len(fixtures) > expected or len(fixtures) != len(distinct_pairs):
            raise ValueError(f"Invalid Série A fixture schedule for {source['source_id']}")
    else:
        expected = len(fixtures)
    return {
        "status": "complete" if len(finished) == expected else "partial",
        "expected_flamengo_matches": expected,
        "listed_flamengo_fixtures": len(fixtures),
        "finished_flamengo_matches": len(finished),
        "unscored_flamengo_matches": unscored,
        "excluded_administrative_matches": excluded,
        "first_match_date": finished[0],
        "last_match_date": finished[-1],
    }


def collect(manifest: dict, refresh_coverage: bool) -> list[dict]:
    if manifest["schema_version"] != 1:
        raise ValueError("Unrecognized source manifest version")
    rows = []
    source_ids = set()
    ids = set()
    fixtures_seen = set()
    for source in manifest["sources"]:
        try:
            if source["source_id"] in source_ids:
                raise ValueError("Duplicate source ID")
            source_ids.add(source["source_id"])
            fixtures = source_fixtures(source)
            observed = source_coverage(fixtures, source)
            if refresh_coverage:
                source["coverage"] = observed
            elif observed != source.get("coverage"):
                raise ValueError("Coverage mismatch; review inputs and run --update-manifest")
            for fixture in fixtures:
                key = (source["competition"], source["season"], fixture.date, fixture.home, fixture.away)
                if key in fixtures_seen:
                    raise ValueError(f"Duplicate fixture: {key!r}")
                fixtures_seen.add(key)
                if fixture.status != "finished":
                    continue
                row = make_record(fixture, source)
                if row["match_id"] in ids:
                    raise ValueError(f"Duplicate match ID: {row['match_id']}")
                ids.add(row["match_id"])
                rows.append(row)
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"{source.get('source_id', '<unknown>')}: {exc}") from exc
    return sorted(rows, key=lambda row: (row["date"], row["competition"], row["match_id"]))


def render(rows: list[dict]) -> dict[str, bytes]:
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return {
        "matches.csv": buffer.getvalue().encode("utf-8"),
        "matches.jsonl": "".join(f"{serialize_json(row)}\n" for row in rows).encode("utf-8"),
    }


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    flags = cli.add_mutually_exclusive_group()
    flags.add_argument("--check", action="store_true", help="Check, don't rewrite, the tracked outputs")
    flags.add_argument("--update-manifest", action="store_true", help="Recompute coverage metadata after a reviewed source update")
    args = cli.parse_args()
    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        rows = collect(manifest, args.update_manifest)
        outputs = render(rows)
        if args.update_manifest:
            MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for name, content in outputs.items():
            path = ROOT / "data" / name
            if args.check:
                if not path.is_file() or path.read_bytes() != content:
                    raise ValueError(f"{name} differs from reproducible output. Run python3 scripts/build_data.py")
            else:
                path.write_bytes(content)
        print(f"{'Verified' if args.check else 'Built'} {len(rows)} Flamengo match records from {len(manifest['sources'])} pinned snapshots.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.exit(f"Data build failed: {exc}")


if __name__ == "__main__":
    main()
