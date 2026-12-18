#!/usr/bin/env python3
"""Compare authorized local CSV observations without averaging or fetching data."""
import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlsplit

KEY = ("match_id", "player_id", "metric")
REQUIRED = KEY + ("scope", "unit", "value", "source_id", "source_url", "observed_at")
OPTIONAL = ("definition_id",)
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")


def read_records(paths):
    for path in paths:
        path = Path(path)
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, strict=True)
            fields = reader.fieldnames or []
            if len(fields) != len(set(fields)) or not set(REQUIRED) <= set(fields) <= set(REQUIRED + OPTIONAL):
                raise ValueError(f"{path}: expected columns {', '.join(REQUIRED)}; optional: definition_id")
            for row in reader:
                label = f"{path}:{reader.line_num}"
                if None in row or any(value is None for value in row.values()):
                    raise ValueError(f"{label}: wrong number of columns")
                record = {key: row.get(key, "").strip() for key in REQUIRED + OPTIONAL}
                if any(not record[key] for key in REQUIRED if key != "value"):
                    raise ValueError(f"{label}: empty required field")
                timestamp = record["observed_at"]
                try:
                    observed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                    if observed.utcoffset() is None:
                        raise ValueError("timezone required")
                    observed = observed.astimezone(timezone.utc)
                except (ValueError, OverflowError):
                    raise ValueError(f"{label}: observed_at must be ISO 8601 with timezone") from None
                url = urlsplit(record["source_url"])
                if url.scheme not in ("https", "http") or not url.hostname or url.username is not None:
                    raise ValueError(f"{label}: invalid public source URL")
                value = record["value"]
                try:
                    numeric = Decimal(value) if value and NUMBER.fullmatch(value) else None
                    if value and (numeric is None or not numeric.is_finite()):
                        raise InvalidOperation
                except InvalidOperation:
                    raise ValueError(f"{label}: value must be decimal or blank (unknown)") from None
                yield record, observed, numeric


def compare_group(records):
    by_source = defaultdict(list)
    for record, timestamp, value in records:
        by_source[record["source_id"]].append((record, timestamp, value))
    active, revisions, ambiguous = [], [], []
    for source in sorted(by_source):
        entries = sorted(by_source[source], key=lambda item: (
            item[1], item[0]["source_url"], item[0]["observed_at"], item[0]["definition_id"], item[0]["value"],
        ))
        revisions.extend(record for record, _, _ in entries)
        newest = [item for item in entries if item[1] == entries[-1][1]]
        if len({(item[0]["definition_id"], item[2]) for item in newest}) > 1:
            ambiguous.append(source)
        else:
            active.append(newest[0])
    known = [(row, value) for row, _, value in active if value is not None]
    if ambiguous:
        status, reason = "incomparable", "conflicting_same_source_revisions_at_same_timestamp"
    elif len(known) < 2:
        status, reason = "insufficient", "fewer_than_two_sources_with_values"
    elif any(not row["definition_id"] for row, _ in known):
        status, reason = "needs_definition", "definition_id_missing_for_observed_value"
    elif len({row["definition_id"] for row, _ in known}) > 1:
        status, reason = "incomparable", "different_metric_definitions"
    elif len({value for _, value in known}) == 1:
        status, reason = "agreement", "exact_decimal_equality"
    else:
        status, reason = "conflict", "different_values_same_definition"
    return {
        "status": status, "reason": reason,
        "latest": [row for row, _, _ in active],
        "revisions": revisions,
        "sources_with_value": len(known),
        "ambiguous_source_ids": ambiguous,
    }


def compare_observations(paths):
    metrics = defaultdict(lambda: defaultdict(list))
    for record, timestamp, value in read_records(paths):
        group = tuple(record[key] for key in KEY)
        unit_scope = record["scope"], record["unit"]
        metrics[group][unit_scope].append((record, timestamp, value))
    for key, grouped in sorted(metrics.items()):
        groups = [
            {"scope": scope, "unit": unit, **compare_group(records)}
            for (scope, unit), records in sorted(grouped.items())
        ]
        status, reason = ("incomparable", "different_scopes_or_units") if len(groups) > 1 else (
            groups[0]["status"], groups[0]["reason"],
        )
        yield {**dict(zip(KEY, key)), "status": status, "reason": reason, "groups": groups}


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=(
            "Required CSV columns: " + ", ".join(REQUIRED)
            + ". Optional definition_id must match before numeric comparison; blank value is unknown. "
            "Use one source_id consistently across aliases/revisions. Exact decimal, no conversion, "
            "no tolerance, no averaging. Emits JSONL with URLs and original timestamps."
        ),
    )
    parser.add_argument("csv", metavar="CSV", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, help="JSONL output file (default: stdout)")
    args = parser.parse_args()
    try:
        result = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                         for row in compare_observations(args.csv))
        if args.output is None:
            sys.stdout.write(result)
        else:
            if args.output.resolve() in {path.resolve() for path in args.csv}:
                raise ValueError("output must not overwrite an input CSV")
            args.output.write_text(result, encoding="utf-8")
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(1, f"Comparison failed: {exc}\n")


if __name__ == "__main__":
    main()
