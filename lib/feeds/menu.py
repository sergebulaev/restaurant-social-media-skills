"""The restaurant's own menu as CSV: the one source nobody else has.

Columns (header row, any order; extra columns are kept):
    item, price, category, description, tags, available
`tags` is a ;-list the calendar uses: soup, hot, cold, grill, patio, game-day,
vegetarian, vegan, gluten-free (claim only if true), seasonal, brunch.
`available` = yes/no/86 ("86" = out today). Prices stay as written; a post
quotes them exactly and only with the item they belong to.
"""
from __future__ import annotations

import csv
import io

FIXTURE = "menu-sample.csv"
REQUIRED = ("item", "price")


def parse(raw: bytes) -> list[dict]:
    rows = []
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        r = {k.strip().lower(): (v or "").strip() for k, v in r.items() if k}
        if not r.get("item"):
            continue
        r["tags"] = [t.strip().lower() for t in r.get("tags", "").split(";") if t.strip()]
        r["available"] = (r.get("available") or "yes").lower()
        rows.append(r)
    return rows


def by_tag(menu: list[dict], *tags: str) -> list[dict]:
    want = set(tags)
    return [m for m in menu if want & set(m["tags"]) and m["available"] not in ("no", "86")]


def check(menu: list[dict]) -> list[str]:
    if not menu:
        return ["empty menu"]
    return [f"menu row without {c}" for c in REQUIRED if not all(m.get(c) for m in menu)]
