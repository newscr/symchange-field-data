#!/usr/bin/env python3
"""Merges the tables of all devices into one table.

The page "SymChange bird capture" writes one file per device, data/capture_<device>.csv. Since version 1.3.0
of the page such a table is a log: every uploaded version of a record is a row of its own (column revision:
1, 2, 3 ...), a record deleted on the device gets a row that marks the deletion (column deleted_at), and rows
are only ever added. This script reads all device tables and writes

  merged/capture_all.csv       the records as they stand: one row per record, its newest version;
                               deleted records are left out; sorted by date, time and UID;
                               with the additional column source_file
  merged/capture_history.csv   every uploaded version of every record, deleted ones included; with the
                               additional columns state (current, earlier or deleted) and source_file
  merged/duplicate_uids.csv    records whose UID occurs more than once (to be checked)

Records are told apart by record_id, the key every record gets on the device, never by the UID:
two birds that were given the same UID by mistake stay two rows and are listed in duplicate_uids.csv.
The newest version of a record is the one changed last (modified_at); among equally old ones the one with the
higher revision, then the one from the table of the device that made the record.
Tables written by another version of the page have other columns; their rows are kept and cells a table
does not have stay empty. The columns stand in the order of the newest version of the page, columns that
only older tables have come last. A row without a revision counts as revision 1.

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
LOG_COLUMNS = ["revision", "deleted_at"]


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


def revision(row):
    """The revision of a row as a number; rows of older tables have none and count as 1."""
    try:
        n = int(str(row.get("revision", "")).strip())
        return n if n > 0 else 1
    except ValueError:
        return 1


def page_version(row):
    """The version of the page that wrote a row, as numbers: "1.3.0" -> (1, 3, 0)."""
    try:
        return tuple(int(x) for x in str(row.get("app_version", "")).strip().split("."))
    except ValueError:
        return (0,)


def home(row):
    """True if the row stands in the table of the device that made the record."""
    return row["source_file"] == "capture_" + row.get("device", "").strip() + ".csv"


def rank(row):
    """Sorts the versions of one record: the newest one comes last."""
    return (when(row.get("modified_at", "")), revision(row), 1 if home(row) else 0, row["_n"])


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
    heads, versions, loose, skipped, n = [], {}, [], [], 0
    for path in files:
        table = read_table(path)
        name = os.path.basename(path)
        if table is None:
            skipped.append(name)
            continue
        head, rows = table
        heads.append((max([page_version(r) for r in rows] or [(0,)]), len(head), head))
        for r in rows:
            n += 1
            r["source_file"], r["_n"] = name, n
            r["revision"] = str(revision(r))
            r.setdefault("deleted_at", "")
            rid = r.get("record_id", "").strip()
            if rid:
                versions.setdefault(rid, []).append(r)
            else:
                loose.append(r)                      # row added by hand without a key: it stays

    # Column order: that of the table written by the newest version of the page (among equal ones the
    # table with the most columns); columns that only other tables have follow at the end.
    columns = []
    for _, _, head in sorted(heads, key=lambda x: (x[0], x[1]), reverse=True):
        for h in head:
            if h not in columns:
                columns.append(h)
    columns = [c for c in columns if c not in LOG_COLUMNS]

    current, history, deleted = [], [], 0
    for rid, rows in versions.items():
        # the same version can stand in several tables (a device that imported the table of another one): once is enough
        unique = {}
        for r in sorted(rows, key=rank):
            unique[tuple((c, r.get(c, "")) for c in columns + LOG_COLUMNS)] = r
        rows = sorted(unique.values(), key=rank)
        newest = rows[-1]
        for r in rows:
            r["state"] = "earlier"
            r["_sort"] = (newest.get("date", ""), newest.get("time", ""), newest.get("uid", ""), rid)
        if newest["deleted_at"].strip():
            newest["state"] = "deleted"
            deleted += 1
        else:
            newest["state"] = "current"
            current.append(newest)
        history.extend(rows)
    for r in loose:
        r["state"] = "current"
        r["_sort"] = (r.get("date", ""), r.get("time", ""), r.get("uid", ""), "")
    current.extend(loose)
    history.extend(loose)

    current.sort(key=lambda r: (r.get("date", ""), r.get("time", ""), r.get("uid", ""), r.get("record_id", "")))
    history.sort(key=lambda r: (r["_sort"], when(r.get("modified_at", "")), revision(r), r["_n"]))

    seen = {}
    for r in current:
        u = r.get("uid", "").strip().upper()
        if u:
            seen.setdefault(u, []).append(r)
    dup_rows = [r for u in sorted(seen) if len(seen[u]) > 1 for r in seen[u]]

    write_csv(os.path.join(args.out, "capture_all.csv"), columns + ["revision", "source_file"], current)
    write_csv(os.path.join(args.out, "capture_history.csv"), columns + ["revision", "deleted_at", "state", "source_file"], history)
    write_csv(os.path.join(args.out, "duplicate_uids.csv"),
              ["uid", "source_file", "device", "observer", "date", "time", "species", "ring", "record_id"], dup_rows)

    print(f"{len(files)} device tables read, {len(current)} records in {os.path.join(args.out, 'capture_all.csv')}")
    print(f"{len(history)} uploaded versions in capture_history.csv"
          + (f", {deleted} of the records deleted on a device" if deleted else ""))
    if skipped:
        print("Skipped (not a capture table): " + ", ".join(skipped))
    if dup_rows:
        print(f"ATTENTION: {len({r['uid'].upper() for r in dup_rows})} UID(s) occur more than once, see duplicate_uids.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
