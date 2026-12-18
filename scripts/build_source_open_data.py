#!/usr/bin/env python3
"""Build the viewer's public observations from the versioned SQLite file only."""
import argparse
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "data" / "flamengo.sqlite"
OUTPUT = ROOT / "docs" / "source-open-data.js"
JSONL_OUTPUT = ROOT / "data" / "source-open-observations.jsonl"

# Each known layer is deliberately allowlisted rather than using any other
# table or newly registered metric source in the SQLite file.
LAYERS = {
    "brazilian-soccer-data": (
        "Brazilian Soccer Data", "Brasileirão Série A", 2025, "brasileirao-serie-a-2025",
        "Série A 2025 · 38 jogos com cobertura individual",
        "https://doi.org/10.5281/zenodo.15207727", "CC-BY-4.0",
        "https://creativecommons.org/licenses/by/4.0/",
        "Adaptado de Brazilian Soccer Data (Igor Patrício Michels e Luiz Max Carvalho)",
    ),
    "libertadores-final-wikipedia": (
        "Wikipedia/CONMEBOL (amostra)", "Copa Libertadores", 2025, "libertadores-2025-final-only",
        "Amostra da final de 2025 · 1 jogo com cobertura individual; não é a campanha inteira",
        "https://en.wikipedia.org/w/index.php?title=2025_Copa_Libertadores_final&oldid=1385594323",
        "CC-BY-SA-4.0", "https://creativecommons.org/licenses/by-sa/4.0/",
        "Adaptado de 2025 Copa Libertadores final (contribuidores da Wikipédia; CONMEBOL só para conferência)",
    ),
    "openfootball-club-worldcup": (
        "OpenFootball", "FIFA Club World Cup", 2025, "fifa-club-world-cup-2025",
        "Mundial de Clubes 2025 · 4 jogos com cobertura individual",
        "https://raw.githubusercontent.com/openfootball/club-worldcup/673cb88e24e687f57a2e658b64cc4c1a222ad9fc/more/2025_clubworldcup-full.txt",
        "CC0-1.0", "https://creativecommons.org/publicdomain/zero/1.0/",
        "Adaptado do OpenFootball/club-worldcup",
    ),
}
EXPECTED_FIXTURE_COUNTS = {
    "brazilian-soccer-data": 38, "libertadores-final-wikipedia": 1, "openfootball-club-worldcup": 4,
}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def total(rows, key):
    values = [row[key] for row in rows]
    need(all(type(value) is int and value >= 0 for value in values), "Métrica individual inválida ou ausente: " + key)
    return sum(values)


def build_rows():
    need(DATABASE.is_file() and DATABASE.resolve() == DATABASE, "Use o SQLite público versionado na pasta data.")
    with sqlite3.connect(DATABASE.as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        db.row_factory = sqlite3.Row
        records = db.execute("""
            SELECT source_layer, competition, season, coverage_scope, source_url, license, license_url,
                   player_id, player_name, match_id, started, goals, yellow_cards, red_cards,
                   recorded_yellow_cards, recorded_red_cards,
                   appearance_coverage, goal_coverage, card_coverage
            FROM player_match_observations
            WHERE source_layer IN (?,?,?)
            ORDER BY source_layer, player_id, match_id
        """, tuple(LAYERS)).fetchall()

    groups = defaultdict(lambda: defaultdict(list))
    fixtures = defaultdict(dict)
    sightings = set()
    preferred_names = {}
    for row in records:
        layer = row["source_layer"]
        _, competition, season, scope, _, url, lic, lic_url, _ = LAYERS[layer]
        need((row["competition"], row["season"], row["coverage_scope"], row["source_url"], row["license"], row["license_url"])
             == (competition, season, scope, url, lic, lic_url), "Fonte pública, licença ou recorte divergente: " + layer)
        key = (layer, row["player_id"], row["match_id"])
        need(key not in sightings, "Aparição duplicada: " + str(key))
        sightings.add(key)
        coverage = tuple(row[name] for name in ("appearance_coverage", "goal_coverage", "card_coverage"))
        need(fixtures[layer].setdefault(row["match_id"], coverage) == coverage, "Cobertura inconsistente na partida.")
        groups[layer][row["player_id"]].append(row)
        # Identity links in the view already did the reconciliation. Prefer its
        # Brazilian source's display spelling where this identity is known.
        preferred_names.setdefault(row["player_id"], row["player_name"])
        if layer == "brazilian-soccer-data":
            preferred_names[row["player_id"]] = groups[layer][row["player_id"]][0]["player_name"]

    result = []
    for layer, (provider, competition, season, _, scope_label, url, lic, lic_url, credit) in LAYERS.items():
        covered = {mid for mid, flags in fixtures[layer].items() if flags[0] == "complete"}
        need(len(covered) == EXPECTED_FIXTURE_COUNTS[layer] and covered == set(fixtures[layer]),
             "A quantidade de jogos cobertos mudou; revise o escopo exibido: " + layer)
        records_complete_goals = all(flags[1] == "complete" for flags in fixtures[layer].values())
        records_complete_cards = all(flags[2] == "complete" for flags in fixtures[layer].values())
        records_observed_cards = all(flags[2] in ("complete", "observed", "partial") for flags in fixtures[layer].values())
        attribution = f"{credit}; agregação pelo Fla Labs. Licença: {lic} ({lic_url})."
        for pid, per_player in groups[layer].items():
            eligible = [r for r in per_player if r["match_id"] in covered]
            need(eligible and len(eligible) <= len(covered), "Aparições incompatíveis com a cobertura.")
            need(all(r["started"] in (0, 1) for r in eligible), "Titularidade inválida.")
            if layer == "libertadores-final-wikipedia":
                need(covered == {"8f988b9eda2f30b01668"}, "A amostra da Libertadores não corresponde à final documentada.")

            def emit(metric, value, note=""):
                result.append({
                    "player": preferred_names[pid],
                    "provider": provider,
                    "competition": competition,
                    "season": str(season),
                    "club": "Flamengo",
                    "scope": scope_label,
                    "metric": metric,
                    "value_display": str(value),
                    "source_url": url,
                    "status": "observed",
                    "notes": f"{note} {attribution}".strip(),
                    "player_key": pid,
                    "license": lic,
                    "license_url": lic_url,
                    "attribution": credit + "; agregação pelo Fla Labs.",
                })

            emit("Jogos em que entrou / jogos com cobertura", f"{len(eligible)}/{len(covered)}",
                 "O numerador inclui titulares e reservas que entraram; o denominador conta só jogos cobertos neste recorte.")
            emit("Jogos como titular", total(eligible, "started"))
            if records_complete_goals:
                emit("Gols", total(eligible, "goals"), "Gols contra não são contabilizados neste campo.")
            if records_complete_cards:
                emit("Cartões amarelos", total(eligible, "yellow_cards"))
                emit("Cartões vermelhos", total(eligible, "red_cards"))
            elif records_observed_cards:
                for label, key in (("Cartões amarelos registrados", "recorded_yellow_cards"),
                                   ("Cartões vermelhos registrados", "recorded_red_cards")):
                    value = total(eligible, key)
                    if value:
                        emit(label, value, "Apenas eventos registrados; sem garantia de cobertura total de cartões.")
    return result


def render():
    rows = build_rows()
    # JSON per observation keeps the checked-in diff legible without requiring
    # any external script, API or fetch. Escape markup and JS line separators.
    def encode(row):
        return (json.dumps(row, ensure_ascii=False, separators=(",", ":"))
                .replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))

    prefix = (
        "/* Gerado por python3 scripts/build_source_open_data.py. Apenas fontes públicas licenciadas.\n"
        " * Linhas Série A: CC BY 4.0 (Brazilian Soccer Data); amostra da final: CC BY-SA 4.0 (Wikipédia).\n"
        " * Linhas Mundial: CC0 1.0 (OpenFootball). Atribuição e links de licença em cada observação. */\n"
        '"use strict";\n'
        "globalThis.FlaOpenObservations = [\n"
    )
    encoded = list(map(encode, rows))
    js = (prefix + ",\n".join(encoded) + "\n];\n").encode("utf-8")
    jsonl = ("\n".join(encoded) + "\n").encode("utf-8")
    return {OUTPUT: js, JSONL_OUTPUT: jsonl}, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verifique a reprodução byte a byte")
    args = parser.parse_args()
    outputs, rows = render()
    for path, contents in outputs.items():
        if args.check:
            if not path.is_file() or path.read_bytes() != contents:
                raise SystemExit(f"{path.relative_to(ROOT)} não corresponde ao SQLite público.")
        else:
            path.write_bytes(contents)
    print(f"{len(rows)} observações públicas; {len({row['player_key'] for row in rows})} jogadores.")


if __name__ == "__main__":
    main()
