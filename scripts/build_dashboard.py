#!/usr/bin/env python3
"""Build the dependency-free analytical preview from the checked-in CSV."""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {
    "match_id", "date", "competition", "season", "home_team", "away_team",
    "home_goals", "away_goals", "venue_side", "opponent", "goals_for",
    "goals_against", "result", "source_id", "source_url",
}
SIDE = {
    "home": "home", "casa": "home", "mandante": "home",
    "away": "away", "fora": "away", "visitante": "away",
}
RESULT = {
    "w": "W", "v": "W", "win": "W", "vitória": "W", "vitoria": "W",
    "d": "D", "e": "D", "draw": "D", "empate": "D",
    "l": "L", "loss": "L", "derrota": "L",
}


def load_matches(path: Path) -> list[dict]:
    matches = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = REQUIRED - set(reader.fieldnames or [])
        if missing:
            raise ValueError("Colunas obrigatórias ausentes: " + ", ".join(sorted(missing)))
        for number, row in enumerate(reader, 2):
            try:
                record = {field: (row[field] or "").strip() for field in REQUIRED}
                if not all(record.values()):
                    raise ValueError("campo obrigatório em branco")
                if record["match_id"] in seen:
                    raise ValueError("match_id duplicado")
                record["date"] = date.fromisoformat(record["date"]).isoformat()
                record["venue_side"] = SIDE[record["venue_side"].casefold()]
                side = record["venue_side"]
                for field in ("home_goals", "away_goals", "goals_for", "goals_against"):
                    record[field] = int(record[field])
                    if record[field] < 0:
                        raise ValueError("placar negativo")
                goals_for = record["goals_for"]
                goals_against = record["goals_against"]
                home_goals = record["home_goals"]
                away_goals = record["away_goals"]
                if (goals_for, goals_against) != (
                    (home_goals, away_goals) if side == "home" else (away_goals, home_goals)
                ):
                    raise ValueError("placar incoerente com o mando")
                derived = "W" if goals_for > goals_against else "L" if goals_for < goals_against else "D"
                if RESULT.get(record["result"].casefold()) != derived:
                    raise ValueError("resultado incoerente com o placar")
                record["result"] = derived
                url = urlsplit(record["source_url"])
                if url.scheme != "https" or not url.hostname or url.username or url.password:
                    raise ValueError("a origem precisa ser um link HTTPS sem credenciais")
            except (KeyError, ValueError) as error:
                raise ValueError(f"{path.name}, linha {number}: {error}") from error
            seen.add(record["match_id"])
            matches.append(record)
    return sorted(matches, key=lambda item: (item["date"], item["match_id"]))


def load_coverage(path: Path) -> list[dict]:
    """Use declared competition/season coverage, optionally omitted for other CSVs."""
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as handle:
        metadata = json.load(handle)
    try:
        return [
            {"source_id": row["source_id"], "season": str(row["season"]),
             "competition": row["competition"], "expected": row["coverage"]["expected_flamengo_matches"]}
            for row in metadata["sources"] if row.get("coverage", {}).get("status") == "partial"
        ]
    except (KeyError, TypeError) as error:
        raise ValueError("Formato inesperado de cobertura em " + path.name) from error


def inline_json(value: object) -> str:
    # JSON in a script element is still HTML-parsed; block accidental </script>
    # and comment syntax before insertion. JS uses textContent for every value.
    data = json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return data.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")


PLAYER_COLUMNS = {
    "players": {"player_id", "player", "team", "source_url"},
    "player_appearances": {
        "match_id", "date", "competition", "team", "opponent", "player_id", "player",
        "starter", "captain", "on_minute", "on_stoppage_time", "off_minute",
        "off_stoppage_time", "source_url",
    },
    "player_events": {
        "match_id", "date", "competition", "team", "opponent", "player_id", "player",
        "event_type", "minute", "stoppage_time", "credited_team", "related_player_id",
        "source_url",
    },
}


def valid_https(value: str) -> bool:
    url = urlsplit(value)
    return url.scheme == "https" and bool(url.hostname) and not (url.username or url.password)


def read_player_table(data: Path, name: str) -> list[dict]:
    path = data / (name + ".csv")
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if PLAYER_COLUMNS[name] - set(reader.fieldnames or []):
            raise ValueError("Esquema incompleto: " + path.name)
        rows = [{col: (row[col] or "").strip() for col in PLAYER_COLUMNS[name]} for row in reader]
    if any(not valid_https(row["source_url"]) for row in rows):
        raise ValueError("Há um link de origem inválido em " + path.name)
    return rows


def load_portraits(data: Path, names: set[str]) -> dict:
    index = data / "player_media.json"
    if not index.is_file():
        return {}
    root = data.parent.resolve()
    media_dirs = {(data / "media").resolve(), (root / "docs" / "media").resolve()}
    if any(not folder.is_relative_to(root) for folder in media_dirs):
        raise ValueError("Diretório de retratos fora do repositório")
    pictures = {}
    info = json.loads(index.read_text(encoding="utf-8"))
    for name, item in info.get("players", {}).items():
        path_value = item.get("local_path")
        if name not in names or not path_value:
            continue
        path = (root / path_value).resolve()
        if not any(path.is_relative_to(folder) for folder in media_dirs) or not path.is_file():
            raise ValueError("Retrato fora do diretório permitido: " + name)
        license_name = str(item.get("license", "")).strip().casefold()
        if item.get("attribution_required", False) or license_name not in {
            "cc0", "cc0-1.0", "public domain", "public-domain", "pdm-1.0", "pd-self", "domínio público"
        }:
            raise ValueError("Retrato precisa ser CC0 ou de domínio público: " + name)
        if path.stat().st_size > 300_000:
            raise ValueError("Use um retrato com até 300 KB: " + name)
        content = path.read_bytes()
        if item.get("sha256") and item["sha256"] != hashlib.sha256(content).hexdigest():
            raise ValueError("O retrato não corresponde ao inventário: " + name)
        if content.startswith(bytes.fromhex("ffd8ff")):
            mime = "image/jpeg"
        elif content.startswith(bytes.fromhex("89504e470d0a1a0a")):
            mime = "image/png"
        elif content.startswith(b"RIFF") and content[8:12] == b"WEBP":
            mime = "image/webp"
        else:
            raise ValueError("Formato de retrato inválido: " + name)
        pictures[name] = "data:" + mime + ";base64," + base64.b64encode(content).decode("ascii")
    return pictures


def load_players(data: Path, matches: list[dict]) -> dict:
    tables = {name: read_player_table(data, name) for name in PLAYER_COLUMNS}
    world_cup = [match for match in matches
                 if match["competition"] == "FIFA Club World Cup" and match["season"] == "2025"]
    match_ids = {match["match_id"] for match in world_cup}
    players = tables["players"]
    ids = {player["player_id"] for player in players}
    if len(ids) != len(players) or "" in ids:
        raise ValueError("ID de jogador vazio ou duplicado")
    for table in ("player_appearances", "player_events"):
        if any(row["match_id"] not in match_ids or row["player_id"] not in ids for row in tables[table]):
            raise ValueError("Partida ou jogador indisponível em " + table + ".csv")
    index = data / "player_coverage.json"
    coverage = json.loads(index.read_text(encoding="utf-8")) if index.is_file() else {}
    return {**tables, "matches": world_cup, "coverage": coverage,
            "portraits": load_portraits(data, {player["player"] for player in players})}


EXTRA_COLUMNS = {
    "brazil_player_sample": (
        "match_id", "date", "competition", "season", "opponent", "cbf_player_id", 
        "shirt_number", "player_name", "started", "on_field_minutes_including_stoppage",
        "goals", "yellow_cards", "red_cards",
    ),
    "libertadores_player_events_sample": (
        "match_id", "date", "competition", "opponent", "player_id", "player", "event_type", 
        "minute", "stoppage_time", "related_player_id", "source_url", "verification_url",
    ),
}


def load_extra_player_stats(data: Path, matches: list[dict]) -> dict:
    match_index = {(match["competition"], match["match_id"]): match for match in matches}
    extras = {}
    for name, columns in EXTRA_COLUMNS.items():
        path = data / (name + ".csv")
        if not path.is_file():
            extras[name] = []
            continue
        is_league = name == "brazil_player_sample"
        competition = "Brasileirão Série A" if is_league else "Copa Libertadores"
        output = []
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if set(columns) - set(reader.fieldnames or []):
                raise ValueError("Esquema incompleto: " + path.name)
            for number, row in enumerate(reader, 2):
                try:
                    match = match_index.get((competition, row["match_id"]))
                    if not match or match["date"] != row["date"] or match["season"] != "2025":
                        raise ValueError("partida de 2025 não conciliada")
                    fields = columns[5:] if is_league else columns[4:]
                    item = {field: (row[field] or "").strip() for field in fields}
                    item["match_id"] = match["match_id"]
                    item["date"] = match["date"]
                    item["opponent"] = match["opponent"]
                    if is_league:
                        for field in ("on_field_minutes_including_stoppage", "goals", "yellow_cards", "red_cards"):
                            item[field] = int(item[field])
                            if item[field] < 0:
                                raise ValueError("estatística negativa")
                    elif not all(valid_https(item[field]) for field in ("source_url", "verification_url")):
                        raise ValueError("link HTTPS inválido")
                    output.append(item)
                except (KeyError, ValueError) as error:
                    raise ValueError(f"{path.name}, linha {number}: {error}") from error
        extras[name] = output

    # Only these documented scopes have complete player appearances.
    # Reconcile incoming CSVs to the known scope rather than treating any new
    # competition, sparse upload, or source with lineups only as complete.
    league_expected = {m["match_id"] for m in matches if m["season"] == "2025"
                       and m["competition"] == "Brasileirão Série A"}
    league_by_match = {}
    for row in extras["brazil_player_sample"]:
        league_by_match.setdefault(row["match_id"], []).append(row)
    has_league_coverage = (
        len(league_expected) == 38 and league_expected == set(league_by_match)
        and all(sum(row["started"] == "1" for row in group) == 11
                and all(row["started"] in {"0", "1"} for row in group)
                and len({row["cbf_player_id"] for row in group}) == len(group)
                for group in league_by_match.values())
    )
    final_rows = extras["libertadores_player_events_sample"]
    final_ids = {row["match_id"] for row in final_rows}
    has_final_coverage = (
        final_ids == {"8f988b9eda2f30b01668"}
        and len({row["player_id"] for row in final_rows if row["event_type"] == "starter"}) == 11
        and len({row["player_id"] for row in final_rows if row["event_type"] == "substitution_in"}) == 3
    )
    extras["covered_player_matches"] = {
        "br": sorted(league_expected) if has_league_coverage else [],
        "lib": sorted(final_ids) if has_final_coverage else [],
    }
    return extras


def build_dashboard(source: Path, output: Path) -> int:
    matches = load_matches(source)
    cup_source = source.with_name("copa_do_brasil_matches.csv")
    if source.name == "matches.csv" and cup_source.is_file():
        cup = load_matches(cup_source)
        if any(record["competition"] != "Copa do Brasil" for record in cup):
            raise ValueError("A camada suplementar só permite a Copa do Brasil.")
        if {record["match_id"] for record in matches} & {record["match_id"] for record in cup}:
            raise ValueError("Partida duplicada entre a base e a camada suplementar.")
        matches = sorted(matches + cup, key=lambda item: (item["date"], item["match_id"]))
    coverage = load_coverage(source.with_name("sources.json"))
    players = load_players(source.parent, matches)
    players.update(load_extra_player_stats(source.parent, matches))
    output.parent.mkdir(parents=True, exist_ok=True)
    html = PAGE.replace("__ROW_COUNT__", str(len(matches)), 1)
    html = html.replace("__COVERAGE_DATA__", inline_json(coverage), 1)
    html = html.replace("__PLAYER_DATA__", inline_json(players), 1)
    html = html.replace("__MATCH_DATA__", inline_json(matches), 1)
    output.write_text(html, encoding="utf-8")
    return len(matches)


PAGE = r"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Fla Labs · Partidas</title>
<style>
:root { color-scheme: dark; --bg: #101115; --card: #17191f; --cross: #252832; --line: #31343d; --fg: #f3f1f4; --muted: #b5b6c1; --red: #ff8896; --green: #a2ddb9; --yellow: #f5d394; --blue: #bbcaee; --radius: 16px; font-family: system-ui, sans-serif; background: var(--bg); color: var(--fg); }
*, *::before, *::after { box-sizing: border-box; }
body { margin: 0; line-height: 1.55; }
a { color: var(--red); text-underline-offset: .22em; }
a:hover { text-decoration-thickness: 2px; }
:focus-visible { outline: 2px solid var(--blue); outline-offset: 4px; }
[hidden] { display: none !important; }
.skip { position: fixed; left: 18px; top: 12px; padding: 10px 14px; background: var(--card); transform: translateY(-200%); z-index: 3; }
.skip:focus { transform: none; }
.shell { max-width: 1120px; margin: 0 auto; padding: 0 24px; }
header { background: #14151a; border-bottom: 1px solid var(--line); position: sticky; top: 0; z-index: 2; }
.header-row { min-height: 65px; display: flex; align-items: center; justify-content: space-between; gap: 10px 14px; flex-wrap: wrap; padding-top: 7px; padding-bottom: 7px; }
.brand { display: flex; align-items: center; gap: 11px; font-weight: 660; letter-spacing: -.02em; }
.badge { display: grid; width: 29px; height: 29px; place-items: center; background: #492633; border: 1px solid #74404d; border-radius: 8px; color: var(--red); font-weight: 750; font-size: .72rem; }
.mode { color: var(--muted); font-size: .8rem; }
main.shell { padding-top: 33px; padding-bottom: 40px; scroll-margin-top: 92px; }
h1, h2, p, figure { margin: 0; }
h1 { font-size: clamp(2.1rem, 6vw, 3.2rem); line-height: 1.13; letter-spacing: -.055em; }
h2 { font-size: 1.08rem; line-height: 1.25; letter-spacing: -.018em; }
.intro { color: var(--muted); margin-top: 9px; max-width: 68ch; }
.filters { margin: 25px 0 9px; display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.25fr) minmax(0, 1fr) auto; gap: 10px; align-items: end; }
label { display: block; color: var(--muted); margin-bottom: 4px; font-size: .82rem; font-weight: 650; }
select, button { width: 100%; min-height: 44px; font: inherit; font-size: .9rem; border: 1px solid var(--line); border-radius: 8px; color: var(--fg); background: var(--card); padding: 0 9px; }
button { padding: 0 15px; cursor: pointer; }
button:hover { background: var(--cross); }
.status { display: block; margin-bottom: 13px; min-height: 1.6em; color: var(--muted); font-size: .83rem; }
.coverage { border: 1px solid #6e5333; border-radius: 8px; background: #2b241d; color: var(--yellow); font-size: .81rem; padding: 8px 11px; margin: -3px 0 13px; }
.kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }
.kpi, .panel { background: var(--card); border: 1px solid var(--line); border-radius: var(--radius); min-width: 0; }
.kpi { padding: 14px 16px; }
.kpi p:first-child { color: var(--muted); font-size: .83rem; font-weight: 630; }
.kpi strong { display: block; margin: 3px 0 1px; font-size: 1.95rem; font-weight: 640; font-variant-numeric: tabular-nums; letter-spacing: -.035em; line-height: 1.14; }
.kpi .sub { color: var(--muted); font-size: .76rem; }
.panels { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: 10px; margin-top: 10px; }
.panel { padding: 16px; }
.panel-lead { color: var(--muted); font-size: .82rem; margin-top: 5px; }
figure { margin: 9px 0 0; }
.svg-wrap { overflow-x: auto; }
.svg-wrap svg { width: 100%; display: block; height: auto; min-width: 365px; }
svg .grid { stroke: var(--line); stroke-width: 1; }
svg text { fill: var(--muted); font-size: 12px; font-variant-numeric: tabular-nums; }
.series-for { color: var(--red); }
.series-against { color: var(--blue); }
.series-points { color: var(--yellow); }
.legend { display: flex; flex-wrap: wrap; gap: 12px; font-size: .82rem; color: var(--muted); }
.legend b { margin-right: 3px; }
.record { list-style: none; margin: 15px 0; padding: 0; display: grid; gap: 10px; }
.record li { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 5px 10px; align-items: center; }
.record span { font-size: .86rem; }
.record-value { color: var(--muted); font-variant-numeric: tabular-nums; }
.record meter { width: 100%; height: 8px; grid-column: 1 / -1; appearance: none; border: 0; }
.record meter::-webkit-meter-bar { background: var(--cross); border: 0; border-radius: 999px; }
.record meter::-webkit-meter-optimum-value { background: var(--bar); border-radius: 999px; }
.record meter::-moz-meter-bar { background: var(--bar); border-radius: 999px; }
.win { --bar: var(--green); }
.draw { --bar: var(--yellow); }
.loss { --bar: var(--red); }
.points { margin-top: 10px; }
.points figure { max-width: 720px; }
.detail { margin-top: 10px; }
.table-scroll { margin-top: 10px; overflow-x: auto; }
table { border-collapse: collapse; width: 100%; min-width: 660px; text-align: left; font-size: .84rem; }
caption { text-align: left; padding-bottom: 8px; color: var(--muted); }
th, td { border-bottom: 1px solid var(--line); padding: 9px 10px; }
th { color: var(--muted); font-size: .77rem; }
tr:last-child td { border: 0; }
tbody tr:hover { background: #1c1e25; }
.numeric, .date { font-variant-numeric: tabular-nums; white-space: nowrap; }
.result { color: var(--bar); font-weight: 650; }
.empty { margin: 12px 0 5px; padding: 11px; border: 1px dashed var(--line); border-radius: 8px; color: var(--muted); font-size: .88rem; }
footer { color: var(--muted); padding: 19px 0; font-size: .8rem; border-top: 1px solid var(--line); margin-top: 17px; }
footer p + p { margin-top: 7px; }
.sources { list-style: none; padding: 0; margin: 7px 0; }
.sources li { margin: 4px 0; overflow-wrap: anywhere; }
@media (max-width: 730px) { .panels { grid-template-columns: minmax(0, 1fr); } .filters { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); } .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 420px) { .shell { padding-left: 13px; padding-right: 13px; } .mode { display: none; } .panel { padding: 12px; } }

.lab-nav { display: flex; flex-wrap: wrap; align-items: center; gap: 4px; font-size: .82rem; }
.lab-nav a { display: inline-flex; align-items: center; min-height: 36px; color: var(--muted); text-decoration: none; border: 1px solid transparent; border-radius: 8px; padding: 3px 9px; white-space: nowrap; }
.lab-nav a:hover, .lab-nav a:focus-visible { color: var(--fg); }
.lab-nav a[aria-current="location"] { background: #35242d; border-color: #74404d; color: #ffc2cb; font-weight: 650; }
.lab-nav .mode { margin-left: 8px; }
@media (max-width: 390px) { .lab-nav { width: 100%; } }
.player-switch { max-width: 465px; margin-top: 20px; scroll-margin: 12px; }
.players { margin: 10px 0 20px; scroll-margin: 14px; }
.players h2 { font-size: 1.3rem; }
.players h3 { margin: 0; font-size: 1rem; }
.players .table-scroll { max-height: 310px; }
.players th { position: sticky; top: 0; background: var(--card); z-index: 1; }
.player-controls { display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr); gap: 10px; margin-top: 15px; }
.player-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.4fr); gap: 12px; margin: 13px 0; }
.player-card, .player-timeline { border: 1px solid var(--line); border-radius: 12px; padding: 14px; min-width: 0; background: #13151a; }
.player-identity { display: flex; align-items: center; gap: 12px; min-width: 0; }
.avatar { flex: none; display: grid; place-items: center; width: 64px; height: 64px; border-radius: 14px; border: 1px solid #74404d; background: #33232c; color: var(--red); font-weight: 700; font-size: 1.1rem; object-fit: cover; object-position: center top; }
.player-stats { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 4px 12px; margin: 13px 0 0; }
.player-stats div { padding: 4px 0; border-top: 1px solid var(--line); }
.player-stats dt { color: var(--muted); font-size: .76rem; }
.player-stats dd { margin: 0; font-variant-numeric: tabular-nums; font-size: 1.16rem; font-weight: 650; }
.player-matches { list-style: none; padding: 0; margin: 8px 0 0; }
.player-matches li { padding: 6px 0; border-bottom: 1px solid var(--line); display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 2px 8px; align-items: baseline; }
.player-matches li:last-child { border: 0; }
.fixture-title { font-weight: 650; font-size: .84rem; }
.fixture-detail { font-size: .77rem; color: var(--muted); }
.fixture-role { color: var(--blue); font-size: .76rem; text-align: right; }
.player-name-button { background: none; border: 0; width: auto; text-align: left; letter-spacing: 0; color: var(--fg); font-size: .84rem; padding: 0 5px; min-height: 31px; }
.player-name-button[aria-pressed="true"] { color: var(--red); text-decoration: underline; text-underline-offset: .19em; }
@media (max-width: 640px) { .player-grid { grid-template-columns: minmax(0, 1fr); } }

.competition-group { margin-top: 15px; }
.competition-list { list-style: none; margin: 12px 0 0; padding: 0; display: grid; gap: 10px; grid-template-columns: repeat(3,minmax(0,1fr)); }
.competition-card { display: flex; flex-direction: column; align-items: start; gap: 8px; background: #13151a; border: 1px solid var(--line); border-radius: 12px; padding: 14px; min-width: 0; }
.competition-card h3 { margin: 0; font-size: .98rem; }
.competition-count { font-weight: 620; color: var(--blue); font-size: .87rem; }
.competition-seasons { display: flex; flex-wrap: wrap; gap: 5px; padding: 0; list-style: none; margin: 0; }
.competition-seasons li { border: 1px solid var(--line); border-radius: 6px; padding: 1px 5px; color: var(--muted); font-size: .76rem; }
.competition-seasons .partial { color: var(--yellow); border-color: #6e5333; }
.competition-card button { margin-top: auto; width: auto; color: var(--red); padding: 4px 9px; min-height: 36px; }
.uncovered-list { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: 5px 16px; list-style: none; margin: 9px 0 0; padding: 0; }
.uncovered-list li { border-top: 1px solid var(--line); padding-top: 5px; font-size: .83rem; }
@media (max-width: 765px) { .competition-list, .uncovered-list { grid-template-columns: repeat(2,minmax(0,1fr)); } }
@media (max-width: 460px) { .competition-list, .uncovered-list { grid-template-columns: minmax(0,1fr); } }
</style>
</head>
<body>
<a class="skip" href="#conteudo">Pular para o conteúdo</a>
<header><div class="shell header-row"><div class="brand"><span class="badge" aria-hidden="true">FLA</span> Fla Labs</div><nav class="lab-nav" aria-label="Visões do Fla Labs"><a href="#visao-time" id="team-jump" aria-current="location">Visão do time</a><a href="#partidas" id="matches-jump">Partidas</a><a href="#competicoes" id="competitions-jump">Competições</a><a href="#visao-jogadores" id="player-jump" hidden>Jogadores</a><a href="fontes.html">Fontes</a><span class="mode">Offline</span></nav></div></header>
<main class="shell" id="conteudo" tabindex="-1">
  <h1 id="view-title">Visão do time</h1>
  <p class="intro" id="view-intro">Compare placares e desempenho por temporada, competição e mando. Os totais descrevem apenas as partidas registradas na base.</p>
  <noscript><p class="empty">Ative JavaScript para ver o painel. O CSV do repositório continua disponível para análise.</p></noscript>
  <div id="team-filters">
  <div class="filters" role="group" aria-label="Filtros de partidas">
    <div><label for="season">Temporada</label><select id="season"><option value="">Todas</option></select></div>
    <div><label for="competition">Competição</label><select id="competition"><option value="">Todas</option></select></div>
    <div><label for="side">Mando</label><select id="side"><option value="">Todos</option><option value="home">Mandante</option><option value="away">Visitante</option></select></div>
    <button type="button" id="reset">Limpar filtros</button>
  </div>
  <output id="scope" class="status" aria-live="polite">__ROW_COUNT__ partidas na base.</output>
  <div class="coverage" id="coverage" hidden></div>
  </div>
  <section id="visao-time" aria-label="Panorama do time">
  <section class="kpis" aria-label="Resumo do recorte">
    <div class="kpi"><p>Partidas</p><strong id="games">0</strong><p class="sub">no recorte</p></div>
    <div class="kpi"><p>Vitórias</p><strong id="wins">0</strong><p class="sub" id="win-rate">percentual sobre as partidas</p></div>
    <div class="kpi"><p>Gols marcados</p><strong id="for">0</strong><p class="sub" id="for-per">gols por partida</p></div>
    <div class="kpi"><p>Gols sofridos</p><strong id="against">0</strong><p class="sub" id="against-per">gols por partida</p></div>
  </section>
  <div class="panels">
    <section class="panel" aria-labelledby="goals-heading">
      <h2 id="goals-heading">Gols por partida</h2>
      <p class="panel-lead">Jogos em ordem cronológica, espaçados por partida, não pelo tempo entre jogos.</p>
      <figure>
        <div class="svg-wrap" tabindex="0" role="region" aria-label="Gráfico de gols, com rolagem horizontal em telas estreitas" id="goals-chart"></div>
        <figcaption class="legend" id="goal-legend"><span><b class="series-for" aria-hidden="true">●</b>Marcados</span><span><b class="series-against" aria-hidden="true">◆</b>Sofridos</span></figcaption>
      </figure>
    </section>
    <section class="panel" aria-labelledby="results-heading">
      <h2 id="results-heading">Resultados</h2>
      <p class="panel-lead">Distribuição entre os jogos do recorte.</p>
      <ul class="record" id="record"></ul>
    </section>
  </div>
  <section class="panel points" aria-labelledby="points-heading">
    <h2 id="points-heading">Pontos acumulados</h2>
    <p class="panel-lead" id="points-note">Selecione uma temporada e uma liga para ver a evolução.</p>
    <figure><div class="svg-wrap" tabindex="0" role="region" aria-label="Gráfico de pontos, com rolagem horizontal em telas estreitas" id="points-chart" hidden></div></figure>
  </section>

  </section>
  <section id="visao-jogadores" aria-label="Fichas individuais" hidden>
  <div class="player-switch" id="jogadores" hidden>
    <label for="player-competition">Competição das fichas</label>
    <select id="player-competition">
      <option id="player-opt-world" value="world">Mundial de Clubes 2025</option>
      <option id="player-opt-br" value="br" hidden>Brasileirão Série A 2025</option>
      <option id="player-opt-lib" value="lib" hidden>Libertadores 2025 · final</option>
    </select>
  </div>
  <section class="panel players" id="world-players" aria-labelledby="players-heading" hidden>
    <h2 id="players-heading">Jogadores no Mundial de Clubes de 2025</h2>
    <p class="panel-lead" id="player-scope">Recorte independente dos filtros de partidas acima.</p>
    <div class="player-controls">
      <div><label for="player-choice">Jogador em destaque</label><select id="player-choice"></select></div>
      <div><label for="player-sort">Ordenar tabela</label><select id="player-sort"><option value="goals">Gols</option><option value="apps">Jogos</option><option value="name">Nome</option></select></div>
    </div>
    <div class="player-grid">
      <article class="player-card" aria-label="Ficha do jogador" id="player-card" aria-live="polite"></article>
      <div class="player-timeline" aria-labelledby="player-fixtures-heading">
        <h3 id="player-fixtures-heading">Participação jogo a jogo</h3>
        <ul class="player-matches" id="player-fixtures"></ul>
      </div>
    </div>
    <div class="table-scroll" tabindex="0" role="region" aria-label="Tabela de jogadores, com rolagem horizontal em telas estreitas">
      <table>
        <caption id="player-caption">Totais do Mundial. Traço indica cobertura não confirmada.</caption>
        <thead><tr><th scope="col">Jogador</th><th scope="col">Jogos</th><th scope="col">Titular</th><th scope="col">Gols</th><th scope="col">Amarelos</th><th scope="col">Vermelhos</th></tr></thead>
        <tbody id="player-table"></tbody>
      </table>
    </div>
    <p class="panel-lead">Gols de pênalti em jogo entram no total; gols contra não entram na conta do autor. O painel não calcula minutos jogados nem estima ações ausentes.</p>
  </section>
  <section class="panel players" id="extra-players" aria-labelledby="extra-title" hidden>
    <h2 id="extra-title">Jogadores</h2>
    <p class="panel-lead" id="extra-scope"></p>
    <div class="player-controls">
      <div><label for="extra-choice">Jogador em destaque</label><select id="extra-choice"></select></div>
    </div>
    <div class="player-grid">
      <article class="player-card" id="extra-card" aria-label="Ficha do jogador" aria-live="polite"></article>
      <div class="player-timeline">
        <h3>Como ler o recorte</h3>
        <p class="panel-lead" id="extra-method"></p>
        <p class="panel-lead" id="extra-sources"></p>
      </div>
    </div>
    <div class="table-scroll" tabindex="0" role="region" aria-label="Tabela de dados do jogador, com rolagem horizontal em telas estreitas">
      <table>
        <caption id="extra-caption"></caption>
        <thead id="extra-head"></thead>
        <tbody id="extra-table"></tbody>
      </table>
    </div>
  </section>
  </section>
  <section class="panel detail" id="partidas" aria-labelledby="matches-heading" hidden>
    <h2 id="matches-heading">Jogo a jogo</h2>
    <div class="table-scroll" tabindex="0" role="region" aria-label="Tabela de partidas, com rolagem horizontal em telas estreitas">
      <table>
        <caption id="caption">Partidas da mais recente à mais antiga.</caption>
        <thead><tr><th scope="col">Data</th><th scope="col">Adversário</th><th scope="col">Competição</th><th scope="col">Mando</th><th scope="col">Placar FLA</th><th scope="col">Resultado</th><th scope="col">Fonte</th></tr></thead>
        <tbody id="matches"></tbody>
      </table>
    </div>
  </section>

  <section id="competicoes" aria-label="Cobertura por competição" hidden>
    <section class="panel competition-group" aria-labelledby="covered-title">
      <h2 id="covered-title">Competições na base</h2>
      <p class="panel-lead" id="competition-overview">Acesse as partidas por competição e confira quais temporadas entraram neste recorte.</p>
      <ul class="competition-list" id="competition-cards"></ul>
    </section>
    <section class="panel competition-group" aria-labelledby="uncovered-title">
      <h2 id="uncovered-title">Sem dados nesta base</h2>
      <p class="panel-lead">A lista mostra lacunas de cobertura, não indica participação ou ausência do Flamengo em edições específicas.</p>
      <ul class="uncovered-list" id="competition-missing"></ul>
      <p class="panel-lead">Referências de nomenclatura: <a href="https://www.flamengo.com.br/noticias/futebol/flamengo-encerra-2025-com-mais-de-8-dias-a-bordo-e-131-mil-quilometros-percorridos-em-viagens" rel="noreferrer">relato do clube sobre 2025</a> e <a href="https://www.flamengo.com.br/en/noticias/institucional/flamengo-cbf-ranking-most-titles-elite-brazilian-football" rel="noreferrer">retrospecto de títulos do Flamengo</a>. O Intercontinental é distinto do Mundial de Clubes de 2025.</p>
    </section>
  </section>
  <footer>
    <div id="match-sources"><p><strong>Fontes no recorte</strong></p>
    <ul class="sources" id="sources"></ul></div>
    <p id="cup-source-credit" hidden>Os placares da Copa do Brasil são adaptados de <a href="https://doi.org/10.5281/zenodo.15207727" rel="noreferrer">Brazilian Soccer Data</a>, de Igor Patrício Michels e Luiz Max Carvalho, sob <a href="https://creativecommons.org/licenses/by/4.0/" rel="noreferrer">CC BY 4.0</a>. É uma camada separada da base de partidas CC0. O placar por jogo não indica classificação e não inclui a disputa de pênaltis.</p>
    <p>Placar sempre da perspectiva do Flamengo. Em campo neutro, o mando indicado é o registrado na fonte. Jogos sem placar final ficam fora da base. Não há xG, tracking ou projeções. As fichas de jogadores usam recortes com coberturas próprias por competição.</p>
    <p>Os dados abrem offline. Links de origem só são consultados se você os abrir.</p>
  </footer>
</main>
<script type="application/json" id="match-data">__MATCH_DATA__</script>
<script type="application/json" id="coverage-data">__COVERAGE_DATA__</script>
<script type="application/json" id="player-data">__PLAYER_DATA__</script>
<script>
'use strict';
const el = id => document.getElementById(id);
const matches = JSON.parse(el('match-data').textContent);
const coverageMetadata = JSON.parse(el('coverage-data').textContent);
const playerData = JSON.parse(el('player-data').textContent);
const nfmt = new Intl.NumberFormat('pt-BR');
const decimal = new Intl.NumberFormat('pt-BR', {maximumFractionDigits: 2});
const pct = new Intl.NumberFormat('pt-BR', {style: 'percent', maximumFractionDigits: 1});
const labels = {W:'Vitória', D:'Empate', L:'Derrota'};
const classes = {W:'win', D:'draw', L:'loss'};
const sourceName = id => /^openfootball(?:$|-)/.test(id) ? 'OpenFootball' :
  /^brazilian(?:football)?(?:$|[-_])/.test(id) ? 'Brazilian Soccer Data' : id;
const dateLabel = value => value.slice(8,10) + '/' + value.slice(5,7) + '/' + value.slice(0,4);
const plural = value => value === 1 ? 'partida' : 'partidas';

function node(tag, text, className) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  if (className) item.className = className;
  return item;
}
function sourceLink(url, label) {
  if (!(new URL(url).protocol === 'https:')) return node('span', label);
  const link = node('a', label);
  link.href = url;
  link.rel = 'noreferrer';
  return link;
}
function fillOptions(select, values) {
  for (const value of values) {
    const item = node('option', value);
    item.value = value;
    select.append(item);
  }
}
const byPtBR = (a,b) => a.localeCompare(b, 'pt-BR', {numeric: true});
fillOptions(el('season'), [...new Set(matches.map(item => item.season))].sort((a,b) => byPtBR(b,a)));
fillOptions(el('competition'), [...new Set(matches.map(item => item.competition))].sort(byPtBR));

function svgNode(tag, attrs = {}, text) {
  const item = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attrs)) item.setAttribute(key, value);
  if (text !== undefined) item.textContent = text;
  return item;
}
function drawChart(container, rows, series, title, description, {zero = false} = {}) {
  container.replaceChildren();
  if (!rows.length) {
    container.append(node('p', 'Nenhuma partida neste recorte.', 'empty'));
    return;
  }
  const svg = svgNode('svg', {viewBox:'0 0 640 225', role:'img',
       'aria-labelledby':container.id+'-title '+container.id+'-alt'});
  svg.append(svgNode('title', {id:container.id+'-title'}, title),
             svgNode('desc', {id:container.id+'-alt'}, description));
  const top = 14, bottom = 193, left = 46, right = 610;
  const size = rows.length + (zero ? 1 : 0);
  const offset = zero ? 1 : 0;
  const x = i => size < 2 ? (left+right)/2 : left + (right-left) * i / (size-1);
  const rawMax = series.reduce((max, item) => item.values.reduce((m, v) => Math.max(m, v), max), 1);
  const step = Math.ceil(rawMax / 5);
  const high = Math.ceil(rawMax / step) * step;
  const y = v => bottom-(bottom-top)*v/high;
  for (let tick=0; tick<=high; tick+=step) {
    const yy = y(tick);
    svg.append(svgNode('line', {x1:left,y1:yy,x2:right,y2:yy,class:'grid'}),
               svgNode('text',{x:left-9,y:yy+4,'text-anchor':'end'}, nfmt.format(tick)));
  }
  const ticks = [...new Set([0, Math.round((rows.length-1)/2), rows.length-1])];
  for (const index of ticks) {
    if (index !== 0 && index !== rows.length-1 && rows.length < 5) continue;
    svg.append(svgNode('text',{x:x(index+offset),y:bottom+21,'text-anchor':'middle'},
      dateLabel(rows[index].date).slice(0,5)+ (rows[0].date.slice(0,4)!==rows.at(-1).date.slice(0,4)
      ? '/' + rows[index].date.slice(2,4) : '')));
  }
  for (const item of series) {
    const group = svgNode('g', {class:item.className});
    const coordinates = item.values.map((value,i) => [x(i),y(value)]);
    if (coordinates.length > 1) {
      group.append(svgNode('polyline', {points:coordinates.map(pair => pair.join(',')).join(' '),
        fill:'none', stroke:'currentColor','stroke-width':2,'stroke-linejoin':'round',
        ...(item.dashed ? {'stroke-dasharray':'5 4'} : {})}));
    }
    coordinates.forEach(([xx,yy], i) => {
      const mark = item.dashed
        ? svgNode('path',{d:'M '+xx+' '+(yy-4)+' l 4 4 -4 4 -4 -4 Z',fill:'currentColor'})
        : svgNode('circle',{cx:xx,cy:yy,r:3.0,fill:'currentColor'});
      const match = rows[i-offset];
      const context = match ? dateLabel(match.date)+' · '+match.opponent : 'Início do recorte';
      mark.append(svgNode('title', {}, context+' · '+item.label+': '+item.values[i]));
      group.append(mark);
    });
    svg.append(group);
  }
  container.append(svg);
}

function isLeague(competition) {
  const name = competition.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  return /^(brasileirao|campeonato brasileiro|brazil(?:ian)?) ser(?:ie|ies) a$/.test(name)
    || /^(serie a|brasileirao|br\.1)$/.test(name);
}
function render() {
  const season = el('season').value, competition = el('competition').value, side = el('side').value;
  const datasetScope = matches.filter(m => (!season || m.season === season) &&
    (!competition || m.competition === competition));
  const rows = datasetScope.filter(m => !side || m.venue_side === side);
  const coverage = el('coverage');
  const countPerSource = new Map();
  for (const m of datasetScope) countPerSource.set(m.source_id, (countPerSource.get(m.source_id) || 0) + 1);
  const incompleteSeasons = coverageMetadata
    .filter(item => (!season || item.season === season) && (!competition || item.competition === competition))
    .map(item => {
      const count = countPerSource.get(item.source_id) || 0;
      return item.competition+' '+item.season+' ('+nfmt.format(count)+
        (Number.isSafeInteger(item.expected) ? '/'+nfmt.format(item.expected) : '')+' partidas na base)';
    });
  coverage.hidden = !incompleteSeasons.length;
  coverage.textContent = incompleteSeasons.length
    ? 'Amostra parcial: '+incompleteSeasons.join('; ')+'. Não são totais finais da competição.'
    : '';
  const totals = rows.reduce((out, m) => {
    ++out[m.result];
    out.gf += m.goals_for;
    out.ga += m.goals_against;
    return out;
  }, {W:0,D:0,L:0,gf:0,ga:0});
  const length = rows.length;
  const period = length ? ' · ' + dateLabel(rows[0].date) + ' a ' + dateLabel(rows.at(-1).date) : '';
  el('scope').textContent = nfmt.format(length)+' de '+nfmt.format(matches.length)+' '+plural(matches.length)+period;
  el('games').textContent = nfmt.format(length);
  el('wins').textContent = nfmt.format(totals.W);
  el('win-rate').textContent = length ? pct.format(totals.W/length)+' das partidas' : '— sem partidas';
  el('for').textContent = nfmt.format(totals.gf);
  el('against').textContent = nfmt.format(totals.ga);
  el('for-per').textContent = length ? decimal.format(totals.gf/length)+' por partida' : '— sem partidas';
  el('against-per').textContent = length ? decimal.format(totals.ga/length)+' por partida' : '— sem partidas';
  el('record').replaceChildren();
  for (const result of ['W','D','L']) {
    const item = node('li', undefined, classes[result]);
    const text = labels[result];
    const proportion = length ? pct.format(totals[result]/length) : '—';
    item.append(node('span', text), node('span', nfmt.format(totals[result])+' · '+proportion, 'record-value'));
    const meter = node('meter');
    meter.max = Math.max(1,length);
    meter.value = totals[result];
    meter.setAttribute('aria-hidden','true');
    item.append(meter);
    el('record').append(item);
  }

  el('goal-legend').hidden = !length;
  drawChart(el('goals-chart'), rows, [
    {values: rows.map(m => m.goals_for),className:'series-for',label:'Marcados'},
    {values: rows.map(m => m.goals_against),className:'series-against',label:'Sofridos',dashed:true},
  ], 'Gols marcados e sofridos por partida', nfmt.format(totals.gf)+' gols marcados e '+
    nfmt.format(totals.ga)+' sofridos em '+length+' '+plural(length)+'. Valores detalhados na tabela de partidas.');

  // Never aggregate points across seasons, cups, or home/away split. If the
  // CSV covers a single recognized league+season, the all filters imply it.
  const seasonsInView = new Set(rows.map(m => m.season));
  const leaguesInView = new Set(rows.map(m => m.competition));
  const matchLeague = leaguesInView.values().next().value;
  const canShowPoints = length && !side && seasonsInView.size === 1 && leaguesInView.size === 1 && isLeague(matchLeague);
  const chart = el('points-chart');
  chart.hidden = !canShowPoints;
  if (canShowPoints) {
    let total = 0;
    const points = [0, ...rows.map(m => total += (m.result === 'W' ? 3 : m.result === 'D' ? 1 : 0))];
    el('points-note').textContent = nfmt.format(total)+' pontos em '+length+' '+plural(length)+
      ' do recorte. Vitória = 3, empate = 1, derrota = 0. Não representa classificação oficial.' +
      (incompleteSeasons.length ? ' A temporada está incompleta nesta base.' : '');
    drawChart(chart, rows, [{values:points,className:'series-points',label:'Pontos acumulados'}],
      'Pontos acumulados em '+matchLeague, el('points-note').textContent, {zero:true});
  } else {
    chart.replaceChildren();
    el('points-note').textContent = side
      ? 'Selecione todos os mandos para calcular sem excluir jogos em casa ou fora.'
      : 'Disponível para uma temporada de uma liga de pontos corridos da base. Não agrega copas nem temporadas diferentes.';
  }
  const body = el('matches');
  body.replaceChildren();
  el('caption').textContent = nfmt.format(length)+' '+plural(length)+' · da mais recente à mais antiga.';
  if (!length) {
    const row = node('tr');
    const cell = node('td','Nenhuma partida combina com os filtros selecionados.');
    cell.colSpan = 7;
    row.append(cell);
    body.append(row);
  }
  for (const match of [...rows].reverse()) {
    const row = node('tr');
    const cell = node('td');
    const time = node('time', dateLabel(match.date),'date');
    time.dateTime=match.date;
    cell.append(time);
    const linkCell = node('td');
    linkCell.append(sourceLink(match.source_url, sourceName(match.source_id)));
    row.append(cell, node('td',match.opponent), node('td',match.competition),
      node('td',match.venue_side === 'home' ? 'Mandante' : 'Visitante'),
      node('td',match.goals_for+' × '+match.goals_against,'numeric'),
      node('td',labels[match.result],'result '+classes[match.result]), linkCell);
    body.append(row);
  }
  const sourceMap = new Map();
  for (const m of rows) {
    const key = JSON.stringify([m.source_id,m.source_url]);
    if (!sourceMap.has(key)) sourceMap.set(key,{id:m.source_id,url:m.source_url,seasons:new Set(),count:0});
    const source = sourceMap.get(key);
    source.seasons.add(m.season);
    ++source.count;
  }
  const list = el('sources');
  list.replaceChildren();
  for (const source of sourceMap.values()) {
    const item = node('li');
    item.append(sourceLink(source.url,sourceName(source.id)+' · '+[...source.seasons].sort(byPtBR).join(', ')),
      document.createTextNode(' · '+nfmt.format(source.count)+' '+plural(source.count)));
    list.append(item);
  }
  if (!sourceMap.size) list.append(node('li','Nenhuma fonte no recorte.'));
}
const playerMeta = playerData.coverage.matches || {};
const players = playerData.players;
const tournament = playerData.matches;
const playerRows = playerData.player_appearances;
const eventRows = playerData.player_events;
const playerButtons = new Map();
const reportEvent = {
  goal: 'Gol', penalty_goal:'Gol de pênalti', own_goal:'Gol contra',
  yellow_card:'Amarelo', red_card:'Vermelho', second_yellow_card:'Segundo amarelo',
  substitution_in:'Entrou', substitution_out:'Saiu'
};
function displayPlayer(name) {
  return name.split(/\s+/).map((token, i) => {
    if (i && /^(da|das|de|do|dos)$/i.test(token)) return token.toLowerCase();
    if (token !== token.toUpperCase()) return token;
    return token.slice(0,1)+token.slice(1).toLocaleLowerCase('pt-BR');
  }).join(' ');
}
function initials(name) {
  return name.trim().split(/\s+/).slice(0,2).map(token => Array.from(token)[0]).join('').toUpperCase();
}
function covers(key) {
  return tournament.length > 0 && tournament.every(match => playerMeta[match.match_id]?.[key] === 'complete');
}
function eventMinute(minute, stoppage) {
  if (minute === '') return '';
  return minute + (stoppage && stoppage !== '0' ? '+'+stoppage : '') + '′';
}
function playerTotals(id) {
  const apps = playerRows.filter(row => row.player_id === id);
  const events = eventRows.filter(row => row.player_id === id);
  const occurred = type => events.filter(row => row.event_type === type).length;
  return {
    apps: covers('appearances') ? apps.length : null,
    starts: covers('appearances') ? apps.filter(row => row.starter === '1').length : null,
    goals: covers('goals') ? occurred('goal')+occurred('penalty_goal') : null,
    yellows: occurred('yellow_card')+occurred('second_yellow_card'),
    reds: occurred('red_card')
  };
}
function statValue(value) {
  return value === null ? '—' : nfmt.format(value);
}
function cardValue(value) {
  if (covers('cards')) return statValue(value);
  return value ? nfmt.format(value)+' reg.' : '—';
}
const participationHelp = 'Jogos em que entrou (titular ou vindo do banco) sobre os jogos do Flamengo com cobertura individual no recorte. Não mede o período no elenco nem a disponibilidade do atleta.';
const worldPlayerCoverage = new Set(tournament.filter(match =>
  playerMeta[match.match_id]?.appearances === 'complete').map(match => match.match_id));
function participationValue(rows, covered, enters = () => true) {
  const played = new Set(rows.filter(row => covered.has(row.match_id) && enters(row)).map(row => row.match_id)).size;
  // Rosters include documented entrants, not verified eligibility for other
  // games. An absence of overlap is not a verified zero.
  return played && covered.size ? nfmt.format(played)+'/'+nfmt.format(covered.size) : '—';
}
function statistic(label, value) {
  const item = node('div');
  item.append(node('dt',label),node('dd',value));
  return item;
}
function renderPlayer() {
  const player = players.find(item => item.player_id === el('player-choice').value);
  if (!player) return;
  const card = el('player-card');
  const fixtureList = el('player-fixtures');
  card.replaceChildren();
  fixtureList.replaceChildren();
  for (const [id, button] of playerButtons.entries()) button.setAttribute('aria-pressed', id === player.player_id);
  const portrait = playerData.portraits[player.player];
  const identity = node('div', undefined, 'player-identity');
  const avatar = portrait ? node('img',undefined,'avatar') : node('span',initials(player.player),'avatar');
  if (portrait) {
    avatar.src = portrait;
    avatar.alt = '';
    avatar.width = 64;
    avatar.height = 64;
  } else avatar.setAttribute('aria-hidden','true');
  const info = node('div');
  info.append(node('h3',displayPlayer(player.player)),node('p',player.team+(portrait ? ' · retrato ilustrativo' : ''),'panel-lead'));
  identity.append(avatar,info);
  card.append(identity);
  const totals = playerTotals(player.player_id);
  const stats = node('dl',undefined,'player-stats');
  stats.append(statistic('Jogos com entrada',
    participationValue(playerRows.filter(row => row.player_id === player.player_id),worldPlayerCoverage)),
    statistic('Titular',statValue(totals.starts)),
    statistic('Gols',statValue(totals.goals)),statistic('Amarelos',cardValue(totals.yellows)),
    statistic('Vermelhos',cardValue(totals.reds)));
  card.append(stats,node('p',participationHelp,'panel-lead'));
  for (const match of tournament) {
    const app = playerRows.find(row => row.match_id === match.match_id && row.player_id === player.player_id);
    const events = eventRows.filter(row => row.match_id === match.match_id && row.player_id === player.player_id);
    const row = node('li');
    const role = app ? (app.starter === '1' ? 'Titular' : 'Entrou') :
      playerMeta[match.match_id]?.appearances === 'complete' ? 'Sem entrada registrada' : '—';
    row.append(node('span', match.opponent, 'fixture-title'),node('span',role,'fixture-role'));
    const listed = events.filter(event => !/^substitution_/.test(event.event_type)).map(event => {
      const minute = eventMinute(event.minute,event.stoppage_time);
      const eventLabel = reportEvent[event.event_type] || event.event_type;
      return minute ? eventLabel+' '+minute : eventLabel;
    });
    const onTime = app && app.starter !== '1' ? eventMinute(app.on_minute,app.on_stoppage_time) : '';
    const offTime = app ? eventMinute(app.off_minute,app.off_stoppage_time) : '';
    if (app?.captain === '1') listed.unshift('Capitão inicial');
    if (onTime) listed.unshift('Entrou '+onTime);
    if (offTime) listed.push('Saiu '+offTime);
    row.append(node('span', dateLabel(match.date)+(listed.length?' · '+listed.join(' · '):''), 'fixture-detail'));
    const credit = node('span',undefined,'fixture-detail fixture-role');
    credit.append(sourceLink(app?.source_url || events[0]?.source_url || match.source_url,'Fonte'));
    row.append(credit);
    fixtureList.append(row);
  }
}
function comparePlayers(a,b,sort) {
  if (sort === 'name') return byPtBR(a.player,b.player);
  const aTotals = playerTotals(a.player_id), bTotals = playerTotals(b.player_id);
  return ((bTotals[sort]??-1)-(aTotals[sort]??-1)) ||
    ((bTotals.apps??-1)-(aTotals.apps??-1)) || byPtBR(a.player,b.player);
}
function renderPlayerTable() {
  const body = el('player-table');
  const sort = el('player-sort').value || 'goals';
  const active = el('player-choice').value;
  body.replaceChildren();
  playerButtons.clear();
  for (const player of [...players].sort((a,b) => comparePlayers(a,b,sort))) {
    const totals = playerTotals(player.player_id);
    const row = node('tr');
    const name = node('td');
    const button = node('button',displayPlayer(player.player),'player-name-button');
    button.type = 'button';
    button.setAttribute('aria-pressed',player.player_id === active);
    button.addEventListener('click', () => {
      el('player-choice').value = player.player_id;
      renderPlayer();
    });
    playerButtons.set(player.player_id,button);
    name.append(button);
    row.append(name,node('td',statValue(totals.apps),'numeric'),node('td',statValue(totals.starts),'numeric'),
      node('td',statValue(totals.goals),'numeric'),node('td',cardValue(totals.yellows),'numeric'),
      node('td',cardValue(totals.reds),'numeric'));
    body.append(row);
  }
}
function initPlayers() {
  if (!players.length) return;
  el('jogadores').hidden = false;
  el('player-jump').hidden = false;
  const photos = Object.keys(playerData.portraits).length;
  const scope = nfmt.format(tournament.length)+' '+plural(tournament.length)+' no recorte · '+
    nfmt.format(players.length)+' jogadores com entrada registrada. Independente dos filtros de partidas acima.'+
    (photos ? ' Retratos disponíveis para '+nfmt.format(photos)+' de '+nfmt.format(players.length)+'.' : '');
  el('player-scope').textContent = scope;
  el('player-caption').textContent = 'Totais do Mundial. “reg.” indica cartões reportados na fonte sem confirmação de cobertura completa. Traço indica ausência de dado confirmado.';
  for (const player of [...players].sort((a,b) => byPtBR(a.player,b.player))) {
    const option = node('option',displayPlayer(player.player));
    option.value = player.player_id;
    el('player-choice').append(option);
  }
  const byGoals = [...players].sort((a,b) => comparePlayers(a,b,'goals'));
  const featured = byGoals.find(player => playerData.portraits[player.player]) || byGoals[0];
  el('player-choice').value = featured.player_id;
  el('player-choice').addEventListener('change',renderPlayer);
  el('player-sort').addEventListener('change',renderPlayerTable);
  renderPlayerTable();
  renderPlayer();
}
initPlayers();
const leaguePlayerRows = playerData.brazil_player_sample;
const finalPlayerRows = playerData.libertadores_player_events_sample;
const currentExtra = () => el('player-competition').value;
const isLeaguePlayers = () => currentExtra() === 'br';
const extraData = () => isLeaguePlayers() ? leaguePlayerRows : finalPlayerRows;
const extraID = row => isLeaguePlayers() ? row.cbf_player_id : row.player_id;
const extraName = row => isLeaguePlayers() ? row.player_name : row.player;
const leaguePortraits = {'303716':'PEDRO', '305435':'JORGINHO', '310733':'GERSON'};
const finalPortraits = {'flamengo-pedro':'PEDRO','flamengo-jorginho':'JORGINHO','flamengo-gerson':'GERSON'};
function extraPortrait(id) {
  const ids = isLeaguePlayers() ? leaguePortraits : finalPortraits;
  return playerData.portraits[ids[id]];
}
function renderExtra() {
  const rows = extraData().filter(row => extraID(row) === el('extra-choice').value);
  if (!rows.length) return;
  const joint = rows[0];
  const name = displayPlayer(extraName(joint));
  const league = isLeaguePlayers();
  const portrait = extraPortrait(extraID(joint));
  const identity = node('div',undefined,'player-identity');
  const avatar = portrait ? node('img',undefined,'avatar') : node('span',initials(name),'avatar');
  if (portrait) {
    avatar.src = portrait;
    avatar.alt = '';
    avatar.width = 64;
    avatar.height = 64;
  } else avatar.setAttribute('aria-hidden','true');
  const text = node('div');
  text.append(node('h3',name),node('p','Flamengo'+(portrait ? ' · retrato ilustrativo' : ''),'panel-lead'));
  identity.append(avatar,text);
  const summary = node('dl',undefined,'player-stats');
  const card = el('extra-card');
  const covered = new Set(playerData.covered_player_matches[currentExtra()] || []);
  const caution = league ? '' : ' Amostra da final: o denominador não representa a campanha inteira.';
  card.replaceChildren(identity,summary,node('p',participationHelp+caution,'panel-lead'));
  const table = el('extra-table');
  table.replaceChildren();
  if (league) {
    const sum = field => rows.reduce((total,row) => total+row[field],0);
    summary.append(statistic('Jogos com entrada',participationValue(rows,covered)),
      statistic('Titular',nfmt.format(rows.filter(r => r.started === '1').length)),
      statistic('Minutos com acréscimos',nfmt.format(sum('on_field_minutes_including_stoppage'))),
      statistic('Gols',nfmt.format(sum('goals'))),statistic('Amarelos',nfmt.format(sum('yellow_cards'))),
      statistic('Vermelhos',nfmt.format(sum('red_cards'))));
    for (const r of [...rows].sort((a,b) => b.date.localeCompare(a.date))) {
      const row = node('tr');
      row.append(node('td',dateLabel(r.date),'date'),node('td',r.opponent),
        node('td',r.started==='1'?'Titular':'Entrou'),node('td',nfmt.format(r.on_field_minutes_including_stoppage),'numeric'),
        node('td',nfmt.format(r.goals),'numeric'),node('td',nfmt.format(r.yellow_cards),'numeric'),
        node('td',nfmt.format(r.red_cards),'numeric'));
      table.append(row);
    }
  } else {
    const happened = kind => rows.filter(r => r.event_type === kind).length;
    summary.append(statistic('Jogos com entrada',participationValue(rows,covered,row =>
      row.event_type === 'starter' || row.event_type === 'substitution_in')),
      statistic('Participação na final',happened('starter') ? 'Titular' : happened('substitution_in') ? 'Entrou' : '—'),
      statistic('Gols registrados',nfmt.format(happened('goal')+happened('penalty_goal'))),
      statistic('Amarelos registrados',nfmt.format(happened('yellow_card'))));
    for (const r of [...rows].sort((a,b) => Number(a.minute)-Number(b.minute))) {
      const row = node('tr');
      const related = r.related_player_id && finalPlayerRows.find(x => x.player_id === r.related_player_id);
      const ref = node('td');
      ref.append(sourceLink(r.source_url,'Base'),document.createTextNode(' · '),sourceLink(r.verification_url,'Conferência'));
      row.append(node('td',r.event_type==='starter'?'Início':eventMinute(r.minute,r.stoppage_time),'numeric'),
        node('td',r.event_type === 'starter' ? 'Titular' : reportEvent[r.event_type] || r.event_type),
        node('td',related ? displayPlayer(related.player) : '—'), ref);
      table.append(row);
    }
  }
}
function loadExtra() {
  const league = isLeaguePlayers();
  const rows = extraData();
  const grouped = new Map();
  for (const row of rows) {
    if (!grouped.has(extraID(row))) grouped.set(extraID(row),extraName(row));
  }
  const choice = el('extra-choice');
  choice.replaceChildren();
  for (const [id,name] of [...grouped.entries()].sort((a,b) => byPtBR(a[1],b[1]))) {
    const option = node('option',displayPlayer(name));
    option.value = id;
    choice.append(option);
  }
  if (!grouped.size) return;
  choice.value = [...grouped.keys()].find(id => extraPortrait(id)) || choice.children[0].value;
  el('extra-title').textContent = league ? 'Jogadores do Brasileirão Série A de 2025' : 'Jogadores da final da Libertadores de 2025';
  const fixtures = new Set(rows.map(r => r.date+'|'+r.opponent)).size;
  const finalCampaignGames = matches.filter(m => m.competition === 'Copa Libertadores' && m.season === '2025').length;
  const finalsCovered = playerData.covered_player_matches.lib.length;
  const coverageLine = finalsCovered && finalCampaignGames ?
    ' '+nfmt.format(finalsCovered)+' de '+nfmt.format(finalCampaignGames)+' jogos da campanha na base '+(finalsCovered === 1 ? 'tem' : 'têm')+' fichas completas de participação.' : '';
  el('extra-scope').textContent = nfmt.format(fixtures)+' '+plural(fixtures)+' · '+nfmt.format(grouped.size)+' jogadores · '+
    nfmt.format(rows.length)+(league ? ' participações. Recorte restrito à Série A 2025.' :
    ' eventos. Amostra da final: Palmeiras × Flamengo em 29/11/2025.'+coverageLine);
  el('extra-method').textContent = league ?
    'Uma linha por jogo em que o atleta atuou. Minutos incluem acréscimos segundo a metodologia da fonte. Não há chutes, passes, assistências, dribles ou xG.' :
    'Uma linha por evento. Trocas têm registros de entrada e saída. Não há minutos jogados, passes, chutes ou xG. Ausência em outros jogos não significa zero.';
  const sources = el('extra-sources');
  sources.replaceChildren();
  if (league) {
    sources.append(document.createTextNode('Dados adaptados de '),
      sourceLink('https://doi.org/10.5281/zenodo.15207727','Brazilian Soccer Data'),
      document.createTextNode(', de Igor Patrício Michels e Luiz Max Carvalho, sob '),
      sourceLink('https://creativecommons.org/licenses/by/4.0/','CC BY 4.0'),document.createTextNode('.'));
  } else {
    sources.append(document.createTextNode('Dados adaptados dos '),
      sourceLink('https://en.wikipedia.org/w/index.php?title=2025_Copa_Libertadores_final&action=history','contribuidores da Wikipédia'),
      document.createTextNode(' sob '),sourceLink('https://creativecommons.org/licenses/by-sa/4.0/','CC BY-SA 4.0'),
      document.createTextNode('. Partida conferida com a CONMEBOL.'));
  }
  const labels = league ? ['Data','Adversário','Participação','Minutos','Gols','Amarelos','Vermelhos'] :
    ['Minuto','Evento','Jogador relacionado','Fontes'];
  const head = node('tr');
  for (const label of labels) {
    const column = node('th',label);
    column.scope = 'col';
    head.append(column);
  }
  el('extra-head').replaceChildren(head);
  el('extra-caption').textContent = league ? 'Jogos do atleta, do mais recente ao mais antigo.' :
    'Eventos registrados para o atleta na final.';
  renderExtra();
}
function switchPlayerSection() {
  const world = currentExtra() === 'world';
  el('world-players').hidden = !world;
  el('extra-players').hidden = world;
  if (!world) loadExtra();
}
function initPlayerCompetitions() {
  const options = [['world',players],['br',leaguePlayerRows],['lib',finalPlayerRows]];
  for(const [key,values] of options) {
    el('player-opt-'+key).hidden = !values.length;
    el('player-opt-'+key).disabled = !values.length;
  }
  const first = options.find(([,values]) => values.length);
  if (!first) return;
  el('jogadores').hidden = false;
  el('player-jump').hidden = false;
  el('player-competition').value = first[0];
  el('player-competition').addEventListener('change',switchPlayerSection);
  el('extra-choice').addEventListener('change',renderExtra);
  switchPlayerSection();
}
initPlayerCompetitions();
const views = {
  'visao-time': {
    link: 'team-jump',
    title: 'Visão do time',
    intro: 'Compare placares e desempenho por temporada, competição e mando. Os totais descrevem apenas as partidas registradas na base.'
  },
  'partidas': {
    link: 'matches-jump',
    title: 'Partidas do Flamengo',
    intro: 'Consulte os placares e as fontes jogo a jogo. Os filtros são os mesmos da visão do time.'
  },
  'competicoes': {
    link: 'competitions-jump',
    title: 'Competições',
    intro: 'Veja o que está coberto na base e o que ainda não tem partidas registradas.'
  },
  'visao-jogadores': {
    link: 'player-jump',
    title: 'Jogadores do Flamengo',
    intro: 'Explore as fichas individuais por competição. Este recorte não muda com os filtros do time.'
  }
};
function showView(key) {
  const active = Object.hasOwn(views,key) && !el(views[key].link).hidden ? key : 'visao-time';
  for (const [id, view] of Object.entries(views)) {
    el(id).hidden = id !== active;
    el(view.link).setAttribute('aria-current',id === active ? 'location' : 'false');
  }
  el('view-title').textContent = views[active].title;
  el('view-intro').textContent = views[active].intro;
  const teamData = active === 'visao-time' || active === 'partidas';
  el('team-filters').hidden = !teamData;
  el('match-sources').hidden = !teamData;
  el('cup-source-credit').hidden = active === 'visao-jogadores' ||
    !matches.some(match => match.competition === 'Copa do Brasil');
}
const competitionNames = {'FIFA Club World Cup':'Mundial de Clubes da FIFA'};
const coverageGaps = [
  'Copa do Brasil', 'Campeonato Carioca', 'Supercopa Rei', 'Recopa Sul-Americana',
  'Copa Sul-Americana', 'Copa Intercontinental da FIFA', 'Copa Mercosul', 'Copa de Ouro Nicolás Leoz'
];
function renderCompetitions() {
  const grouped = new Map();
  for (const match of matches) {
    if (!grouped.has(match.competition)) grouped.set(match.competition,{count:0,seasons:new Map()});
    const group = grouped.get(match.competition);
    ++group.count;
    group.seasons.set(match.season,(group.seasons.get(match.season)||0)+1);
  }
  el('competition-overview').textContent = nfmt.format(grouped.size)+
    (grouped.size===1?' competição':' competições')+' · '+nfmt.format(matches.length)+' '+plural(matches.length)+
    '. Abrir uma competição mostra todos os mandos e temporadas disponíveis.';
  const cards = el('competition-cards');
  cards.replaceChildren();
  for (const [competition, group] of [...grouped.entries()].sort((a,b) => byPtBR(a[0],b[0]))) {
    const display = competitionNames[competition] || competition;
    const card = node('li',undefined,'competition-card');
    card.append(node('h3',display),node('p',nfmt.format(group.count)+' '+plural(group.count),'competition-count'));
    const seasons = node('ul',undefined,'competition-seasons');
    seasons.setAttribute('aria-label','Temporadas');
    for (const [season, count] of [...group.seasons.entries()].sort((a,b) => byPtBR(a[0],b[0]))) {
      const coverageRow = coverageMetadata.find(row => row.season === season && row.competition === competition);
      const label = season+' · '+nfmt.format(count)+(coverageRow && Number.isSafeInteger(coverageRow.expected) ?
        '/'+nfmt.format(coverageRow.expected) : '')+(coverageRow ? ' · parcial' : '');
      seasons.append(node('li',label,coverageRow ? 'partial' : undefined));
    }
    card.append(seasons);
    if (competition === 'Copa do Brasil') card.append(node('p','Camada CC BY 4.0; totais dos jogos encontrados.','panel-lead'));
    const open = node('button','Ver partidas');
    open.type = 'button';
    open.setAttribute('aria-label','Ver partidas de '+display);
    open.addEventListener('click', () => {
      el('competition').value = competition;
      el('season').value = '';
      el('side').value = '';
      render();
      showView('partidas');
      if (typeof window !== 'undefined') window.location.hash = '#partidas';
    });
    card.append(open);
    cards.append(card);
  }
  const missing = el('competition-missing');
  missing.replaceChildren();
  for (const gap of coverageGaps) {
    if (!grouped.has(gap)) missing.append(node('li',gap));
  }
}
renderCompetitions();
if (typeof window !== 'undefined') {
  showView(window.location.hash.slice(1));
  window.addEventListener('hashchange', () => {
    const key = window.location.hash.slice(1);
    if (key === 'conteudo') return;
    showView(key);
    const main = el('conteudo');
    main.focus({preventScroll:true});
    main.scrollIntoView({block:'start'});
  });
} else showView('visao-time');


for (const id of ['season','competition','side']) el(id).addEventListener('change',render);
el('reset').addEventListener('click', () => {
  for (const id of ['season','competition','side']) el(id).value='';
  render();
});
render();
</script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "matches.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "docs" / "index.html")
    args = parser.parse_args()
    try:
        count = build_dashboard(args.input, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Não foi possível gerar o painel: {error}\n")
    print(f"Painel gerado: {args.output} ({count} partidas)")


if __name__ == "__main__":
    main()
