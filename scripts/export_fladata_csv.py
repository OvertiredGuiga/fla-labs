"""Export the FlaLabs fladata JSONL snapshot to CSV by record type."""
from collections import defaultdict
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

NAMES = {
    "jogo":"jogos.csv", "jogador":"jogadores.csv", "painel_individual":"painel_individual.csv",
    "contexto_escalacao":"contexto_escalacao.csv", "observacao_estreita_nao_painel":"observacao_estreita_nao_painel.csv",
    "amostra_partida":"amostras_partida.csv", "catalogo":"catalogo.csv", "trecho_parcial":"trechos_parciais.csv",
}
SOURCE_SHA256="2f5510a695d912988e94e63476aa6785dd5d9b2971a3cb1b840a1f655e877574"
SOURCE_COMMIT="12872da04825415a7e462dd42cf2a2fa896cd32f"
EXPECTED=dict(zip(NAMES,(221,27,54256,5463,3,84,4727,1)))
DICTIONARY = """# FlaLabs · fladata snapshot v1

## English

Source: data/fladata.txt at FlaLabs commit 12872da04825415a7e462dd42cf2a2fa896cd32f.
This is a conversion of that exact snapshot, not a new collection or sports validation.
It is separate from the licensed open dataset. The project MIT license does not cover
these data; this export does not grant redistribution rights or verify source authorship.

Import CSV with the comma delimiter and UTF-8 encoding. Configure IDs, dates, displayed
values and statuses as text in spreadsheet import. Empty cells do not mean zero.
The source-line number is one-based. The source field `registro` is retained per row.
The CSV format has no nested type. Structured cells and the non-string scalar fields of
`trechos_parciais.csv` are JSON literals; decode those fields as JSON when used programmatically.

| CSV | Contents / relationship |
| --- | --- |
| jogos.csv | One match per partida_id. Field score, shoot-out and administrative awards are separate. |
| jogadores.csv | One player per atleta_id. |
| painel_individual.csv | Per-match individual observations. Join to jogos and jogadores with the IDs. Read valor_exibido together with status. |
| contexto_escalacao.csv | Line-up context linked to game and player; separate from individual observations. |
| observacao_estreita_nao_painel.csv | Narrow observations, separate from individual observations and line-up context. |
| amostras_partida.csv | Appendix with an optional partida_id_nucleo; blank means no cross-reference. |
| catalogo.csv | Appendix with season/competition/club scope. Not additive by default. |
| trechos_parciais.csv | Incomplete appendix outside the core; retain nested fields as JSON. |

## Português (Brasil)

Origem imediata: data/fladata.txt no commit 12872da04825415a7e462dd42cf2a2fa896cd32f.
É uma conversão desse recorte, não uma coleta nova nem uma validação esportiva.
A base aberta licenciada fica separada. A licença MIT do projeto não se aplica a estes dados.
A conversão não confirma autoria nem concede permissão de redistribuição.

Importe os CSVs como UTF-8, separados por vírgula. Configure IDs, datas, valores exibidos
e estados como texto para evitar conversões automáticas. Vazio não significa zero.
`source_line_no` é o número da linha no TXT, começando em 1. O campo `registro`
também foi mantido. As células estruturadas e os campos não textuais em
`trechos_parciais.csv` são literais JSON.

Ligue jogos e atletas a painel e escalação pelos IDs. Escalação, observações pontuais,
amostras, catálogo e trecho parcial são recortes distintos; não some os anexos ao painel.
`partida_id_nucleo` vazio não precisa ser preenchido.
"""

def literal(value):
    if type(value) is str:
        return value
    return json.dumps(value, ensure_ascii=False, separators=(",",":"), allow_nan=False)

def export(source, out):
    content = source.read_bytes()
    if hashlib.sha256(content).hexdigest()!=SOURCE_SHA256:
        raise ValueError("Input is not the published fladata snapshot")
    groups = defaultdict(list)
    for number, line in enumerate(content.splitlines(),1):
        row=json.loads(line)
        groups[row["registro"]].append((number,row))
    if {k:len(v) for k,v in groups.items()}!=EXPECTED:
        raise ValueError("The snapshot record counts changed")
    csv_bytes = {}
    tables={}
    for kind,name in NAMES.items():
        records=groups[kind]; fields=list(records[0][1])
        if any(list(row)!=fields for _,row in records):
            raise ValueError("Columns differ within "+kind)
        stream=io.StringIO(newline="")
        w=csv.writer(stream,lineterminator="\r\n")
        w.writerow(["source_line_no",*fields])
        w.writerows([i,*(literal(row[f]) for f in fields)] for i,row in records)
        value=stream.getvalue()
        check=list(csv.reader(io.StringIO(value,newline="")))
        assert check[0]==["source_line_no",*fields]
        assert len(check)==len(records)+1
        assert all(x==[str(i),*(literal(row[f]) for f in fields)] for x,(i,row) in zip(check[1:],records))
        csv_bytes[name] = value.encode("utf-8")
        tables[name]={"record_type":kind,"rows":len(records),"sha256":hashlib.sha256(csv_bytes[name]).hexdigest()}
    manifest={"schema":"flalabs-fladata-csv/v1","source":"data/fladata.txt","source_commit":SOURCE_COMMIT,
              "source_sha256":SOURCE_SHA256,"record_count":sum(EXPECTED.values()),"encoding":"UTF-8",
              "delimiter":",","tables":tables}
    csv_bytes["manifest.json"]=(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
    csv_bytes["DATA-DICTIONARY.md"]=DICTIONARY.encode("utf-8")
    with ZipFile(out,"x",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name, payload in csv_bytes.items():
            info=ZipInfo(name,date_time=(2026,12,19,0,0,0))
            info.compress_type=ZIP_DEFLATED
            info.external_attr=0o644 << 16
            z.writestr(info,payload,compresslevel=9)
    with ZipFile(out) as z:
        assert z.testzip() is None
        assert all(z.read(name)==payload for name,payload in csv_bytes.items())

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source",type=Path); ap.add_argument("output",type=Path)
    a=ap.parse_args()
    export(a.source,a.output)
