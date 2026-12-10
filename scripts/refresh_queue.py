#!/usr/bin/env python3
"""Pick the roster entries the weekly refresh re-checks this run.

The web3 leg can re-check only a capped number of entries per run. It used to
take the oldest `last_verified` first, which never picks an entry whose
deadline passes between refreshes: the entry was checked recently, so it is
never old enough. On 10 Dec 2026 Alliance DAO, HUST BK-Fintech Hackday and
Draper University still read `open` weeks after their deadlines (#96).

This command picks, in order:

  1. every `open`, `rolling` or `cohort-based` entry whose notes or cadence
     name a date AFTER its `last_verified` and BEFORE today: a date that was
     upcoming when the entry was last checked and has since passed ("lapsed"),
     earliest lapse first;
  2. then the oldest `last_verified`, entries not `closed` before `closed`,
     until the cap is reached.

Ties break on the entry id, so the order is total. Lapsed entries count toward
the cap. A date already past when the entry was last checked is not lapsed:
the notes already speak of it as past, and flagging every historical mention
would fill the queue with entries that are fine. A "Checked <date>" stamp is
not a deadline and is ignored.

Dates are read from prose: ISO dates, "Nov 18, 2026", "November 18",
"18 November 2026", "Sep 1". A date with no year takes the year that puts it
nearest the entry's `last_verified`, which is when the note was written.

Prints one JSON result to stdout. With `--github-output PATH` it also appends
`queue=` (comma-separated ids) and `lapsed=` (id and date) lines for a
workflow step to pass into the leg's prompt.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

ACTIVE = ("open", "rolling", "cohort-based")
SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}
_MONTH = (r"(?P<{g}>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|"
          r"july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?")
_DAY = r"(?P<{g}>[0-3]?\d)(?:st|nd|rd|th)?"
_YEAR = r"(?:,?\s+(?P<{g}>20\d\d))?"
DATE = re.compile(
    r"(?<![\w-])(?:"
    r"(?P<iy>20\d\d)-(?P<im>[01]\d)-(?P<id>[0-3]\d)"
    r"|" + _MONTH.format(g="m1") + r"\s+" + _DAY.format(g="d1") + r"\b" + _YEAR.format(g="y1") +
    r"|" + _DAY.format(g="d2") + r"\s+" + _MONTH.format(g="m2") + r"\b" + _YEAR.format(g="y2") +
    r")",
    re.IGNORECASE,
)
CHECKED = re.compile(r"\bchecked\s*(?:on\s*)?$", re.IGNORECASE)


def _parse_iso(value: object) -> dt.date | None:
    try:
        return dt.date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def _nearest(month: int, day: int, anchor: dt.date) -> dt.date | None:
    options = []
    for year in (anchor.year - 1, anchor.year, anchor.year + 1):
        try:
            options.append(dt.date(year, month, day))
        except ValueError:
            continue
    return min(options, key=lambda d: (abs((d - anchor).days), d)) if options else None


def dates_in(text: str, anchor: dt.date) -> list[dt.date]:
    """Every date the prose names, skipping "Checked <date>" stamps."""
    found = []
    for match in DATE.finditer(text or ""):
        if CHECKED.search(text[max(0, match.start() - 12):match.start()]):
            continue
        g = match.groupdict()
        try:
            if g["iy"]:
                found.append(dt.date(int(g["iy"]), int(g["im"]), int(g["id"])))
                continue
            month = MONTHS[(g["m1"] or g["m2"]).lower()[:3]]
            day = int(g["d1"] or g["d2"])
            year = g["y1"] or g["y2"]
            date = dt.date(int(year), month, day) if year else _nearest(month, day, anchor)
        except (ValueError, KeyError):
            continue
        if date:
            found.append(date)
    return found


def lapsed_dates(entry: dict, today: dt.date) -> list[dt.date]:
    """Dates upcoming at the last check that have passed since."""
    verified = _parse_iso(entry.get("last_verified"))
    if entry.get("status") not in ACTIVE or verified is None:
        return []
    text = " ".join(str(entry.get(k) or "") for k in ("cadence", "notes"))
    return sorted({d for d in dates_in(text, verified) if verified < d < today})


def select(entries: list[dict], today: dt.date, limit: int) -> dict:
    entries = [e for e in entries if isinstance(e, dict) and isinstance(e.get("id"), str)]
    lapsed = []
    for entry in entries:
        dates = lapsed_dates(entry, today)
        if dates:
            lapsed.append((dates[0], entry["id"], dates))
    lapsed.sort(key=lambda item: (item[0], item[1]))

    def age_key(entry: dict):
        verified = _parse_iso(entry.get("last_verified")) or dt.date.min
        return (verified, entry.get("status") == "closed", entry["id"])

    picked: list[dict] = []
    seen: set[str] = set()
    for _, entry_id, dates in lapsed[:limit]:
        picked.append({"id": entry_id, "reason": "lapsed", "dates": [d.isoformat() for d in dates]})
        seen.add(entry_id)
    for entry in sorted(entries, key=age_key):
        if len(picked) >= limit:
            break
        if entry["id"] not in seen:
            picked.append({"id": entry["id"], "reason": "oldest",
                           "last_verified": entry.get("last_verified")})
            seen.add(entry["id"])
    return {
        "today": today.isoformat(),
        "limit": limit,
        "selected": picked,
        "lapsed": [{"id": i, "dates": [d.isoformat() for d in ds]} for _, i, ds in lapsed],
        "lapsed_over_cap": [i for _, i, _ in lapsed[limit:]],
    }


def github_lines(result: dict) -> str:
    ids = [p["id"] for p in result["selected"] if SAFE_ID.match(p["id"])]
    lapsed = [f"{p['id']} ({p['dates'][0]})" for p in result["selected"]
              if p["reason"] == "lapsed" and SAFE_ID.match(p["id"])]
    return f"queue={', '.join(ids) or 'none'}\nlapsed={', '.join(lapsed) or 'none'}\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("roster", type=Path)
    parser.add_argument("--list-key", default="opportunities")
    parser.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today())
    parser.add_argument("--limit", type=int, default=15)
    parser.add_argument("--github-output", type=Path)
    args = parser.parse_args(argv)
    if args.limit < 1:
        parser.error("--limit must be at least 1")

    data = json.loads(args.roster.read_text(encoding="utf-8"))
    result = select(data.get(args.list_key, []), args.today, args.limit)
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as out:
            out.write(github_lines(result))
    if result["lapsed_over_cap"]:
        print(f"refresh_queue: {len(result['lapsed_over_cap'])} lapsed entries exceed the cap "
              f"and wait for next run: {', '.join(result['lapsed_over_cap'])}", file=sys.stderr)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
