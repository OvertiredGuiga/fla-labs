# fladata.txt explorer

**English** · [Português (Brasil)](#português-brasil)

This explorer loads **64,782 records** from the [public `data/fladata.txt` snapshot](https://github.com/OvertiredGuiga/fla-labs/blob/12872da04825415a7e462dd42cf2a2fa896cd32f/data/fladata.txt) as a dataset separate from the [core FlaLabs dashboard](../index.html). It preserves the original JSONL fields, values, record groups and line numbers. Filters can display related club, player or match information using exact IDs; they do not change the underlying records. No other dataset is used by this explorer.

The published source snapshot was added in commit `12872da04825415a7e462dd42cf2a2fa896cd32f`, Git blob `6513be753dc805d8d8ec1b6af665cb7ede79af00` (22,693,045 bytes). The manifest records the input, counts and format. This viewer is a format conversion. It does not independently verify statistics or establish who recorded them, ownership, or a data license. The repository's software license is not a license grant for these data.

Open [the viewer](index.html) in a browser with native gzip stream decoding, or open `index.html` locally with the whole `docs/fladata/` folder intact. No upload, third-party library, CDN, or network fetch is used for decoding: the snapshot ships in the relative JavaScript files. The link to the original TXT opens GitHub if clicked. The separate core dashboard needs its own files.

From the repository root, run `python3 scripts/build_fladata_explorer.py` to rebuild the JavaScript chunks and snapshot manifest. The builder rejects a TXT that does not byte-match the pinned public snapshot. Do not replace the input with a separate workbook or private export.

## Português (Brasil)

A consulta carrega **64.782 registros** do [snapshot público de `data/fladata.txt`](https://github.com/OvertiredGuiga/fla-labs/blob/12872da04825415a7e462dd42cf2a2fa896cd32f/data/fladata.txt), separado do [painel principal do FlaLabs](../index.html). Os campos, valores, tipos de registro e números de linha do JSONL foram mantidos. Os filtros podem exibir informações relacionadas de clube, atleta ou partida com base em IDs iguais, sem alterar os registros. A consulta não usa outra base.

O arquivo publicado foi adicionado no commit `12872da04825415a7e462dd42cf2a2fa896cd32f`, blob Git `6513be753dc805d8d8ec1b6af665cb7ede79af00` (22.693.045 bytes). O manifesto registra o arquivo de entrada, as contagens e o formato. A consulta converte o formato. Ela não revalida as estatísticas nem estabelece autoria, titularidade ou licença dos dados. A licença do software do repositório não concede licença para esses dados.

Abra [a consulta](index.html) em um navegador com descompactação nativa de gzip ou abra `index.html` localmente mantendo todos os arquivos de `docs/fladata/` juntos. A descompactação usa os arquivos JavaScript da própria pasta, sem upload, bibliotecas de terceiros, CDN ou chamada de rede. O link para o TXT original abre o GitHub se você clicar. O painel principal precisa dos seus próprios arquivos.

Para regerar, rode `python3 scripts/build_fladata_explorer.py` na raiz. O gerador recusa um TXT que não seja byte a byte igual ao snapshot público indicado. Não substitua a entrada por outra planilha ou exportação privada.
