# Copa do Brasil: cobertura do Flamengo

[`data/copa_do_brasil_matches.csv`](../data/copa_do_brasil_matches.csv) contém **26 partidas** da equipe masculina profissional: 10 em 2023, 10 em 2024, 4 em 2025 e 2 em 2026. O CSV usa as mesmas colunas de `data/matches.csv`, mas é distribuído separadamente porque tem outra fonte e licença.

## Origem e licença

**Brazilian Soccer Data**, Igor Patrício Michels e Luiz Max Carvalho, [DOI 10.5281/zenodo.15207727](https://doi.org/10.5281/zenodo.15207727). Os autores declaram a compilação processada da pasta `results/` sob [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), conforme a [licença dos dados](https://github.com/BrazilianFootball/Data/blob/f843c814c550808ae50cdb01c39680f90a01513a/LICENSE-DATA). Essa não é a licença CC0 da base principal nem a licença MIT do código.

Os placares foram extraídos dos arquivos processados no commit `f843c814c550808ae50cdb01c39680f90a01513a`, sem baixar ou redistribuir súmulas, PDFs, texto da CBF ou conteúdo do 365Scores e Sofascore:

| Temporada | Jogos | Arquivo processado | Git blob |
|---|---:|---|---|
| 2023 | 10 | [`CdB_2023_games.json`](https://github.com/BrazilianFootball/Data/blob/f843c814c550808ae50cdb01c39680f90a01513a/results/processed/CdB_2023_games.json) | `ee4eac1eaf1ab62312d59121c436363f2973cd52` |
| 2024 | 10 | [`CdB_2024_games.json`](https://github.com/BrazilianFootball/Data/blob/f843c814c550808ae50cdb01c39680f90a01513a/results/processed/CdB_2024_games.json) | `9a3ba4f99ad40f5a11ef010ae4b34e2ee020364d` |
| 2025 | 4 | [`CdB_2025_games.json`](https://github.com/BrazilianFootball/Data/blob/f843c814c550808ae50cdb01c39680f90a01513a/results/processed/CdB_2025_games.json) | `79ce0e6a9343f367e4ca4e9355af81e03178ea98` |
| 2026 | 2 | [`CdB_2026_games.json`](https://github.com/BrazilianFootball/Data/blob/f843c814c550808ae50cdb01c39680f90a01513a/results/processed/CdB_2026_games.json) | `50c6831d635e7d92beebf0f969713310a45f5788` |

Mudanças na compilação: filtro pelo Flamengo, normalização de nomes dos clubes, data ISO, conversão do placar em duas colunas, identificação de mando nominal e resultado do Flamengo por jogo. `W/D/L` não significa classificação ou eliminação; a disputa de pênaltis não integra o placar exibido. Por exemplo, o Flamengo venceu o jogo de volta contra o Atlético-MG de 2025 por 1 a 0, mas foi eliminado na disputa de pênaltis.

Verificações de referência: [título de 2024, CBF](https://www.cbf.com.br/futebol-brasileiro/noticias/detalhes/competicoes-copa-brasil-masculino/flamengo-e-campeao-da-copa-betano-do-brasil), [volta das oitavas de 2025, CBF](https://www.cbf.com.br/futebol-brasileiro/jogos/copa-do-brasil/profissional/2025/atletico-mineiro-x-flamengo/831547) e [fim da participação em 2026, Flamengo](https://www.flamengo.com.br/noticias/futebol/flamengo-e-derrotado-pelo-vitoria-no-barradao-e-encerra-a-participacao-na-copa-do-brasil). A licença do CSV é a licença declarada pelos compiladores da fonte processada, não uma autorização para extrair ou copiar materiais do site da CBF.
