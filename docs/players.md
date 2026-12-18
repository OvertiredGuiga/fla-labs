# Jogadores do Flamengo

Para o Brasileirão Série A 2025, consulte os [38 jogos com dados individuais](brazil-player-coverage.md). Para a Libertadores 2025, consulte a [amostra da final](libertadores-sample.md). As notas abaixo descrevem a fonte do Mundial.

A camada do Mundial cobre **os quatro jogos do Flamengo no Mundial de Clubes de 2025**, de 16 a 29 de junho. São 24 atletas com 65 aparições (44 como titulares). Ela não representa o elenco atual, todo o campeonato, outras competições ou dados ao vivo.

| Arquivo | Granularidade |
| --- | --- |
| [`players.csv`](../data/players.csv) | Um jogador do Flamengo observado no recorte. |
| [`player_appearances.csv`](../data/player_appearances.csv) | Um atleta do Flamengo que entrou em campo por partida, com indicação de titular e, quando disponível, capitão e entrada/saída. |
| [`player_events.csv`](../data/player_events.csv) | Um evento atribuído a um jogador do Flamengo: gol, gol de pênalti, gol contra, cartão registrado ou substituição. |
| [`world_cup_goals.csv`](../data/world_cup_goals.csv) | Gols do Flamengo e dos adversários nos mesmos quatro jogos. Não some esse arquivo com `player_events` para contar gols do Flamengo. |

Os três primeiros arquivos também estão no SQLite. [`player_coverage.json`](../data/player_coverage.json) informa a cobertura por partida: `complete` para as presenças e os gols do recorte, `observed` para cartões encontrados sem confirmação de cobertura completa. Para unir a `matches`, use `match_id`; para unir jogadores, use `player_id`. Veja [o dicionário](data-dictionary.md) e [a consulta de titulares, gols e cartões](../examples/player_summary.sql).

## Como interpretar

- **Presença** significa ter entrado em campo, como titular ou reserva utilizado. Não é uma lista de todas as inscrições no torneio.
- **Gol a favor do jogador** é um `goal` ou `penalty_goal` creditado ao Flamengo. Gol contra fica separado. Gols do adversário estão no arquivo auxiliar, não em uma camada de atletas adversários.
- **Cartões** são os eventos escritos na fonte. Não transforme a falta de um registro em “zero cartões” fora dos quatro jogos; dentro do recorte, diga “nenhum cartão registrado na fonte”.
- **Minutagem** é o que aparece na ficha. Não trate como tempo total de jogo. Sem dados de um evento, não complete valores automaticamente.
- Não há **passes, assistências, chutes, xG, dribles, ações por minuto, tracking** ou outras estatísticas individuais distribuídas por padrão. Não deduza uma assistência pelo nome que aparece perto do gol.

A origem é o [arquivo detalhado do OpenFootball](https://github.com/openfootball/club-worldcup/blob/673cb88e24e687f57a2e658b64cc4c1a222ad9fc/more/2025_clubworldcup-full.txt), fixado em commit e sob [CC0 1.0](https://github.com/openfootball/club-worldcup/blob/673cb88e24e687f57a2e658b64cc4c1a222ad9fc/LICENSE.md). Os relatórios públicos da FIFA em [Fontes](SOURCES.md) são referências de conferência; seus arquivos e suas estatísticas não fazem parte do conjunto distribuído.

## Regenerar os CSVs de jogadores

Com `data/matches.csv` gerado, rode `python3 scripts/build_players.py` para baixar o arquivo aberto da revisão fixa e gerar as tabelas. Para não usar a internet, passe `--source /caminho/para/2025_clubworldcup-full.txt` com a cópia exata do arquivo. Depois gere o SQLite novamente. O uso cotidiano dos CSVs e do painel não precisa dessa etapa.

## Adicionar métricas licenciadas

O SQLite aceita opcionalmente um `data/player_metrics.csv` com este cabeçalho:

```csv
match_id,player_id,metric,value,unit,source_id,source_url,scope
```

1. Confirme que a fonte permite armazenar os dados no seu caso. Para incluir por este caminho e redistribuir em um repositório, confirme também permissão explícita de redistribuição; dados de uma assinatura ou de um site público não são automaticamente redistribuíveis.
2. Adicione a chave de topo `metric_sources` em `data/sources.json`. Nessa lista, cada fonte deve ter `source_id`, `source_url`, `competition`, `season`, `license`, `license_url` e `redistribution_allowed: true`. Só marque `true` quando a permissão existir. Não misture essas fontes com os snapshots de calendário.
3. Use `match_id` e `player_id` existentes, para uma competição e ano compatíveis com a declaração de licença. Use no CSV a URL verificável do registro da métrica. Se for a mesma para todos os jogos, repita a cadastrada. Documente a unidade, a versão da definição e o escopo. Exemplo: uma contagem de conclusões em um jogo não é uma taxa de conclusão; xG de fornecedores diferentes não precisa ser comparável.
4. Rode `python3 scripts/build_sqlite.py`. O arquivo de métricas é opcional; sem ele, a tabela fica vazia. Não há coleta automática de 365Scores ou Sofascore.

## Imagens e créditos

O painel usa os [retratos verificados](player-media.md) quando disponíveis, e iniciais nos demais casos. Só use retratos quando for possível verificar, **por arquivo**, que a imagem está sob CC0 ou em domínio público, sem obrigação de atribuição, e que a exibição e a redistribuição são permitidas para o uso pretendido. Não incorpore fotos CC BY, CC BY-SA ou qualquer imagem que exija crédito. Confira também direitos de imagem e outras restrições. O [guia do Wikimedia Commons](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia) explica como verificar os termos de cada arquivo. Sem comprovação, mantenha as iniciais. Essa regra é para retratos; os links de fonte dos dados continuam no projeto para auditoria.
