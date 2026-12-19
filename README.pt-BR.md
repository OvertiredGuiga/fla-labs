# Fla Labs

**Português (Brasil)** · [English](README.md)

Resultados do Flamengo em formatos que você consegue consultar, versionar e passar para agentes de IA. A primeira versão traz jogos concluídos de competições selecionadas, com placar, adversário, mando, resultado e fonte em cada linha. As fichas de jogadores cobrem o Brasileirão 2025, os quatro jogos do Mundial de Clubes de 2025 e a final da Libertadores de 2025, com métricas que variam por fonte. Os gráficos mostram o que a amostra permite calcular, sem estimar dados ausentes.

**Este não é um feed ao vivo.** A base não traz chutes, xG, assistências, passes, dribles nem coordenadas da bola ou dos jogadores. A cobertura de jogadores é histórica e não representa o elenco atual nem toda a campanha da Libertadores. [365Scores e Sofascore](docs/SOURCES.md#referências-visuais-não-importadas) servem de referência; os placares das três primeiras competições vêm do OpenFootball; a Copa do Brasil usa uma [compilação separada](docs/copa-do-brasil-coverage.md).

Consulte a [auditoria de fontes oficiais e dos dois provedores](docs/official-competition-sources.md) para ver quais métricas individuais foram encontradas, por competição e escopo. A [consulta de fontes](docs/fontes.html) abre com **números reais da base aberta**, com origem e cobertura por recorte. Ela também tem um exemplo público pontual e pode ler um arquivo local sem upload. Os três modos ficam separados.

## Cobertura desta versão

| Competição | Temporadas | Jogos na base |
| --- | --- | ---: |
| Brasileirão Série A | 2023, 2024 e 2025 completos no recorte; 2026 parcial (28 de 38) | 142 |
| Copa Libertadores | 2023, 2024 e 2025 completos no recorte; 2026 parcial (5 de 8 confrontos listados) | 36 |
| Mundial de Clubes | 2025, quatro partidas do Flamengo | 4 |
| [Copa do Brasil](docs/copa-do-brasil-coverage.md) | 2023 a 2026; somente placares | 26 |
| **Total** | | **208** |

A lista de jogos não é a história completa do clube. Confira os detalhes dos 182 placares CC0 em [`data/sources.json`](data/sources.json) e dos 26 da Copa do Brasil em [sua nota de cobertura](docs/copa-do-brasil-coverage.md).

### Dados por jogador em 2025

| Competição | Cobertura individual | Dados incluídos |
| --- | --- | --- |
| [Brasileirão](docs/brazil-player-coverage.md) | 38 jogos, 43 jogadores | Titularidade, minutos com acréscimos, gols e cartões |
| [Libertadores](docs/libertadores-sample.md) | Final, 14 jogadores | Titulares, substituições, gol e amarelos registrados |
| [Mundial](docs/world-cup-events.md) | 4 jogos, 24 jogadores | Titularidades, substituições, gols e cartões registrados |

Veja [como ler jogos disputados (X/Y)](docs/participacoes.md), com o denominador de cada competição.

Passes, assistências e chutes por jogador ainda não estão incluídos. O [relatório de cruzamento](docs/cross-checks.md) conserva valores divergentes sem tirar média nem tratar ausências como zero.

## Comece por aqui

| Quero… | Onde começar |
| --- | --- |
| Explorar os gráficos e jogos | Abra [`docs/index.html`](docs/index.html) no navegador depois de baixar o repositório. O painel funciona offline e tem as abas **Visão do time**, **Partidas**, **Jogadores** e [**Competições**](docs/competitions.md). |
| Consultar o `fladata.txt` | Baixe e extraia o repositório; abra a [consulta do fladata.txt](docs/fladata/index.html) e selecione Português (Brasil). Para análise fora do painel, baixe o [ZIP com CSVs](data/fladata-snapshot-v1-csv.zip). A consulta é separada da base aberta e do leitor de arquivos privados. |
| Conferir uma fonte ou ler observações locais | Baixe e extraia o repositório; abra [`docs/fontes.html`](docs/fontes.html). Comece pelos números da base aberta ou siga [o guia de consulta e importação local](docs/consulta-de-fontes.md). |
| Gerar uma cópia privada com seu XLSX já carregado | Use o [gerador offline da planilha](docs/planilha-local.md). O arquivo e a saída não entram no Git. |
| Entregar dados a um agente | Use [`data/source-open-observations.jsonl`](data/source-open-observations.jsonl) para os 338 números públicos por atleta, com fonte, licença e recorte em cada linha. Para placares, use [`data/matches.jsonl`](data/matches.jsonl). Passe também [`AGENTS.md`](AGENTS.md) e [o dicionário](docs/data-dictionary.md). |
| Usar planilha, Python ou R | Use [`data/matches.csv`](data/matches.csv) e o [CSV da Copa do Brasil](data/copa_do_brasil_matches.csv), em UTF-8. |
| Consultar jogadores | Use [o guia de jogadores](docs/players.md), [`data/players.csv`](data/players.csv) e o [exemplo de titularidades, gols e cartões](examples/player_summary.sql). |
| Ver os gols do Mundial de 2025 | Leia [as notas de junção e cobertura](docs/world-cup-events.md) e use [`data/world_cup_goals.csv`](data/world_cup_goals.csv). |
| Consultar por temporada ou adversário | Gere o SQLite e rode os [exemplos SQL](examples/). |
| Saber o que está coberto | Confira [`data/sources.json`](data/sources.json) e [as notas de origem e cobertura](docs/SOURCES.md). |

## Rodar localmente

Com Python 3 e sem instalar bibliotecas de terceiros:

```sh
python3 scripts/build_data.py --check
python3 scripts/build_players.py --source data/raw/club-world-cup-2025-detailed.txt
python3 scripts/build_sqlite.py
python3 scripts/build_player_dossiers.py
python3 scripts/build_dashboard.py
```

O primeiro comando confere os placares versionados; os seguintes reconstroem a camada do Mundial, o SQLite e o painel.

Se tiver o comando `sqlite3` instalado, rode os exemplos direto no terminal:

```sh
sqlite3 -header -column data/flamengo.sqlite < examples/season_summary.sql
sqlite3 -header -column data/flamengo.sqlite < examples/recent_form.sql
sqlite3 -header -column data/flamengo.sqlite < examples/home_away.sql
sqlite3 -header -column data/flamengo.sqlite < examples/player_summary.sql
sqlite3 -header -column data/flamengo.sqlite < examples/head_to_head.sql
```

Sem a ferramenta de terminal, use o SQLite que já vem com Python:

```python
from pathlib import Path
import sqlite3

query = Path("examples/season_summary.sql").read_text(encoding="utf-8")
with sqlite3.connect("file:data/flamengo.sqlite?mode=ro", uri=True) as db:
    db.row_factory = sqlite3.Row
    for row in db.execute(query):
        print(dict(row))
```

## Para usar com um agente

Passe esta instrução junto com o repositório:

> Leia `AGENTS.md` e o dicionário antes de consultar. Compare o aproveitamento do Flamengo como mandante e visitante no Brasileirão por temporada. Informe o número de jogos de cada grupo, a fórmula, a cobertura da amostra e os arquivos consultados. Se eu pedir xG, passes ou chutes e a métrica não existir, diga que não está disponível. Não estime usando o placar.

Por exemplo, em 2025, a consulta de mando retorna **82,5% de aproveitamento nominal como mandante** (47 de 57 pontos possíveis) e **56,1% como visitante** (32 de 57), com 19 jogos em cada recorte. Juntos são 79 pontos em 38 partidas, total que bate com a [classificação oficial da CBF](https://www.cbf.com.br/futebol-brasileiro/tabelas/campeonato-brasileiro/serie-a/2025). É uma comparação descritiva, não uma medida de efeito causal do mando.

No SQLite, use `all_match_results` para consultar também a Copa do Brasil e `player_match_observations` para as fichas individuais das três competições cobertas. O agente pode se apoiar em `matches` para perguntas de jogo a jogo, em `season_summary` para totais e em `recent_form` para o recorte dos últimos N jogos por competição e temporada. Os pontos no Brasileirão são calculados a partir dos resultados incluídos, não copiados de uma classificação oficial. Para perguntas sobre atletas, consulte `players`, `player_appearances` e `player_events`. As tabelas históricas do Mundial e os registros do Brasileirão e da Libertadores preservam a granularidade de cada fonte. A tabela opcional `player_metrics` não contém métricas nesta versão.

## Como ampliar

1. Escolha uma fonte que permita o uso e a redistribuição pretendidos. Registre a licença, URL, versão e cobertura antes de incorporar os dados.
2. Para novos placares do OpenFootball, versione uma cópia da fonte em `data/raw/`, atualize em `data/sources.json` as referências, checksums e contagens esperadas. Rode `python3 scripts/build_data.py --update-manifest` para recalcular a cobertura e gerar as saídas. Não edite só o CSV ou o JSONL.
3. Recrie o SQLite e o painel (`python3 scripts/build_dashboard.py`), rode os testes com `python3 -m unittest discover -s tests` e confira se o painel reflete o novo recorte. Revise no diff correções de placar, duplicidades e lacunas.
4. Para adicionar chutes, passes ou outros dados individuais, use a [importação opcional de métricas](docs/players.md#adicionar-métricas-licenciadas). Anote unidade, definição e origem de cada métrica. Se duas fontes definem xG ou desarme de forma diferente, mantenha os valores separados.

Projeto independente. Sem afiliação com o Flamengo, o OpenFootball, a CBF, o 365Scores ou a Sofascore.

## Licenças

O código e a documentação originais do Fla Labs estão sob [MIT](LICENSE). Os calendários, placares e gols normalizados vêm de [fontes do OpenFootball sob CC0 1.0](docs/SOURCES.md#dados-que-entram-no-projeto). Os [placares da Copa do Brasil](docs/copa-do-brasil-coverage.md) e a camada individual do [Brasileirão](docs/brazil-player-coverage.md) usam CC BY 4.0. A camada da [final da Libertadores](docs/libertadores-sample.md) usa CC BY-SA 4.0. Essas licenças se mantêm nas exportações e nos dados incorporados ao painel. Os [retratos](docs/player-media.md) têm suas permissões próprias. Links para outros sites não fazem parte do conjunto CC0; materiais dos sites vinculados mantêm seus próprios direitos e termos.
