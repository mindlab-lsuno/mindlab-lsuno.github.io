#!/usr/bin/env python3
"""Rewrite _data/citations.yml from Google Scholar citation counts.

    python3 tools/scholar_counts.py ROWS_FILE

ROWS_FILE has one Scholar entry per line, "ID:count", for every row of the profile list
(https://scholar.google.com/citations?user=1IOdoKAAAAAJ&hl=en&view_op=list_works&pagesize=100).
ID is the part after "1IOdoKAAAAAJ:" in the title link's citation_for_view. In the page, this gives the lines:

    [...document.querySelectorAll('#gsc_a_b .gsc_a_tr')].map(r => {
      const h = r.querySelector('.gsc_a_at').getAttribute('href');
      return h.match(/1IOdoKAAAAAJ:([^&]+)/)[1] + ':' + (parseInt(r.querySelector('.gsc_a_ac').innerText) || 0);
    })

The script also lists papers in publications.yml whose `scholar` IDs are missing from the rows.
"""
import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
HEADER = """\
# Google Scholar citation counts, one per Scholar entry, shown as "Cited by" on the Publications page.
# Written by tools/scholar_counts.py from the profile list; do not edit by hand.
# Keys are Scholar entry IDs. A paper in publications.yml points to its entries with `scholar`;
# its count is the sum over those entries (a published paper and its preprint can be separate entries).
"""


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    counts = {}
    for line in Path(sys.argv[1]).read_text(encoding="utf-8").split():
        sid, _, n = line.strip().rpartition(":")
        if not sid or not n.isdigit():
            raise SystemExit(f"bad line: {line!r}")
        counts[sid] = int(n)
    if not counts:
        raise SystemExit("no rows")
    today = dt.datetime.now(ZoneInfo("America/Chicago")).date().isoformat()
    body = "".join(f"  '{sid}': {counts[sid]}\n" for sid in sorted(counts))
    (ROOT / "_data/citations.yml").write_text(f"{HEADER}updated: {today}\ncounts:\n{body}", encoding="utf-8")

    pubs = yaml.safe_load((ROOT / "_data/publications.yml").read_text(encoding="utf-8"))
    missing = []
    for p in pubs:
        ids = p.get("scholar") or []
        ids = [ids] if isinstance(ids, str) else ids
        missing += [f"{p['key']}: {sid}" for sid in ids if sid not in counts]
    print(f"{len(counts)} entries, {sum(counts.values())} citations, updated {today}")
    if missing:
        print("scholar IDs in publications.yml not in the rows:\n  " + "\n  ".join(missing))


if __name__ == "__main__":
    main()
