#!/usr/bin/env python3
"""Build Flamengo player tables for the 2025 FIFA Club World Cup from pinned CC0 OpenFootball."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
from hashlib import sha1
from pathlib import Path
import re
import unicodedata
from urllib.request import urlopen

TEAM = "Flamengo"
COMPETITION = "FIFA Club World Cup"
PIN = "673cb88e24e687f57a2e658b64cc4c1a222ad9fc"
BLOB = "2ca257797117e7ff5f579fcce305023c9db5ab38"
URL = f"https://raw.githubusercontent.com/openfootball/club-worldcup/{PIN}/more/2025_clubworldcup-full.txt"
MATCH_ROW = re.compile(r"^ {2}(.+?) v (.+?)\s+(\d+)-(\d+)\s*$", re.MULTILINE)
MINUTE = r"(?P<minute>\d{1,2})(?:\+(?P<extra>\d{1,2}))?'"
GOAL = re.compile(r"(?:(?P<player>.+?)\s+)?" + MINUTE + r"(?:\((?P<kind>p|og)\))?")
CARD = re.compile(r"\[(?P<card>Y|R) " + MINUTE + r"\]")
SUB = re.compile(MINUTE + r"\s+(?P<player>.+)")
COMMON = ["match_id", "date", "competition", "team", "opponent", "player_id", "player"]
SCHEMAS = {
    "players.csv": ["player_id", "player", "team", "source_url"],
    "player_appearances.csv": COMMON + ["starter", "captain", "on_minute", "on_stoppage_time", "off_minute", "off_stoppage_time", "source_url"],
    "player_events.csv": COMMON + ["event_type", "minute", "stoppage_time", "credited_team", "related_player_id", "source_url"],
}
CLUBS = {
    "CR Flamengo (BRA)": TEAM,
    "Espérance de Tunisie (TUN)": "Espérance de Tunis (TUN)",
    "Chelsea FC (ENG)": "Chelsea FC (ENG)",
    "LAFC (USA)": "Los Angeles FC (USA)",
    "FC Bayern München (GER)": "Bayern München (GER)",
}


def need(check, message):
    if not check:
        raise ValueError(message)


def player_id(name):
    key = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return "flamengo-" + re.sub(r"[^a-z0-9]+", "-", key).strip("-")


def clock(match):
    minute, extra = int(match["minute"]), int(match["extra"]) if match["extra"] else None
    need(1 <= minute <= 90 and (extra is None or extra > 0), f"Invalid minute: {match[0]}")
    return minute, extra


def player_info(text):
    cards = [("yellow_card" if m["card"] == "Y" else "red_card", clock(m)) for m in CARD.finditer(text)]
    captain = "[c]" in text
    name = CARD.sub("", text.replace("[c]", "")).strip()
    need(name and not re.search(r"[\[\]0-9()]", name), f"Unexpected player notation: {text!r}")
    return name, int(captain), cards


def parse_matches(source):
    for found in MATCH_ROW.finditer(source):
        if "CR Flamengo (BRA)" not in found.group(1, 2):
            continue
        prior = source[: found.start()].rstrip().splitlines()[-1]
        date_match = re.match(r"^\w{3} Jun (\d{1,2}) \d{2}:\d{2} ", prior)
        need(date_match, f"Unexpected kickoff: {prior!r}")
        date = f"2025-06-{int(date_match[1]):02d}"
        body = source[found.end() :].lstrip("\n")
        goal_block = re.match(r"^ {5}\((.*?)\)\n\s*\n", body, re.DOTALL)
        need(goal_block, f"Missing goal block on {date}")
        # Bound lineup search to this fixture only, not the next fixture.
        details = body[goal_block.end() :].split("\nRefs: ", 1)[0]
        line = re.search(r"^CR Flamengo: (.+(?:\n +.+)*)", details, re.MULTILINE)
        need(line, f"Missing Flamengo lineup on {date}")
        yield date, tuple(CLUBS[c] for c in found.group(1, 2)), tuple(int(s) for s in found.group(3, 4)), goal_block[1], " ".join(line[1].split())


def build(source, matches):
    players, appearances, events = {}, [], []

    for date, teams, scores, goals, lineup in parse_matches(source):
        match = matches.pop(date, None)
        need(match is not None, f"No linked match on {date}")
        need(
            teams == (match["home_team"], match["away_team"])
            and scores == (int(match["home_goals"]), int(match["away_goals"])),
            f"Mismatch in teams or score against matches.csv on {date}",
        )
        common = [match["match_id"], date, COMPETITION, TEAM, match["opponent"]]
        participating = {}

        def add_player(name, starter, captain, on, off):
            pid = player_id(name)
            record = [pid, name, TEAM, URL]
            need(pid not in participating and players.get(pid, record) == record, f"Duplicate or colliding player: {name}")
            players[pid] = record
            participating[pid] = (on, off)
            appearances.append(common + [pid, name, starter, captain, *on, *off, URL])
            return pid

        def add_event(name, event_type, minute, credited_team=None, related=None):
            pid = player_id(name)
            need(pid in participating, f"Event for non-participating player: {date} {name}")
            events.append(common + [pid, name, event_type, *minute, credited_team, related, URL])

        starters = re.split(r",\s*|\s+-\s+", lineup)
        team_captains = 0
        substitutions = 0
        need(len(starters) == 11, f"Expected 11 starters on {date}")
        for entry in starters:
            piece = re.fullmatch(r"(?P<starter>[^()]+?)(?:\s*\((?P<sub>[^()]+)\))?", entry)
            need(piece, f"Unexpected lineup record on {date}: {entry!r}")
            starter, captain, cards = player_info(piece["starter"])
            team_captains += captain
            sub = SUB.fullmatch(piece["sub"]) if piece["sub"] else None
            need(not piece["sub"] or sub, f"Missing substitution time on {date}: {entry!r}")
            substitution_at = clock(sub) if sub else (None, None)
            starter_id = add_player(starter, 1, captain, (0, None), substitution_at)
            for kind, at in cards:
                add_event(starter, kind, at)
            if sub:
                substitutions += 1
                replacement, sub_captain, sub_cards = player_info(sub["player"])
                need(not sub_captain, f"Unexpected substitute captain marker on {date}")
                replacement_id = add_player(replacement, 0, 0, substitution_at, (None, None))
                add_event(starter, "substitution_out", substitution_at, related=replacement_id)
                add_event(replacement, "substitution_in", substitution_at, related=starter_id)
                for kind, at in sub_cards:
                    add_event(replacement, kind, at)
        need(team_captains == 1 and len(participating) == 11 + substitutions, f"Inconsistent lineup on {date}")

        sides = re.sub(r"\s+", " ", goals).strip().split(";")
        for credited_team, group, expected in zip(teams, sides + [""] * (2 - len(sides)), scores, strict=True):
            last_player = None
            count = 0
            for entry in filter(None, (e.strip() for e in group.split(","))):
                goal = GOAL.fullmatch(entry)
                need(goal, f"Unexpected goal on {date}: {entry!r}")
                last_player = goal["player"] or last_player
                need(last_player, f"Missing scorer on {date}")
                kind = {"p": "penalty_goal", "og": "own_goal", None: "goal"}[goal["kind"]]
                authored_by_flamengo = (credited_team == TEAM) != (kind == "own_goal")
                if authored_by_flamengo:
                    add_event(last_player, kind, clock(goal), credited_team)
                count += 1
            need(count == expected, f"Goals do not reconcile to final score for {date} {credited_team}")
    need(not matches, f"Missing Flamengo fixtures from raw source: {list(matches)}")
    need(len(players) == 24 and len(appearances) == 65, "Player coverage drifted from validated snapshot")
    kinds = Counter(row[7] for row in events)
    need(kinds["goal"] + kinds["penalty_goal"] == 8 and kinds["own_goal"] == 1, "Unexpected goals coverage")
    order = {"substitution_out": 0, "substitution_in": 1}
    events.sort(key=lambda r: (r[1], r[8], r[9] or 0, order.get(r[7], 2), r[5]))
    appearances.sort(key=lambda r: (r[1], -r[7], r[9], r[10] or 0, r[5]))
    return {"players.csv": [players[k] for k in sorted(players)], "player_appearances.csv": appearances, "player_events.csv": events}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, help="Local copy of exact pinned OpenFootball raw file; omit to fetch it.")
    p.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    args = p.parse_args()
    if args.source:
        raw = args.source.read_bytes()
    else:
        with urlopen(URL, timeout=60) as response:
            raw = response.read()
    digest = sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    need(digest == BLOB, f"Unexpected source blob; got {digest}, expected {BLOB}. Use exact pinned raw source.")
    with (args.data_dir / "matches.csv").open(newline="", encoding="utf-8") as f:
        linked = {m["date"]: m for m in csv.DictReader(f) if m["competition"] == COMPETITION and m["season"] == "2025"}
    need(len(linked) == 4, f"Expected all four 2025 FIFA Club World Cup matches; got {len(linked)}")
    coverage = {m["match_id"]: {"appearances": "complete", "goals": "complete", "cards": "observed"} for m in linked.values()}
    outputs = build(raw.decode("utf-8").replace("\r\n", "\n"), linked)
    for name, rows in outputs.items():
        with (args.data_dir / name).open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(SCHEMAS[name])
            writer.writerows(rows)
        print(f"{name}: {len(rows)} records")
    (args.data_dir / "player_coverage.json").write_text(
        json.dumps({"schema_version": 1, "matches": coverage}, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
