#!/usr/bin/env python3
"""Build deterministic, offline-readable snapshot chunks from the published TXT."""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import io
import json
import re
from pathlib import Path

PINNED_BLOB = "6513be753dc805d8d8ec1b6af665cb7ede79af00"
PINNED_BYTES = 22_693_045
PINNED_ROWS = 64_782
PINNED_COMMIT = "12872da04825415a7e462dd42cf2a2fa896cd32f"
CHUNK_CHARS = 196_000  # ASCII/base64; divisible by 4. Includes neither quotes nor JS syntax.
TAG_BEGIN = "<!-- SNAPSHOT PARTS: generated -->"
TAG_END = "<!-- END SNAPSHOT PARTS -->"

def load_snapshot(source: Path) -> dict:
    raw = source.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
    if len(raw) != PINNED_BYTES or blob != PINNED_BLOB:
        raise ValueError("Input does not match the pinned public TXT byte-for-byte.")

    groups: dict = {}
    records = 0
    # Split only the actual newline delimiter, not Unicode separators within JSON strings.
    for line_number, line in enumerate(raw.decode("utf-8-sig").split("\n"), start=1):
        if not line.strip():
            continue
        record = json.loads(line)
        if not isinstance(record, dict) or not isinstance(record.get("registro"), str):
            raise ValueError(f"Unexpected format at source line {line_number}.")
        key = record["registro"]
        g = groups.setdefault(key, {"header": [], "rows": []})
        for field in record:
            if field not in g["header"]:
                g["header"].append(field)
        g["rows"].append([line_number, record])
        records += 1
    if records != PINNED_ROWS:
        raise ValueError("The record count does not match the reviewed source.")
    return {
        "metadata": {
            "source_file": "data/fladata.txt",
            "git_commit": PINNED_COMMIT,
            "git_blob": PINNED_BLOB,
            "source_bytes": PINNED_BYTES,
            "records": records,
            "counts": {k: len(g["rows"]) for k, g in groups.items()},
        },
        "groups": groups,
    }

def emit(source: Path, output: Path) -> dict:
    payload = load_snapshot(source)
    plain = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", compresslevel=9, mtime=0) as zipped:
        zipped.write(plain)
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    pieces = [encoded[i:i + CHUNK_CHARS] for i in range(0, len(encoded), CHUNK_CHARS)]
    files = {f"snapshot-{i:02d}.js": (
        '/* Generated from the pinned public data/fladata.txt; do not edit. */\n'
        'globalThis.FlaDataParts ??= [];\n'
        f'globalThis.FlaDataParts[{i - 1}] = "{part}";\n'
    ) for i, part in enumerate(pieces, start=1)}
    manifest = {
        **payload["metadata"],
        "codec": "gzip+base64",
        "parts": len(pieces),
        "gzip_bytes": len(buf.getvalue()),
        "uncompressed_bytes": len(plain),
        "json_sha256": hashlib.sha256(plain).hexdigest(),
        "files": list(files),
    }
    tags = "\n".join(
        f'<script defer src="{name}"></script>' for name in ["snapshot-meta.js", *files, "viewer.js"]
    )
    index = output / "index.html"
    html = index.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(TAG_BEGIN) + ".*?" + re.escape(TAG_END), re.DOTALL)
    html, count = pattern.subn(TAG_BEGIN + "\n" + tags + "\n" + TAG_END, html)
    if count != 1:
        raise ValueError("Expected exactly one snapshot part marker in index.html.")
    (output / "snapshot-meta.js").write_text(
        "/* Generated metadata. */\nglobalThis.FlaDataManifest = "
        + json.dumps(manifest, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + ";\n", encoding="utf-8"
    )
    for name, content in files.items():
        (output / name).write_text(content, encoding="ascii", newline="\n")
    for f in output.glob("snapshot-*.js"):
        if f.name != "snapshot-meta.js" and f.name not in files:
            f.unlink()
    (output / "snapshot-manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    index.write_text(html, encoding="utf-8")
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path, nargs="?", default=Path("data/fladata.txt"))
    p.add_argument("output", type=Path, nargs="?", default=Path("docs/fladata"))
    args=p.parse_args()
    print(json.dumps(emit(args.source, args.output), ensure_ascii=False))

if __name__ == "__main__":
    main()
