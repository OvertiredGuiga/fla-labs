# Consulta de fontes

A [consulta de fontes](fontes.html) separa três conjuntos. Escolher um não acrescenta suas observações aos outros:

| Modo | O que você vê |
| --- | --- |
| **Base aberta** (ao abrir) | Números reais dos jogadores nas competições e recortes que a base licenciada do Fla Labs cobre, com fonte e limites explícitos. |
| **Ver exemplo público** | Poucos fatos de conferência com links de origem. As contagens de passes de Agustín Rossi contra o Chelsea ficam separadas entre FIFA e Sofascore. Percentuais arredondados iguais não comprovam critérios de contagem iguais. |
| **Abrir JSONL local** | Só o arquivo que você selecionar. Nenhuma observação privada vem no repositório ou é enviada ao site. |

Na Base aberta, o recorte de 2025 reúne 38 jogos do Brasileirão, quatro do Mundial e só a final da Libertadores. Você encontra participações, titularidades, gols e cartões quando a fonte cobre a métrica. Nas amostras com cobertura disciplinar parcial, “cartões registrados” não é sinônimo de total. Passes, assistências, chutes e xG não fazem parte da base aberta; as duas observações de passes no exemplo são conferências isoladas.

Os mesmos 338 números da Base aberta estão no [JSONL público](../data/source-open-observations.jsonl) para consulta por agentes e scripts. Cada linha mantém fonte, licença e recorte. Esse arquivo não contém o exemplo de passes nem as observações privadas.

A página não oferece um histórico completo das temporadas nem acompanhamento ao vivo.

## Abrir pela primeira vez

1. No GitHub, use **Code → Download ZIP** ou baixe a versão publicada. Extraia o ZIP mantendo a pasta `docs/` inteira, pois o HTML usa arquivos auxiliares locais.
2. Na pasta extraída, abra `docs/fontes.html` no navegador. A consulta funciona offline; abrir uma página original de um fornecedor exige internet.
3. Use o seletor de **Fonte** para recortar uma fonte sem juntar os números de provedores diferentes. Se quiser os gráficos construídos com a base aberta, abra o [painel principal](index.html).

## Consultar meu arquivo privado

1. Extraia do seu pacote privado o arquivo `observacoes.jsonl`. Não coloque esse arquivo na pasta pública do projeto e não o inclua em um commit.
2. Em `docs/fontes.html`, clique em **Abrir JSONL local** e escolha `observacoes.jsonl`. Selecione a fonte e o recorte desejados. Use **Limpar filtros** para voltar a ver o conjunto carregado.
3. O navegador lê o arquivo só na sessão local. A consulta não faz upload, não grava automaticamente o conteúdo e não incorpora as observações ao painel principal, à base aberta, ao SQLite ou ao repositório.

## Interpretar os números

- Confira fonte, atleta, clube, competição, edição e recorte antes de comparar. Um total de temporada, um total de carreira e uma observação de jogo não são intercambiáveis. Uma edição de carreira pode agrupar clubes.
- Leia `X/Y` como foi mostrado na fonte. O denominador pode até variar entre atletas na mesma competição; essa fração não equivale automaticamente aos [jogos com participações verificadas no Fla Labs](participacoes.md).
- Distinga **zero observado** de campo não exibido, não verificado ou com acesso restrito. Não complete lacunas e não tire média entre números divergentes. Veja [exemplos de conferência](cross-checks.md).
- Só desenhe mapas de calor e perfis de desempenho quando houver dados autorizados que sustentem essas visualizações. A consulta não simula coordenadas, radares de atributos ou notas.

O código do projeto é [MIT](../LICENSE). A base aberta tem [licenças próprias por fonte e recorte](SOURCES.md). Os números usados na amostra são exemplos pontuais para auditoria; nem eles nem a ferramenta concedem direito de copiar ou redistribuir outras estatísticas de terceiros. Importe apenas arquivos que você pode usar e mantenha o conteúdo privado fora do repositório público.
