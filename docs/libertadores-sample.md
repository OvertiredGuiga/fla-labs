# Amostra de eventos por jogador: Copa Libertadores 2025

`data/libertadores_player_events_sample.csv` é uma **amostra de uma partida**, a final de 29 de novembro: Palmeiras 0–1 Flamengo, em Lima. O `match_id` é `8f988b9eda2f30b01668` e já existe em `data/matches.csv`. Não representa o torneio inteiro.

| Eventos | Linhas |
| --- | ---: |
| Titulares do Flamengo | 11 |
| Entradas e saídas | 6 (3 trocas) |
| Gols do Flamengo | 1 |
| Amarelos do Flamengo | 3 |

São **14 jogadores distintos em 21 linhas**. Não foram incluídos reservas sem entrada registrada, lances dos adversários, passes, chutes, xG ou minutos totais jogados. Ausência de evento em outro jogo não significa zero.

## Como usar

- Uma linha é um evento de um jogador. `starter` indica presença no onze inicial, com `minute=0` por convenção. O restante segue os minutos inteiros exibidos pelas fontes.
- Cada troca aparece como `substitution_out` e `substitution_in`, com vínculo recíproco em `related_player_id`. Não conte as duas linhas como duas trocas.
- `credited_team` só é preenchido para gols. Campos vazios são ausentes ou não aplicáveis.
- Use `match_id` para junções com partidas. O `player_id` segue o padrão dos jogadores do Mundial. Jorge Carrascal e Samuel Lino são novos neste recorte; não devem ser descartados em uma junção com a tabela de jogadores do Mundial.
- `source_url` identifica a fonte licenciada; `verification_url` identifica o placar/escalação ou relato oficial de conferência. A CONMEBOL confirma os 11 titulares, as três trocas por jogador, os três amarelos e o gol de Danilo aos 67'. Algumas fontes arredondam o minuto de forma diferente; o CSV segue a revisão indicada e a conferência da CONMEBOL.

## Atribuição e licença

Adaptado do artigo [2025 Copa Libertadores final, revisão 1385594323](https://en.wikipedia.org/w/index.php?title=2025_Copa_Libertadores_final&oldid=1385594323), dos [contribuidores da Wikipédia](https://en.wikipedia.org/w/index.php?title=2025_Copa_Libertadores_final&action=history), disponível sob [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). A adaptação seleciona apenas os jogadores do Flamengo, acrescenta identificadores do projeto e normaliza os fatos em colunas CSV. **Este arquivo CSV e sua adaptação de conteúdo são CC BY-SA 4.0**, separados do calendário CC0 e da licença do código. A CONMEBOL foi usada apenas para conferência; não há republicação de sua página, imagens ou base.
