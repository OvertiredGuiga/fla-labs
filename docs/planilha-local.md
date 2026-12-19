# Cópia privada com a planilha já carregada

O código do Fla Labs pode gerar uma cópia offline separada com todas as abas da sua planilha de trabalho. A consulta abre em **Lançamentos**, com filtros de atleta, métrica, partida e status quando esses campos existem. Use o seletor de abas para os demais dados e **Painel da base aberta** para os gráficos públicos. O programa usa exclusivamente o XLSX que você indicar; não procura arquivos no computador, não cruza números com outra base e não faz upload. Os dados carregados ficam dentro da própria pasta privada, não no Git.

Em uma cópia do projeto com Python 3 e `openpyxl` instalados:

```sh
python3 scripts/build_workbook_local.py /caminho/para/planilha.xlsx /pasta-privada/nova-pasta-flalabs
```

Abra `index.html` na pasta gerada, mantendo os arquivos juntos. A pasta de saída não pode estar num checkout Git; não copie a saída para o GitHub ou para um servidor público. A exportação conserva o número da linha e os valores de todas as células das linhas com dados. Células vazias continuam vazias e zeros continuam zero. Formatos visuais do Excel não são reproduzidos; fórmulas são exibidas como texto, sem execução. A visualização não implica autorização para redistribuir nenhum conteúdo da planilha.
