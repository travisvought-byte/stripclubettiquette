"""Apply research updates to existing rows in data/clubs.csv.

Usage:
    python3 _build/apply_updates.py UPDATES_CSV [UPDATES_CSV ...] [--dry-run]

UPDATES_CSV has the columns
    id,status,address,website,operator,alcohol,nudity,sources_add,notes_add
A blank field keeps the current value. sources_add (URLs joined with " | ") is
appended to sources, skipping URLs already there; notes_add is appended to notes.
A change of status, address, website or operator needs at least one URL in
sources_add. Rows with an unknown id or a value outside the allowed lists are
reported and skipped; nothing is written on --dry-run. Safe to run again: a
note or URL already present is not added twice.
"""
import csv
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLUBS_FILE = ROOT / "data/clubs.csv"
TODAY = date.today().isoformat()

ALLOWED = {
    "status": {"unverified", "reported-open", "verified", "unknown", "closed"},
    "alcohol": {"yes", "no", "byob", "unknown"},
    "nudity": {"topless", "nude", "unknown"},
}
# An individual's name is never an operator; require an entity marker.
ENTITY = re.compile(r"\b(inc|llc|l\.l\.c|corp|corporation|co|company|ltd|lp|llp|pllc|holdings|enterprises|group|associates|partners|management|trust)\b\.?", re.I)


def main(argv):
    dry = "--dry-run" in argv
    files = [a for a in argv if a != "--dry-run"]
    if not files:
        sys.exit(__doc__)
    with open(CLUBS_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = list(reader)
    by_id = {r["id"]: r for r in rows}
    changed, skipped = set(), []
    for path in files:
        with open(path, newline="", encoding="utf-8") as f:
            for n, u in enumerate(csv.DictReader(f), start=2):
                where = f"{path}:{n}"
                u = {k: (v or "").strip() for k, v in u.items() if k}
                row = by_id.get(u.get("id", ""))
                if not row:
                    skipped.append(f"{where}: unknown id {u.get('id')!r}")
                    continue
                bad = [k for k, ok in ALLOWED.items() if u.get(k) and u[k] not in ok]
                if bad:
                    skipped.append(f"{where}: bad value in {', '.join(bad)}")
                    continue
                urls = [s.strip() for s in u.get("sources_add", "").split("|") if s.strip().startswith("http")]
                key_change = any(u.get(k) and u[k] != row[k] for k in ("status", "address", "website", "operator"))
                if key_change and not urls:
                    skipped.append(f"{where}: {row['id']} changes a field without a source")
                    continue
                if u.get("operator") and not ENTITY.search(u["operator"]):
                    skipped.append(f"{where}: {row['id']} operator {u['operator']!r} doesn't look like a legal entity; left out")
                    u["operator"] = ""
                if u.get("website") and not u["website"].startswith("http"):
                    u["website"] = ""
                before = dict(row)
                for k in ("status", "address", "website", "operator", "alcohol", "nudity"):
                    if u.get(k) and not (k in ("alcohol", "nudity") and u[k] == "unknown" and row[k] != "unknown"):
                        row[k] = u[k]
                have = [s.strip() for s in row["sources"].split("|") if s.strip()]
                for s in urls:
                    if s not in have:
                        have.append(s)
                row["sources"] = " | ".join(have)
                note = u.get("notes_add", "")
                if note and note not in row["notes"]:
                    row["notes"] = (row["notes"] + " " + note).strip()
                if row != before:
                    row["last_researched"] = TODAY
                    changed.add(row["id"])
    for s in skipped:
        print("SKIP", s)
    print(f"{'Would update' if dry else 'Updated'} {len(changed)} clubs.")
    if not dry and changed:
        with open(CLUBS_FILE, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
