# Auditoria manual: perfis do Flamengo em dois provedores

**Consulta: 18/12/2026.** Seis frentes dividiram os 27 nomes que coincidem entre o [elenco oficial](https://www.flamengo.com.br/futebol/elenco) e o [365Scores](https://www.365scores.com/pt-br/football/team/flamengo-1215/squad). A lista [Flamengo → Jogadores do Sofascore](https://www.sofascore.com/pt/football/team/flamengo/5981#tab:players) exibia 28 links: João Victor não constava na lista principal; Douglas Costa Telles e Daniel Carvalho Marinho apareciam a mais. Isso é diferença entre listas consultadas, não conclusão sobre inscrição na competição. A ficha pública de João foi buscada separadamente.

No Sofascore, a rota foi **Jogadores → perfil → Estatísticas → Temporada → Clube → edição**, com **Carreira** como conferência. No 365Scores, foi **Elenco → perfil → Estatísticas → Temporada/Carreira**. **Menu** significa opção visível, não números confirmados. **Aberto** significa que a tabela do recorte carregou. **Não exibido** não equivale a zero, e **erro** (incluindo 403/429 ou verificação humana) não é prova de assinatura obrigatória. Não foram usadas APIs não documentadas nem foram contornados bloqueios.

Não foi possível abrir todas as edições de todos os atletas. Isto é uma auditoria de cobertura e de casos comparáveis, **não uma extração das tabelas nem uma atualização do dataset**. O universo é o elenco dessa data, não todos os atletas inscritos ao longo de cada temporada.

## 1. Pedro, Rossi, Lino, Arrascaeta e Dyogo

O [relatório desta frente](sofascore-player-profile-audit.md) traz os cinco links, os menus com anos e competições, os painéis que carregaram e sete referências visuais. Pedro, Rossi, Lino e Arrascaeta mostraram Série A, Libertadores, Copa do Brasil e Mundial no seletor; isso não atribui por si só cada edição ao Flamengo. Dyogo mostrou Série A 2025/26 e Copa do Brasil 2026, sem Libertadores no seletor observado; no 365Scores, os zeros de participação nas duas copas são explícitos. Na Série A 2026, os totais públicos de Pedro confirmaram 38 jogos, 21 gols e seis assistências nos dois sites. O modo de combinar várias edições é anunciado como Pro; uma edição isolada carregou.

## 2. Andrew, Varela, Léo Ortiz, Léo Pereira e Ayrton Lucas

| Atleta | Sofascore | 365Scores |
| --- | --- | --- |
| Andrew | [Perfil](https://www.sofascore.com/pt/football/player/andrew/947893). Menu 2026 com Série A, Libertadores, Copa do Brasil e Carioca; tabela não confirmada. | [Perfil](https://www.365scores.com/pt-br/football/player/andrew-91933). Série A 1/38; Copa do Brasil 0/2. Defesas e gols sofridos exibiam traço; não inferir zero. |
| Guillermo Varela | [Perfil](https://www.sofascore.com/pt/football/player/guillermo-varela/311456). Perfil abriu, Temporada falhou. | [Perfil](https://www.365scores.com/pt-br/football/player/guillermo-varela-39827). Carreira Flamengo 2026: Série A com 29 entradas e 26 titularidades; Copa do Brasil com uma entrada sem titularidade. 2025 selecionado, tabela não confirmada. |
| Léo Ortiz | [Perfil](https://www.sofascore.com/pt/football/player/leo-ortiz/869643). Série A, Copa do Brasil e Recopa 2026 carregaram; Mundial 24/25 também carregou, mas sem clube no cabeçalho observado. Copa do Brasil 2025 foi selecionada, sem tabela confirmada. | [Perfil](https://www.365scores.com/pt-br/football/player/l.-ortiz-48025). Na Série A 2026, ambos mostram 33 jogos, um gol e uma assistência; notas médias diferentes: 7,24 no Sofascore e 7,0 no 365Scores. Na Copa do Brasil 2026, ambos mostram uma entrada e uma titularidade. |
| Léo Pereira | [Perfil](https://www.sofascore.com/pt/football/player/leo-pereira/358548). Perfil e atributos visíveis, Temporada falhou. | [Perfil](https://www.365scores.com/pt-br/football/player/leo-pereira-3132). Série A 2026: 30 jogos e 30 como titular; Copa do Brasil 1/2, com uma titularidade. 2025 selecionado, tabela não confirmada. |
| Ayrton Lucas | [Perfil](https://www.sofascore.com/pt/football/player/ayrton-lucas/818473). Link no elenco, abertura retornou 429. | [Perfil](https://www.365scores.com/pt-br/football/player/ayrton-lucas-39534). 2026: 23 entradas e 15 titularidades na Série A. Carreira 2025 confirmou Mundial, Copa do Brasil, Carioca e Série A. |

Ortiz teve um menu com várias competições, incluindo Série A 2026–2021, Libertadores 2026/25/24/22 e Copa do Brasil 2026/25/24/21/20–21/17, além de Carioca, Recopa, Supercopa, Intercontinental de clubes e torneios ligados a outros clubes. O menu não atribui todo esse histórico ao Flamengo.

## 3. Danilo, Emerson Royal, Alex Sandro, Vitão e João Victor

| Atleta | Sofascore | 365Scores |
| --- | --- | --- |
| Danilo | [Perfil](https://www.sofascore.com/pt/football/player/danilo/124992). Tabelas carregadas: Copa do Brasil 2025/26, Libertadores 2025, Recopa 2026 e Mundial 24/25. Também havia Série A 2025/26, Carioca, Supercopa e Intercontinental no menu. | [Perfil](https://www.365scores.com/pt-br/football/player/danilo-7705). As cinco edições coincidiram nas colunas comparadas de jogos, titularidades e gols. Carreira 2024/25 junta Juventus e Flamengo; use apenas a linha pertinente. |
| Emerson Royal | [Perfil](https://www.sofascore.com/pt/football/player/emerson-royal/856123). Copa do Brasil 2026 e Libertadores 2025 carregaram. Na Libertadores, mapa de calor, Total e Por partida foram conferidos; Por 90 estava disponível. Menu de 2025/26 inclui as três principais competições, Carioca 2026 e Intercontinental 25/26. | [Perfil](https://www.365scores.com/pt-br/football/player/emerson-royal-47612). Na Libertadores 2025, os três jogos e uma titularidade batem. O Sofascore mostrou 32 passes certos a 86%; não derivar as tentativas da porcentagem arredondada. |
| Alex Sandro | [Perfil](https://www.sofascore.com/pt/football/player/alex-sandro/84854). Copa do Brasil e Recopa 2026, além do Mundial 24/25, carregaram. O menu também mostrou Série A e Libertadores 2024–26, Copa do Brasil 2024/26, Carioca 2025/26, Supercopa 2025/26 e Intercontinental 25/26. | [Perfil](https://www.365scores.com/pt-br/football/player/alex-sandro-7704). Copa do Brasil 2026, dois jogos/uma titularidade e Recopa 2026, um/um, coincidem. A linha do Mundial 2025 foi vista, mas os números não foram cruzados. |
| Vitão | [Perfil](https://www.sofascore.com/pt/football/player/vitao/876625). Libertadores 2026, dois jogos/dois titulares, e Copa do Brasil 2026, um jogo sem titularidade, carregaram como Flamengo. Copa do Brasil 2025 abriu como Internacional. | [Perfil](https://www.365scores.com/pt-br/football/player/vitao-62108). Libertadores 2026 coincide. Carreira 2025 também é do Internacional. As opções históricas do menu não são todas do Flamengo. |
| João Victor | [Perfil encontrado fora da lista principal](https://www.sofascore.com/pt/football/player/joao-cunha/1602833), exibido como Flamengo sub-20. Altura e camisa coincidem com a [ficha oficial](https://www.flamengo.com.br/futebol/atleta/joao-victor); as datas de nascimento exibidas nos dois provedores diferem. Copa do Brasil e Libertadores 2025 e Série A 2026 foram selecionadas, mas a tabela não carregou. | [Perfil](https://www.365scores.com/pt-br/football/player/joao-victor-217964). No Flamengo, Carreira 2025 mostrou dois jogos/dois titulares na Copa do Brasil, um/zero na Libertadores e quatro/três na Série A. Torneios sub-20 são outro escopo. |

Esta frente viu mapas nas temporadas selecionadas de Danilo, Alex Sandro, Emerson e Vitão. Havia modos Total, Por partida e Por 90, e em Vitão a plataforma mostrava bolas longas como ponto forte. O modelo e a nota do provedor não são métricas independentes. A data de nascimento exibida para Danilo também diferiu entre as fontes; não usar isoladamente como chave.

## 4. Pulgar, Saúl, Paquetá e Carrascal

| Atleta | Sofascore | 365Scores |
| --- | --- | --- |
| Erick Pulgar | [Perfil](https://www.sofascore.com/pt/football/player/erick-pulgar/590262). Visão de atributos e pontos fortes/fracos abriu; Temporada falhou e Carreira não preencheu. | [Perfil](https://www.365scores.com/pt-br/football/player/erick-pulgar-13353). Série A, Libertadores e Copa do Brasil alternadas; 2025 e 2026 abertos, Recopa 2026 e Intercontinental 2025 confirmadas em Carreira. |
| Saúl Ñíguez | [Perfil](https://www.sofascore.com/pt/football/player/saul-niguez/116955). Radar visível, menu Série A 2026 em TOT abriu, tabela falhou. | [Perfil](https://www.365scores.com/pt-br/football/player/saul-niguez-5747). Série A, Libertadores e Copa do Brasil abertas; Carreira 2026 confirmada, sem opção isolada de 2025. |
| Lucas Paquetá | [Perfil](https://www.sofascore.com/pt/football/player/lucas-paqueta/839981). Seção de atributos visível, abas de estatísticas não carregaram. | [Perfil](https://www.365scores.com/pt-br/football/player/lucas-paqueta-41768). As três competições alternaram, Copa do Brasil 0/2. Carreira 2025/26 agrupa West Ham e Flamengo; não usar o total do agrupamento como Flamengo. |
| Jorge Carrascal | [Perfil](https://www.sofascore.com/pt/football/player/jorge-carrascal/590392). Seção de atributos visível, abas de estatísticas não carregaram. | [Perfil](https://www.365scores.com/pt-br/football/player/jorge-carrascal-41604). As três competições alternaram; Carreira 2025/26 agrupa Flamengo e Dynamo Moscow. |

O grupo viu finalizações, ações com a bola e minutos além dos totais básicos do 365Scores. Ações com a bola não são passes. Não confirmou os mesmos totais no Sofascore.

## 5. De La Cruz, Jorginho, Evertton e Luiz Araújo

| Atleta | Sofascore | 365Scores |
| --- | --- | --- |
| Nicolás de la Cruz | [Perfil](https://www.sofascore.com/pt/football/player/nicolas-de-la-cruz/877513) no elenco e no índice. Abertura retornou 404 com requisições 429; menu não confirmado. | [Perfil](https://www.365scores.com/pt-br/football/player/nicolas-de-la-cruz-47168). Série A, Libertadores e Copa do Brasil 2026 abertas. Carreira 2025 mostrou Série A, Libertadores, Mundial, Intercontinental, Carioca e Supercopa. |
| Jorginho | [Perfil](https://www.sofascore.com/pt/football/player/jorginho/132874) identificado; abertura falhou. | [Perfil](https://www.365scores.com/pt-br/football/player/jorginho-6118). Série A 2026 e histórico de copas; 2024/2025 agrega Arsenal e Flamengo, não usar o total agregado como Flamengo. |
| Evertton Araújo | [Perfil](https://www.sofascore.com/pt/football/player/evertton/1145106) no elenco e no índice; edições não confirmadas ao vivo. | [Perfil](https://www.365scores.com/pt-br/football/player/evertton-araujo-123219). Série A 2026 e Carreira 2026; em 2025, Série A, Libertadores, Copa do Brasil, Mundial, Carioca e Supercopa. |
| Luiz Araújo | [Perfil](https://www.sofascore.com/pt/football/player/luiz-araujo/840451) no elenco e no índice; edições não confirmadas ao vivo. | [Perfil](https://www.365scores.com/pt-br/football/player/luiz-araujo-42367). Série A 2026 e Carreira com Libertadores, Recopa, Copa do Brasil e Carioca; o seletor 2025 não preencheu a tabela. |

Os dois sites coincidem no evento do pênalti de Jorginho aos 55′ contra o Bayern no Mundial de 2025. Isso não valida os totais de temporada. As descrições públicas dos atributos permitem identificar a existência da seção, não seus valores.

## 6. Valencia, Freitas, Plata e Bruno Henrique

| Atleta | Sofascore | 365Scores |
| --- | --- | --- |
| Anthony Valencia | [Perfil](https://www.sofascore.com/pt/football/player/anthony-valencia/1020197). Temporada sem dados nessa visita; filtro Flamengo disponível em Carreira, sem linha confirmada. | [Perfil](https://www.365scores.com/pt-br/football/player/anthony-valencia-110017). Série A 2/14, Libertadores 0/4, sem cartão de Copa do Brasil na vista. |
| Joaquín Freitas | [Perfil](https://www.sofascore.com/pt/football/player/joaquin-freitas/2173803). Carreira Flamengo 2026 confirmou 11 na Série A e duas entradas na Libertadores. Libertadores abriu em Total e Por partida. | [Perfil](https://www.365scores.com/pt-br/football/player/joaquin-freitas-185384). Série A 11/14 e Libertadores 2/4. Na Libertadores, **8 minutos** aqui e **12** no Sofascore, sem causa verificada. |
| Gonzalo Plata | [Perfil](https://www.sofascore.com/pt/football/player/gonzalo-plata/937937) identificado; verificação humana impediu leitura manual. | [Perfil](https://www.365scores.com/pt-br/football/player/gonzalo-plata-61732). Série A, Libertadores e Copa do Brasil disponíveis; abrir Ver tudo da Copa retornou erro. |
| Bruno Henrique | [Perfil](https://www.sofascore.com/pt/football/player/bruno-henrique-pinto/795291). Menu Série A/Libertadores/Copa do Brasil 2024–26, Mundial 24/25 e Recopa 2026; total Série A 2026 abriu. | [Perfil](https://www.365scores.com/pt-br/football/player/bruno-henrique-14571). Série A 30/38 e Copa do Brasil 2/2; Carreira 2026 abriu as seis competições. Em 2025, a tabela não carregou. |

**Denominador:** preserve 11/14 de Freitas e 2/14 de Valencia como exibidos. Para Freitas, a chegada durante a campanha explica por que jogos anteriores não devem contar como oportunidades para ele. O início exato da janela do provedor não foi calculado nesta auditoria. Mantenha separados **total de jogos do Flamengo**, **jogos com escalação coberta** e **jogos em que o atleta estava disponível**, e só calcule este último quando tiver registro verificável do vínculo e da disponibilidade. Para gols, assistências e cartões, preserve as contagens separadas, sem converter traço em zero.

## O que vale avaliar no desenho do Fla Labs

| Referência observada | Pergunta | Dado necessário | Adaptação própria |
| --- | --- | --- | --- |
| 365Scores, indicadores de participações, titularidades, notas e cartões | Quanto ele jogou e o que ocorreu? | Clube, edição, cobertura, minutos e eventos; notas exigem metodologia e fonte. | Faixa com ícones próprios, números em texto e rótulo do denominador; só incluir nota se documentada. |
| Sofascore, Total / Por partida / Por 90 | Qual o volume ou a frequência da ação? | Contagem, aparições, minutos e unidade, sempre na mesma fonte. | Alternância com a fórmula e o denominador visíveis, sem misturar um total com uma média. |
| Sofascore, pentágono e pontos fortes/fracos | Em quais dimensões o atleta difere de pares? | Cinco medidas mensuráveis, referência por posição, liga, escala, amostra e pesos publicados. | Começar com barras em unidades reais; pentágono próprio só com comparação reproduzível. |
| Sofascore, campo e calor por temporada | Onde ocorreram ações ou deslocamentos? | Coordenadas licenciadas e tipo de evento ou tracking, orientação e cobertura. | Campo vetorial próprio com legenda: concentração de ações não mede movimentação ou tempo em cada zona. |
| 365Scores, escalações/banco/substituições e carreira; cronologias dos dois | Ele entrou naquele jogo? O agregado inclui outro clube? | Súmulas, substituições, chave jogador–partida, vínculo temporal e completos/observados. | Linha do tempo e tabela auditável por jogo, mantendo clube, competição e edição perto de cada visualização. |

A prioridade imediata é dados com cobertura e permissões identificadas. Nenhum desses gráficos, notas ou totais proprietários foi importado para a base pública.