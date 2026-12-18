# Guia para agentes: Fla Labs

Use esta base para análise descritiva de **resultados concluídos**. Antes da primeira consulta, leia [o dicionário](docs/data-dictionary.md) e [as notas sobre fontes](docs/SOURCES.md). A cobertura e a versão de cada fonte ficam em [`data/sources.json`](data/sources.json).

## Consulte sem improvisar

1. Use `data/matches.jsonl` se quiser ler um registro por linha, ou `data/matches.csv` em uma ferramenta tabular. No SQLite gerado por `python3 scripts/build_sqlite.py`, a tabela `matches` tem a mesma granularidade: um jogo concluído do Flamengo por linha.
2. Filtre por `competition` e `season` antes de comparar campanhas. Para períodos, use `date` e declare se as pontas do intervalo estão incluídas. Para mando, use `venue_side`; mando nominal não é o mesmo que estádio ou vantagem de jogar em casa.
3. Use `goals_for`, `goals_against` e `result` (W/D/L) para a perspectiva fixada do Flamengo. `home_goals` e `away_goals` seguem a perspectiva do placar original. Não troque as duas.
4. Informe numerador, denominador e tamanho de amostra. Aproveitamento no Brasileirão = `100 × (3 × vitórias + empates) / (3 × jogos observados)`; percentual de vitórias = `100 × vitórias / jogos observados`. Sem jogos, diga “sem jogos na amostra”, não calcule 0%.
5. Se cobertura parcial, declare isso junto do resultado. Não apresente pontos calculados como tabela oficial, nem faça previsão, avaliação de jogador ou inferência tática com base apenas no placar.
6. Preserve a distinção entre **ausente** e **zero**. `0` gols é um valor observado. xG, assistências, passe, drible, chute, posse, dados ao vivo e tracking não estão disponíveis no dataset distribuído: responda “não disponível na base”. Não complete com zeros, valores hipotéticos ou números de outra fonte. As fontes individuais têm recortes próprios: [38 jogos do Brasileiro](docs/brazil-player-coverage.md), [a final da Libertadores](docs/libertadores-sample.md) e [4 jogos do Mundial](docs/players.md), todos de 2025. Não confunda essas amostras com o elenco atual.
7. Para jogos citados, inclua `match_id`, data e fonte; para agregados, indique filtros, quantidade de partidas e versão da fonte. Use `source_id` para localizar o registro em `data/sources.json`. Não deduza o fuso ou horário de início a partir de `date`.

## Perguntas sobre jogadores

- Use `player_id` e `match_id` para junções. Não associe atletas de fontes diferentes por inicial, apelido, grafia parecida ou número de camisa sem confirmar a identidade.
- Consulte [`player_appearances`](docs/data-dictionary.md#player_appearances) para presenças e titularidades e [`player_events`](docs/data-dictionary.md#player_events) para eventos explícitos. Agregue presenças e eventos em separado antes de juntá-los para não multiplicar contagens.
- Gols a favor do atleta no Fla Labs incluem `goal` e `penalty_goal` creditados ao Flamengo; `own_goal` fica separado. Não some o mesmo gol do CSV auxiliar do Mundial com o evento de jogador.
- Mostre zero cartões registrados apenas dentro do recorte observado e com essa qualificação. Para jogador ou jogo fora do recorte, devolva “não há cobertura”. Fora dele, e para métricas opcionais ausentes, não preencha com zero.
- Não subtraia o minuto de entrada do de saída para vender um tempo de jogo exato. Os minutos são marcações de eventos; quando o acréscimo não estiver registrado, preserve o campo vazio.
- Use apenas retratos CC0 ou em domínio público sem atribuição obrigatória, após conferir permissões por arquivo e direitos de imagem. Não inclua CC BY ou CC BY-SA. Na falta de retrato elegível, mostre as iniciais.

## Conferência entre fontes

Leia [as conferências documentadas](docs/cross-checks.md). Para comparar duas exportações autorizadas no esquema descrito em `scripts/compare_observations.py`, use:

```sh
python3 scripts/compare_observations.py fonte-a.csv fonte-b.csv --output comparacao.jsonl
```

Exija a mesma partida, atleta (ou equipe), escopo, métrica, unidade e definição. Preserve origem e data de cada observação. Não confunda ausência com zero, passes tentados com passes certos nem versões de uma fonte com medições independentes.

## Consultas úteis

- Jogadores do Flamengo no Mundial: [`examples/player_summary.sql`](examples/player_summary.sql).
- Visão por temporada: [`examples/season_summary.sql`](examples/season_summary.sql).
- Últimos cinco jogos por competição/temporada: [`examples/recent_form.sql`](examples/recent_form.sql).
- Aproveitamento como mandante ou visitante no Brasileirão: [`examples/home_away.sql`](examples/home_away.sql).
- Retrospecto por adversário: [`examples/head_to_head.sql`](examples/head_to_head.sql).

## Se for mudar a base

- Não edite CSV e JSONL à mão: atualize os arquivos de origem e metadados, gere novamente e valide.
- Preserve os IDs ao corrigir valores de um jogo existente, quando o mesmo confronto continuar identificável; se uma correção alterar a identidade usada para a geração do ID, documente o vínculo.
- Não automatize coleta em sites de referência nem importe dados sem uma licença compatível. Não comite tokens, caches de fornecedores, vídeos, dados privados ou bases de terceiros sem autorização de redistribuição.
- Se criar um novo conjunto, documente granularidade, chave, unidade, definição, cobertura, licença e tratamento de dados ausentes. Mantenha o código e a licença das fontes identificáveis em separado.
