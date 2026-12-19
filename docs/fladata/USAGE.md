# FlaLabs · Fladata snapshot v1

**English** · [Português (Brasil)](#português-brasil)

## English

- **Open the panel:** [download the repository ZIP](https://github.com/OvertiredGuiga/fla-labs/archive/refs/heads/main.zip), extract it and open `docs/fladata/index.html` in a current browser. Keep the files together. The GitHub HTML preview does not run the panel; the extracted panel opens with its data already loaded and does not require an upload.
- **Integrate the data:** extract [the CSV package](../../data/fladata-snapshot-v1-csv.zip). Start with `jogos.csv`, `jogadores.csv` and `painel_individual.csv`. Join by `partida_id` and `atleta_id`. The ZIP also contains a data dictionary and a manifest with row counts, source checksum and checksums by CSV. Import as UTF-8 with comma delimiters, and treat IDs and displayed values as text. Missing or unobserved cells are not zero.
- **Scope:** same snapshot as `data/fladata.txt` in commit `12872da04825415a7e462dd42cf2a2fa896cd32f`, not a new collection or a sports-data audit. The MIT license does not cover these data. This conversion grants no redistribution license and does not establish authorship or third-party rights. The original open dataset remains separate.

## Português (Brasil)

- **Abra o painel:** [baixe o ZIP do repositório](https://github.com/OvertiredGuiga/fla-labs/archive/refs/heads/main.zip), extraia e abra `docs/fladata/index.html` em um navegador atual. Mantenha os arquivos juntos. A prévia do GitHub não executa o painel. A versão extraída já abre com os dados, sem upload.
- **Integre os dados:** extraia [o pacote de CSVs](../../data/fladata-snapshot-v1-csv.zip). Comece por `jogos.csv`, `jogadores.csv` e `painel_individual.csv`. Cruze por `partida_id` e `atleta_id`. O ZIP também traz dicionário e manifesto com contagens e hashes verificáveis do TXT e dos CSVs. Importe como UTF-8, delimitado por vírgula, e trate os IDs e valores exibidos como texto. Ausente ou não observado não é zero.
- **Escopo:** é o mesmo recorte do `data/fladata.txt` no commit `12872da04825415a7e462dd42cf2a2fa896cd32f`, não uma coleta nova nem uma revalidação esportiva. A licença MIT não cobre esses dados. A conversão não concede licença de redistribuição nem verifica autoria ou direitos de terceiros. A base aberta original continua separada.
