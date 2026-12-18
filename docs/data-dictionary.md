# Dicionário de dados

## `matches` (CSV, JSONL e SQLite)

Um registro por jogo do Flamengo com placar final no snapshot consultado. CSV e JSONL são UTF-8 e têm as mesmas colunas. Em JSONL, cada linha é um objeto JSON independente. No CSV, valores numéricos são escritos como dígitos; JSONL e SQLite preservam os tipos numéricos. Os campos abaixo têm valor nos jogos importados.

| Campo | Tipo | Interpretação |
| --- | --- | --- |
| `match_id` | texto | Identificador único gerado pelo projeto. Não é ID oficial de um fornecedor. |
| `date` | texto, `YYYY-MM-DD` | Data escrita na fonte. Não inclui hora nem fuso; não use como instante de início da partida. |
| `competition` | texto | Nome canônico da competição utilizado pelo projeto. |
| `season` | inteiro, 4 dígitos | Temporada do arquivo de origem. Agrupe pelo par `competition, season`, não apenas por ano. |
| `home_team` | texto | Equipe nominalmente mandante na fonte. |
| `away_team` | texto | Equipe nominalmente visitante na fonte. |
| `home_goals` | inteiro ≥ 0 | Gols do mandante no placar final de campo (inclui prorrogação quando reportada; exclui a disputa por pênaltis). |
| `away_goals` | inteiro ≥ 0 | Gols do visitante no placar final de campo, com a mesma regra do mandante. |
| `venue_side` | `home`, `away` | Lado nominal do Flamengo no placar. Pode ser nominal em campo neutro; não é localização geográfica. |
| `opponent` | texto | Nome do adversário no dado normalizado. A grafia pode diferir da de outros sites; não faça junção entre fornecedores só pelo nome. |
| `goals_for` | inteiro ≥ 0 | Gols do Flamengo: `home_goals` quando `venue_side=home`; `away_goals` no outro caso. |
| `goals_against` | inteiro ≥ 0 | Gols do adversário, lidos da outra posição do placar. |
| `result` | `W`, `D`, `L` | Vitória, empate ou derrota do Flamengo a partir dos gols. Não indica classificação em mata-mata. |
| `source_id` | texto | Identificador do snapshot de origem, presente em `data/sources.json` e na tabela SQLite `sources`. |
| `source_url` | texto (URL) | Endereço do arquivo de origem; pode conter vários jogos. Use com `match_id` e data para localizar a linha correspondente. |

A tabela não contém pênaltis de desempate. `result` descreve o placar de campo, não quem avançou de fase. Por exemplo, a derrota por 0–1 diante do Estudiantes em 25/09/2025 continua `L` embora o Flamengo tenha avançado no confronto. Compare temporadas só depois de verificar tamanho de amostra e status de cobertura.

## `sources` (JSON e SQLite)

Cada registro corresponde à versão de um arquivo publicado por uma fonte para uma competição e temporada.

- Identidade e direitos: `source_id`, `source_url`, `competition`, `season`, `license`, `license_url`.
- Reprodutibilidade: `upstream_path` identifica o arquivo original; `raw_path` aponta para a cópia local, relativa à raiz do repositório; `upstream_commit` fixa a revisão; `upstream_blob_sha` é o identificador Git do conteúdo; `raw_sha256` é a impressão dos bytes do arquivo armazenado. Os dois hashes não são intercambiáveis.
- Em `sources.json`, `coverage` registra `status`, quantidade esperada de **jogos do Flamengo** no recorte, quantidade com placar terminado, quantidade identificada sem placar e primeira/última datas com placar. Quando presentes, `listed_flamengo_fixtures` conta os confrontos identificados na fonte e `excluded_administrative_matches` conta os descartados pelo motivo indicado no manifesto. `expected_flamengo_matches` é referência para checar cobertura; não é dado extraído do placar. Datas de cobertura são nulas se não houver jogos concluídos, quando aplicável.
- No SQLite, os campos de `coverage` aparecem diretamente na tabela, com `status` como `coverage_status`. `metadata_json` preserva o objeto original da fonte.

## Visões SQLite

| Visão | Granularidade | Campos calculados |
| --- | --- | --- |
| `season_summary` | Competição e temporada | `matches_played`, `wins`, `draws`, `losses`, `goals_for`, `goals_against`, `goal_difference` e `points`. Pontos = 3 por vitória + 1 por empate no Brasileirão Série A, para os jogos observados; `NULL` fora dele. |
| `recent_form` | Jogo | Colunas de `matches` mais `match_rank`. Rank 1 é o jogo mais recente por competição e temporada. Aplique `match_rank <= N` para recortar a forma recente. |

### O que não está na base

Amostras sem jogos não representam zero desempenho. O esquema de partidas não oferece dados por jogador ou por evento. A camada de jogadores abaixo cobre apenas os quatro jogos do Mundial de Clubes de 2025. Não há chutes, assistências, xG, xPass, dribles, passes, posse, posição de jogadores ou bola, odds, feed ao vivo nem resultados projetados no dataset distribuído. O arquivo auxiliar [`data/world_cup_goals.csv`](world-cup-events.md) inclui também os gols dos adversários nesses jogos. Não há conversão válida de “gols” em “xG”. Eventos e métricas licenciados poderão entrar depois, em tabelas separadas com cobertura própria.


## `players`

Cadastro histórico de jogadores do Flamengo observados no recorte. Não representa toda a lista de inscritos do torneio nem o elenco de hoje.

| Campo | Tipo | Interpretação |
| --- | --- | --- |
| `player_id` | texto | Chave do projeto, com prefixo `flamengo-` e grafia normalizada. Não é identificador oficial ou global. |
| `player` | texto | Nome exibido, derivado da grafia do registro de origem. |
| `team` | texto | Flamengo, equipe do jogador no recorte histórico. |
| `source_url` | URL | Arquivo versionado que sustenta o cadastro e os eventos. |

## `player_appearances`

Um jogador do Flamengo que entrou em campo em uma partida do recorte por linha. Jogadores que ficaram no banco e não entraram não constituem aparições.

| Campos | Tipo | Interpretação |
| --- | --- | --- |
| `match_id`, `player_id` | texto | Chaves de `matches` e `players`; juntas identificam a aparição. |
| `date`, `competition`, `team`, `opponent`, `player` | texto | Contexto e rótulos para consulta, sem precisar juntar as tabelas. |
| `starter`, `captain` | inteiro `1` ou `0` | Indicadores de titularidade e marca de capitão no registro da partida. |
| `on_minute`, `on_stoppage_time` | inteiro ou vazio | Momento de entrada e acréscimo, quando indicado. A entrada de titular pode ser representada no início da partida. |
| `off_minute`, `off_stoppage_time` | inteiro ou vazio | Momento de saída e acréscimo, se constarem. Campo vazio não comprova que jogou exatos 90 minutos. |
| `source_url` | URL | Arquivo que sustenta a observação. |

## `player_events`

Um evento registrado para um jogador do Flamengo por linha. Isso cobre só os quatro jogos indicados.

| Campos | Tipo | Interpretação |
| --- | --- | --- |
| `match_id`, `player_id` | texto | Chaves de jogo e atleta do Flamengo envolvido. |
| `date`, `competition`, `team`, `opponent`, `player` | texto | Contexto e rótulos da observação. |
| `event_type` | texto | `goal` (gol), `penalty_goal` (gol de pênalti no jogo), `own_goal` (gol contra), `yellow_card`, `red_card`, `substitution_in`, `substitution_out`. O esquema aceita amarelos e vermelhos, mas só inclui cartões explicitamente registrados. |
| `minute`, `stoppage_time` | inteiro; adicional opcional | Minuto exibido e adicional quando escrito separadamente. Não são segundos jogados. |
| `credited_team` | texto ou vazio | Equipe para a qual o gol conta no placar. Pode ser o adversário em gol contra. |
| `related_player_id` | texto ou vazio | Outro atleta do Flamengo em uma substituição pareada, quando informado. |
| `source_url` | URL | Arquivo que sustenta o evento. |

## `player_coverage.json`

Cobertura das observações de jogadores por `match_id`, em `matches`. Cada entrada registra `appearances`, `goals` e `cards`. `complete` significa que a cobertura foi validada no recorte; `observed` indica que há registros na fonte, sem confirmar que ela lista todos os eventos dessa categoria. Partida sem entrada não tem cobertura declarada.

## `player_metrics` (importação opcional)

Uma medição autorizada por jogo, jogador, métrica, fonte e escopo. A tabela fica vazia se `data/player_metrics.csv` não vier no conjunto local.

| Campos | Tipo | Interpretação |
| --- | --- | --- |
| `match_id`, `player_id` | texto | Chaves do jogo e jogador. |
| `metric`, `scope` | texto | Identificador da métrica e recorte de medição, conforme a definição da fonte. |
| `value`, `unit` | número e texto | Valor informado e unidade explícita. |
| `source_id`, `source_url` | texto e URL | Proveniência da medição. A fonte precisa estar cadastrada e autorizada em `metric_sources` no manifesto. |

A chave é `(match_id, player_id, metric, source_id, scope)`. Consulte também [as regras de importação e fotos](players.md).
