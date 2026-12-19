# Fla Labs

[Português (Brasil)](README.pt-BR.md) · **English**

Fla Labs is an offline data lab for exploring Flamengo’s completed matches. Use it to compare seasons, look up opponents, or query documented player records with SQL, a spreadsheet, or an AI agent. This is a historical dataset, not a live feed or a current-squad tracker.

## Open baseline

| Competition | Coverage | Matches |
| --- | --- | ---: |
| Brasileirão Série A | 2023–2025 complete within scope; 2026 partial (28 of 38) | 142 |
| Copa Libertadores | 2023–2025 complete within scope; 2026 partial (5 of 8 listed matches) | 36 |
| FIFA Club World Cup | All four Flamengo matches in 2025 | 4 |
| [Copa do Brasil](docs/copa-do-brasil-coverage.md) | 2023–2026, scores only | 26 |
| **Total** | | **208** |

Open-baseline player records are limited to the [2025 Brasileirão](docs/brazil-player-coverage.md), [2025 Libertadores final](docs/libertadores-sample.md), and [2025 Club World Cup](docs/world-cup-events.md). Coverage and metrics vary by source. The open baseline does not include individual shots, xG, assists, passes, dribbles, or tracking coordinates. Missing values are not zeros. See [how to read appearances](docs/participacoes.md), the [source audit](docs/official-competition-sources.md), and [cross-checks](docs/cross-checks.md).

## Start here

| To | Open |
| --- | --- |
| Explore team, match and player charts | Download the repository and open [the offline dashboard](docs/index.html). |
| Browse the separate `fladata.txt` dataset | Download the repository and open the [fladata.txt explorer](docs/fladata/index.html). For standalone analysis, download the [CSV snapshot](data/fladata-snapshot-v1-csv.zip). This dataset stays separate from the open baseline and the private workbook viewer. |
| Inspect sources or load local JSONL | Open [the source browser](docs/fontes.html) or read [the local import guide](docs/consulta-de-fontes.md). Open records, public examples, and local files stay separate. |
| Work in a spreadsheet, Python, or R | Use [match results](data/matches.csv) and [Copa do Brasil scores](data/copa_do_brasil_matches.csv). |
| Query with an AI agent | Start with [agent guidance](AGENTS.md), the [data dictionary](docs/data-dictionary.md), [match JSONL](data/matches.jsonl), and [338 sourced public player observations](data/source-open-observations.jsonl). |
| Query by season or opponent | Build SQLite and try [the SQL examples](examples/). |
| Build a private copy with your own XLSX already loaded | Use the [offline workbook builder](docs/planilha-local.md). The generated copy is separate from the public dashboard. Do not commit the output or the workbook. |

The main dashboard and technical documents are currently in Brazilian Portuguese. The fladata.txt explorer and private workbook viewer open in English and offer a Brazilian Portuguese option. Data and source labels are not translated.

## Run locally

The standard build uses Python 3 without third-party packages. The optional private workbook builder requires `openpyxl`.

```sh
python3 scripts/build_data.py --check
python3 scripts/build_players.py --source data/raw/club-world-cup-2025-detailed.txt
python3 scripts/build_sqlite.py
python3 scripts/build_player_dossiers.py
python3 scripts/build_dashboard.py
python3 -m unittest discover -s tests
```

For example, after building SQLite, run `sqlite3 -header -column data/flamengo.sqlite < examples/home_away.sql`. When reporting results, include the season, competition, denominator, and coverage. Compare only like-for-like measurements. Do not infer player performance from scores or fill missing metrics with zeros. See the [player guide](docs/players.md) for adding appropriately licensed metrics.

## Sources and licenses

The original code and documentation use the [MIT license](LICENSE). [OpenFootball scores and events](docs/SOURCES.md#dados-que-entram-no-projeto) use CC0 1.0. [Copa do Brasil scores](docs/copa-do-brasil-coverage.md) and [Brasileirão player data](docs/brazil-player-coverage.md) use CC BY 4.0. [Libertadores final player data](docs/libertadores-sample.md) uses CC BY-SA 4.0. [Portraits](docs/player-media.md) have their own permissions. See [source metadata](data/sources.json) and [coverage notes](docs/SOURCES.md) before using or redistributing data. No private workbook is included.

The [separate fladata.txt dataset](docs/SOURCES.md#consulta-separada-de-fladatatxt) has no open data license asserted here. The repository’s code license and the licenses documented for the open baseline are not assigned to this dataset. The TXT identifies the explorer’s input, not an upstream provider or license.

Fla Labs is independent and is not affiliated with Flamengo, OpenFootball, the CBF, 365Scores, or Sofascore.
