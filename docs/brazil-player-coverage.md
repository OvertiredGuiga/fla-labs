# Brasileirão 2025: jogadores do Flamengo

[`data/brazil_player_sample.csv`](../data/brazil_player_sample.csv) contém **597 aparições de 43 jogadores nos 38 jogos** da Série A 2025. É uma camada separada da tabela de jogadores do Mundial; o identificador `match_id` faz a junção com `data/matches.csv`. Não é uma cobertura individual da Libertadores nem de outras temporadas.

## Fonte e licença

**Brazilian Soccer Data**, Igor Patrício Michels e Luiz Max Carvalho, [DOI 10.5281/zenodo.15207727](https://doi.org/10.5281/zenodo.15207727). A compilação processada na pasta `results/` é [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), conforme a [licença dos dados](https://github.com/BrazilianFootball/Data/blob/f843c814c550808ae50cdb01c39680f90a01513a/LICENSE-DATA) e o [metadado de publicação](https://github.com/BrazilianFootball/Data/blob/f843c814c550808ae50cdb01c39680f90a01513a/.zenodo.json). A licença MIT do código do fornecedor não se aplica a este CSV.

Os dados foram obtidos de dois arquivos já processados, no commit `f843c814c550808ae50cdb01c39680f90a01513a`:

| Arquivo | Git blob |
|---|---|
| [Serie_A_2025_games.json](https://github.com/BrazilianFootball/Data/blob/f843c814c550808ae50cdb01c39680f90a01513a/results/processed/Serie_A_2025_games.json) | `4d30678b8250b7ad5ef92a5289466cfcf84e492e` |
| [Serie_A_2025_squads.json](https://github.com/BrazilianFootball/Data/blob/f843c814c550808ae50cdb01c39680f90a01513a/results/processed/Serie_A_2025_squads.json) | `b711bfadce95985ded9b4242c751b35f2f8434e8` |

Os mantenedores indicam as súmulas públicas da CBF como origem da compilação. Não obtivemos ou incluímos PDFs, textos de súmula ou dados diretamente da CBF, 365Scores ou Sofascore. A licença acima é a declarada pelos compiladores de `results/`, não uma autorização atribuída à CBF para republicar seus materiais originais. Os [termos do site da CBF](https://www.cbf.com.br/termos-de-uso) devem ser avaliados para qualquer ingestão direta do site.

## Transformações e validação

- Filtramos os jogos com `Flamengo / RJ`, transformamos data em ISO e conferimos data, placar e lado do Flamengo antes de ligar a partida ao `match_id`.
- `source_match_code` identifica o jogo no arquivo upstream. `cbf_player_id` e `shirt_number` vêm da relação da partida. São IDs da fonte e não devem ser equiparados por nome ao ID de outra base.
- `player_name` é uma forma curta normalizada; `player_label_source` conserva, para verificação, o rótulo da fonte sem o número de camisa ou o ID. O rótulo pode ter abreviações e reticências da fonte.
- `started` é 1 se o atleta aparece no primeiro segmento, 0 se entrou depois. Só entram atletas com tempo em campo; não é uma lista completa dos inscritos no banco.
- `on_field_minutes_including_stoppage` soma o tempo dos segmentos em que o atleta aparece na equipe. Inclui acréscimos segundo a metodologia da fonte; pode passar de 90 e não equivale aos minutos padrão de um fornecedor comercial.
- `goals` conta eventos por jogador nos segmentos. `yellow_cards` e `red_cards` vêm das categorias separadas do arquivo de jogo, filtradas pelo Flamengo e ligadas ao atleta pela camisa na partida.
- Os 38 jogos tiveram 11 titulares conciliados por partida. Os totais de **78 gols, 78 amarelos e 5 vermelhos** batem com a [tabela oficial da CBF](https://www.cbf.com.br/futebol-brasileiro/tabelas/campeonato-brasileiro/serie-a/2025). A tabela oficial foi usada somente para conferência.

Não existem colunas de passes, assistências, chutes, dribles, xG ou eventos ao vivo nesta camada. O arquivo não representa a temporada 2025 inteira do Flamengo fora da Série A. Para a Libertadores, a fonte CC0 de resultados continua sem cobertura individual equivalente. A [StrikerAPI](https://strikerapi.com/copa-libertadores) anuncia dados detalhados em sua API para essa competição, mas [não permite redistribuir](https://strikerapi.com/docs/usage-rights) o conteúdo como dataset; uma integração com licença própria e separada da distribuição pública é um caminho diferente.
