# Fontes e cobertura

A cobertura individual adicional está em [Brasileirão 2025](brazil-player-coverage.md) e [final da Libertadores 2025](libertadores-sample.md). Essas camadas têm licenças próprias, separadas dos dados CC0. Veja também as [conferências entre fontes](cross-checks.md).

## Dados que entram no projeto

Os dados vêm de três repositórios do **OpenFootball**, em arquivos de versão fixa. Nenhum é um feed ao vivo:

| Dataset | Uso neste projeto | Direitos dos dados |
| --- | --- | --- |
| [south-america](https://github.com/openfootball/south-america/tree/f51b2dcf5e0fab9f0abd5206ab8c24a413e67277) | Calendário e placares do Brasileirão Série A e da Copa Libertadores | [CC0 1.0](https://github.com/openfootball/south-america/blob/f51b2dcf5e0fab9f0abd5206ab8c24a413e67277/LICENSE.md) |
| [worldcup.json](https://github.com/openfootball/worldcup.json/tree/80111f3af1dc58cadda66ac90f139cd440ad1dd4) | Jogos e placares do Mundial de Clubes 2025 | [CC0 1.0](https://github.com/openfootball/worldcup.json/blob/80111f3af1dc58cadda66ac90f139cd440ad1dd4/LICENSE.md) |
| [club-worldcup](https://github.com/openfootball/club-worldcup/tree/673cb88e24e687f57a2e658b64cc4c1a222ad9fc) | [Autores e minutos dos gols](world-cup-events.md), mais [titulares, participantes, substituições e cartões registrados](players.md) do Flamengo no Mundial 2025 | [CC0 1.0](https://github.com/openfootball/club-worldcup/blob/673cb88e24e687f57a2e658b64cc4c1a222ad9fc/LICENSE.md) |

Os snapshots dos placares estão em [`data/raw/`](../data/raw/). O código e a documentação originais são [MIT](../LICENSE); essa licença não se aplica às fontes externas, e o CC0 do OpenFootball não se estende a outros fornecedores ligados aqui.

O [manifesto `data/sources.json`](../data/sources.json) registra competições, temporadas, contagens, versão da fonte e checksums. `source_id` liga cada linha da base ao snapshot correspondente. Somente partidas do Flamengo com placar final entram no CSV, JSONL e SQLite. “Cobertura completa” é relativa à competição e temporada identificadas, nunca a todos os jogos do clube. “Parcial” exige relatar a lacuna e não implica que os jogos faltantes foram adiados ou não ocorreram. A cobertura é checada por contagem de jogos; uma contagem que bate não comprova que todas as datas, equipes e placares foram conferidos individualmente. Para 2026, o snapshot do Brasileirão tem placar para 28 de 38 jogos do Flamengo (até 20/09); o da Libertadores tem cinco resultados de campo, dois confrontos sem placar e um resultado administrativo excluído, entre oito registros listados.

## Consulta separada de fladata.txt

O [visualizador de fladata.txt](fladata/index.html) usa exclusivamente o [TXT já versionado no projeto](https://github.com/OvertiredGuiga/fla-labs/blob/12872da04825415a7e462dd42cf2a2fa896cd32f/data/fladata.txt). O arquivo identifica a entrada do visualizador, mas não comprova origem anterior ou licença aberta. As licenças da base aberta e a licença MIT do código não são atribuídas a esse conjunto. O conteúdo não é incorporado ao manifesto, ao banco SQLite da base aberta nem ao visualizador de planilhas privadas.

## Referências visuais não importadas

| Fonte | Exemplo público | Papel aqui |
| --- | --- | --- |
| [365Scores](https://www.365scores.com/pt-br/pages/about) | [Flamengo x Chapecoense](https://www.365scores.com/pt-br/football/match/brasileirao-serie-a-113/chapecoense-flamengo-1215-7387-113) | Referência de apresentação de placar, resumo e navegação por competição; nenhum dado ou material visual foi importado. [Termos](https://www.365scores.com/pt/pages/terms). |
| [Sofascore](https://www.sofascore.com/pt/) | [Flamengo x Chapecoense](https://www.sofascore.com/pt/football/match/chapecoense-flamengo/GucsVLi) | Referência de apresentação de escalação, estatísticas e sequência de eventos; nenhum dado ou material visual foi importado. [Termos](https://www.sofascore.com/terms-and-conditions). |
| [CBF](https://www.cbf.com.br) | [Flamengo x Chapecoense](https://www.cbf.com.br/futebol-brasileiro/jogos/campeonato-brasileiro/serie-a/2026/flamengo-x-chapecoense/832261) | Conferência pontual com a ficha oficial; não é a origem do dataset. |

As três páginas são do mesmo confronto e mostram o mesmo placar. A ficha da CBF exibe 2 de dezembro de 2026 às 21h30; a página do Sofascore acessada exibe 3 de dezembro de 2026 às 00h30. Isso não prova conflito no calendário: a diferença é compatível com fusos. Antes de cruzar fontes, confirme a hora e o fuso; não junte partidas apenas pelo texto da data.

Poder consultar uma interface pública não comprova permissão para replicar o banco, automatizar a coleta ou republicar dados. O projeto não inclui endpoints não documentados, respostas de requisição, ou dados espelhados de 365Scores e Sofascore. Para uma integração futura, use um meio oficial e confirme os direitos de coleta, armazenamento, análise e publicação para o seu uso.

## Conferências com fontes oficiais

- [Classificação da CBF, Brasileirão Série A 2025](https://www.cbf.com.br/futebol-brasileiro/tabelas/campeonato-brasileiro/serie-a/2025): 38 jogos, 23 vitórias, 10 empates, 5 derrotas, 78 gols marcados, 27 sofridos e 79 pontos. Serve para checar o agregado calculado, não como origem das linhas.
- [Hub da FIFA, Mundial de Clubes de 2025](https://www.fifatrainingcentre.com/en/game/tournaments/fcwc/2025/post-match-summary-reports.php): relatórios públicos de [Flamengo x Espérance de Tunis](https://www.fifatrainingcentre.com/media/native/tournaments/fcwc/2025/M08%20FLA%20V%20EST%20POST%20MATCH%20REPORT.pdf), [Flamengo x Chelsea](https://www.fifatrainingcentre.com/media/native/tournaments/fcwc/2025/M22%20FLA%20V%20CHE%20PSOT%20MATCH%20REPORT.pdf), [Los Angeles FC x Flamengo](https://www.fifatrainingcentre.com/media/native/tournaments/fcwc/2025/M39%20LAF%20V%20FLA%20POST%20MATCH%20REPORT.pdf) e [Flamengo x Bayern München](https://www.fifatrainingcentre.com/media/native/tournaments/fcwc/2025/M52%20FLA%20V%20BAY%20POST%20MATCH%20REPORT.pdf). Os PDFs não foram importados nem redistribuídos.

## Como registrar uma fonte nova

1. Documente fornecedor, URL, competição, temporada, versão imutável e licença. Inclua a permissão de redistribuição se a fonte não for aberta.
2. Preserve o arquivo original apenas se puder redistribuí-lo; registre checksum e intervalo observado. Não comite segredos, consultas pagas ou exportações privadas.
3. Defina os campos, o recorte, a unidade, o fuso (quando houver) e as regras de deduplicação. Registre o que ficou fora da importação.
4. Para métricas individuais externas use a [importação opcional](players.md#adicionar-métricas-licenciadas), após verificar direitos e escopo. Para fotos, só aceite CC0/domínio público sem obrigação de atribuição e verifique os direitos por imagem; a licença de uma base estatística não cobre retratos.
5. Mantenha divergências explícitas entre fontes: não escolha um número novo por média, nem preencha ausência com zero. Atualize os testes e o dicionário antes de disponibilizar o conjunto.
