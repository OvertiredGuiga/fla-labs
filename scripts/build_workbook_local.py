from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from datetime import date, datetime, time, timedelta
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "scripts" / "workbook_local.html"
NARRATIVE = {"Inicio", "Exemplo"}

def to_json_value(value):
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, timedelta):
        return str(value)
    return value

def js_data(source, out):
    workbook = load_workbook(source, read_only=True, data_only=False, keep_links=False)
    counts = {}
    try:
        with out.open("w", encoding="utf-8", newline="\n") as file:
            file.write("globalThis.FlaWorkbook = {\n")
            for i, sheet in enumerate(workbook.worksheets):
                if i:
                    file.write(",\n")
                file.write(json.dumps(sheet.title, ensure_ascii=True) + ': {"header":')
                rows = sheet.values
                first = next(rows, None)
                header = None if sheet.title in NARRATIVE else first
                file.write(json.dumps(header, ensure_ascii=True, allow_nan=False, default=to_json_value))
                file.write(',"width":' + str(sheet.max_column) + ',"rows":[\n')
                counts[sheet.title] = 0
                start = 1
                if first is not None:
                    if header is None:
                        file.write(json.dumps([1, *first], ensure_ascii=True, allow_nan=False, default=to_json_value))
                        counts[sheet.title] = 1
                    start = 2
                for number, values in enumerate(rows, start):
                    if not any(value is not None for value in values):
                        continue
                    if counts[sheet.title]:
                        file.write(",\n")
                    file.write(json.dumps([number, *values], ensure_ascii=True, allow_nan=False, default=to_json_value))
                    counts[sheet.title] += 1
                file.write("\n]}")
            file.write("\n};\n")
    finally:
        workbook.close()
    return counts

def create(source, output):
    if not source.is_file() or source.suffix.lower() != ".xlsx":
        raise ValueError("Informe um arquivo .xlsx existente.")
    if output.exists() or not output.parent.is_dir():
        raise ValueError("A saída deve ser uma pasta nova dentro de uma pasta existente.")
    if any((p / ".git").is_file() or (p / ".git" / "HEAD").is_file()
           for p in [output, *output.parents]):
        raise ValueError("Use uma saída privada, fora de qualquer checkout Git.")
    with tempfile.TemporaryDirectory(prefix=".flalabs-", dir=output.parent) as temp:
        package = Path(temp) / "painel"
        shutil.copytree(ROOT / "docs", package)
        counts = js_data(source, package / "workbook-data.js")
        open_panel = package / "index.html"
        html = open_panel.read_text(encoding="utf-8")
        nav = '<nav class="lab-nav" aria-label="Visões do Fla Labs">'
        if html.count(nav) != 1:
            raise ValueError("A navegação do painel aberto mudou; nenhuma saída criada.")
        (package / "painel-aberto.html").write_text(
            html.replace(nav, nav + '<a href="index.html">Planilha de trabalho</a>'), encoding="utf-8"
        )
        shutil.copyfile(TEMPLATE, open_panel)
        sources = package / "fontes.html"
        sources.write_text(
            sources.read_text(encoding="utf-8").replace('href="index.html#visao-time"', 'href="painel-aberto.html#visao-time"'),
            encoding="utf-8",
        )
        package.rename(output)
    return counts

def main():
    parser = argparse.ArgumentParser(description="Gere o painel privado do Fla Labs com uma planilha já carregada.")
    parser.add_argument("workbook", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    counts = create(args.workbook.resolve(), args.output.resolve())
    print(json.dumps(counts, ensure_ascii=False))

if __name__ == "__main__":
    main()
