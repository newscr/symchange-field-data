#!/usr/bin/env python3
"""Merges the tables of all devices into one table.

The page "SymChange bird capture" writes one file per device, data/capture_<device>.csv (one row per record).
This script reads all of them and writes

  merged/capture_all.csv      all records, one row per record, sorted by date, time and UID;
                              with the additional column source_file
  merged/duplicate_uids.csv   UIDs that occur more than once (to be checked)

If the same record (same record_id) is in several files, the version changed last is kept.
Tables written by an older version of the page have fewer columns; their rows are kept and the
missing cells stay empty.

Format: the output has a semicolon between the cells and a point as decimal sign, like the device
tables since version 1.2.0 of the page. Device tables with commas (versions up to 1.1.0) are read as well.

Usage (in the folder of the data repository):
    python3 tools/merge_capture.py
    python3 tools/merge_capture.py --data data --out merged

Default output: the folder "merged" next to the folder "tools", that is, in the data repository.
Needs Python 3 only, no further packages.
"""
import argparse
import csv
import glob
import io
import os
import sys
from datetime import datetime, timezone

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


SEP = ";"


def separator(first_line):
    """The separator of a device table, read off its header line: semicolon, or comma in older tables."""
    for sep in (";", ","):
        cells = [c.strip().strip('"') for c in first_line.split(sep)]
        if "uid" in cells and len(cells) > 1:
            return sep
    return ";" if first_line.count(";") > first_line.count(",") else ","


def read_table(path):
    """Reads a device table; returns (columns, rows as dicts), or None if the file is not a capture table."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        text = f.read()
    rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=separator(text.split("\n", 1)[0])))
    if not rows:
        return None
    head = [h.strip() for h in rows[0]]
    if "uid" not in head or "record_id" not in head:
        return None
    out = []
    for r in rows[1:]:
        if not any(c.strip() for c in r):
            continue
        out.append({h: (r[i] if i < len(r) else "") for i, h in enumerate(head) if h})
    return [h for h in head if h], out


def when(text):
    """Makes time stamps comparable (across time zones too)."""
    try:
        t = datetime.fromisoformat(text)
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        return t
    except (TypeError, ValueError):
        return datetime.min.replace(tzinfo=timezone.utc)


def write_csv(path, columns, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=SEP, lineterminator="\n")
        w.writerow(columns)
        for r in rows:
            w.writerow([r.get(c, "") for c in columns])


def main():
    ap = argparse.ArgumentParser(description="Merge the device tables of SymChange bird capture")
    ap.add_argument("--data", default=os.path.join(REPO, "data"), help="folder with capture_*.csv (default: data in the repository)")
    ap.add_argument("--out", default=os.path.join(REPO, "merged"), help="output folder (default: merged in the repository)")
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(args.data, "capture_*.csv")))
    heads, by_id, loose, skipped = [], {}, [], []
    for path in files:
        table = read_table(path)
        name = os.path.basename(path)
        if table is None:
            skipped.append(name)
            continue
        head, rows = table
        heads.append(head)
        for r in rows:
            r["source_file"] = name
            rid = r.get("record_id", "").strip()
            if not rid:
                loose.append(r)                      # row added by hand without a key: it stays
            elif rid not in by_id or when(r.get("modified_at", "")) > when(by_id[rid].get("modified_at", "")):
                by_id[rid] = r
    # Column order: that of the table with the most columns (the newest version of the page),
    # then whatever other tables have in addition.
    columns = []
    for head in sorted(heads, key=len, reverse=True):
        for h in head:
            if h not in columns:
                columns.append(h)
    rows = list(by_id.values()) + loose
    rows.sort(key=lambda r: (r.get("date", ""), r.get("time", ""), r.get("uid", ""), r.get("record_id", "")))
    columns = columns + ["source_file"]

    seen = {}
    for r in rows:
        u = r.get("uid", "").strip().upper()
        if u:
            seen.setdefault(u, []).append(r)
    dup_rows = [r for u in sorted(seen) if len(seen[u]) > 1 for r in seen[u]]

    write_csv(os.path.join(args.out, "capture_all.csv"), columns, rows)
    write_csv(os.path.join(args.out, "duplicate_uids.csv"),
              ["uid", "source_file", "device", "observer", "date", "time", "species", "ring", "record_id"], dup_rows)

    print(f"{len(files)} device tables read, {len(rows)} records in {os.path.join(args.out, 'capture_all.csv')}")
    if skipped:
        print("Skipped (not a capture table): " + ", ".join(skipped))
    if dup_rows:
        print(f"ATTENTION: {len({r['uid'].upper() for r in dup_rows})} UID(s) occur more than once, see duplicate_uids.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
