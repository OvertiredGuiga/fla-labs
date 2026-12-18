# Gols no Mundial de Clubes 2025

`data/world_cup_goals.csv` tem uma linha por gol dos quatro jogos do Flamengo no Mundial de Clubes de 2025. São 14 gols, oito a favor do Flamengo e seis a favor dos adversários, conferidos com o placar final de cada jogo. O recorte **não** inclui chutes, passes, dribles, posição no campo ou xG.

| Data local | Partida | Placar | Linhas |
| --- | --- | --- | ---: |
| 2025-06-16 | Flamengo × Espérance de Tunis | 2–0 | 2 |
| 2025-06-20 | Flamengo × Chelsea | 3–1 | 4 |
| 2025-06-24 | Los Angeles FC × Flamengo | 1–1 | 2 |
| 2025-06-29 | Flamengo × Bayern München | 2–4 | 6 |

- **Fonte:** [OpenFootball Club World Cup, arquivo detalhado de 2025](https://github.com/openfootball/club-worldcup/blob/673cb88e24e687f57a2e658b64cc4c1a222ad9fc/more/2025_clubworldcup-full.txt), commit `673cb88e24e687f57a2e658b64cc4c1a222ad9fc`, blob Git `2ca257797117e7ff5f579fcce305023c9db5ab38`. [Licença dos dados: CC0 1.0](https://github.com/openfootball/club-worldcup/blob/673cb88e24e687f57a2e658b64cc4c1a222ad9fc/LICENSE.md).
- **Junção com o calendário:** use `date`, `competition`, `home_team` e `away_team`. A data é local da sede. A ordem mandante/visitante é a ordem oficial listada, não vantagem de mando em campo neutro.
- **Autoria e crédito:** `player` preserva a grafia da fonte; `scoring_team` é a equipe que recebeu o gol no placar. Erick PULGAR, aos 6 minutos contra o Bayern, é um gol contra creditado ao Bayern. O campo `player` não indica filiação ao `scoring_team`. O jogo contra o Bayern também tem o gol de pênalti de JORGINHO aos 54; o CSV registra autores e minutos, não o tipo de gol.
- **Minutagem:** `minute` é o minuto exibido; `stoppage_time` é o adicional em notações como 90+2 (90,2); fica vazio quando não há acréscimo registrado. Não houve gol nos acréscimos nestes quatro jogos.
- **Conferência:** leia o bloco de gols abaixo de cada partida na fonte. O ponto e vírgula separa os gols das equipes na ordem do placar; quando há dois minutos sem repetir o jogador, ambos são do mesmo autor. A contagem de linhas por equipe e partida deve reproduzir o placar integral.
- **Divergência de minuto:** o pênalti de JORGINHO contra o Bayern está aos 54 no OpenFootball e no [relato da FIFA em alemão](https://www.fifa.com/de/articles/flamengo-bayern-munchen-spielbericht), e aos 55 no [relatório técnico da FIFA, p. 2](https://www.fifatrainingcentre.com/media/native/tournaments/fcwc/2025/M52%20FLA%20V%20BAY%20POST%20MATCH%20REPORT.pdf#page=2) e no [relato do Bayern](https://fcbayern.com/en/news/matchreports/2025/06/match-report-club-world-cup-flamengo-v-fc-bayern-290625). O CSV preserva a minutagem da fonte CC0; não inferimos os segundos exatos.
