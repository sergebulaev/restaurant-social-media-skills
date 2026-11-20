#!/usr/bin/env python3
"""Every price in a post belongs to its own dish, exactly as on the menu.

    python3 scripts/check_prices.py post.txt --menu menu.csv [--allow-source event.txt] [--json]

Run it after scripts/check_post.py (that one checks that each number exists
somewhere in the sources; this one checks that a price sits next to the
right dish). For every dollar amount in the post:

1. the nearest full menu item name within 60 characters decides: the amount
   must be that item's own menu price ("Braised Short Rib, $11" fails when
   the menu says 28);
2. else the nearest dish word within 60 characters ("soup", "tacos",
   "wings"): the amount must be the price of an item that has that word
   ("Soup's only $9 today" fails when the soups cost 9.50 and 11);
3. else the amount must be a menu price, or appear in an --allow-source file
   (an event price the owner gave, such as an all-in ticket total).

Exit code 0 PASS, 1 FAIL. Stdlib only; the menu is read with the same rules
as lib/feeds/menu.py (header row, `item` and `price` columns).
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import unicodedata
from pathlib import Path

WINDOW = 60
MONEY = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?")
GENERIC = {"the", "and", "with", "for", "our", "house", "draft", "game", "hot", "cold", "special", "plate",
           "bowl", "side", "glass", "cup", "large", "small", "half", "full", "fresh", "new", "classic"}


def money(value: str) -> float | None:
    m = MONEY.search(value if value.strip().startswith("$") else "$" + value.strip())
    if not m:
        return None
    return round(float(m.group(1).replace(",", "") + "." + (m.group(2) or "0")), 2)


def load_menu(raw: bytes) -> list[dict]:
    rows = []
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        r = {k.strip().lower(): (v or "").strip() for k, v in r.items() if k}
        if r.get("item") and r.get("price"):
            rows.append({"item": r["item"], "price": r["price"], "value": money(r["price"])})
    return rows


def _stem(word: str) -> str:
    return word[:-1] if len(word) > 4 and word.endswith("s") and not word.endswith("ss") else word


def keywords(item: str) -> set[str]:
    words = re.findall(r"[a-z]+", item.lower())
    return {_stem(w) for w in words if len(w) >= 3 and w not in GENERIC}


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).replace("’", "'")
    return text


def _distance(span: tuple[int, int], price: tuple[int, int]) -> int:
    if span[1] <= price[0]:
        return price[0] - span[1]
    if price[1] <= span[0]:
        return span[0] - price[1]
    return 0


def check(text: str, menu: list[dict], allowed: set[float] | None = None) -> list[str]:
    text = _norm(text)
    low = text.lower()
    allowed = allowed or set()
    menu_values = {m["value"] for m in menu}
    names = []  # (start, end, item)
    for m in menu:
        for hit in re.finditer(re.escape(m["item"].lower()), low):
            names.append((hit.start(), hit.end(), m))
    words = []  # (start, end, stem)
    stems = {}
    for m in menu:
        for k in keywords(m["item"]):
            stems.setdefault(k, []).append(m)
    for k in stems:
        for hit in re.finditer(r"\b" + re.escape(k), low):
            words.append((hit.start(), hit.end(), k))
    problems = []
    for pm in MONEY.finditer(text):
        val = money(pm.group(0))
        span = (pm.start(), pm.end())
        near = sorted((_distance((s, e), span), s, m) for s, e, m in names if _distance((s, e), span) <= WINDOW)
        if near:
            item = near[0][2]
            if val != item["value"]:
                problems.append(f'{pm.group(0)} next to "{item["item"]}", whose menu price is {item["price"]}')
            continue
        nearw = sorted((_distance((s, e), span), k) for s, e, k in words if _distance((s, e), span) <= WINDOW)
        if nearw:
            k = nearw[0][1]
            prices = {m["value"] for m in stems[k]}
            if val not in prices:
                problems.append(f'{pm.group(0)} next to "{k}", but no menu item with that word costs that '
                                f'(menu: {", ".join(m["item"] + " " + m["price"] for m in stems[k])})')
            continue
        if val not in menu_values and val not in allowed:
            problems.append(f"{pm.group(0)} is not a menu price and no source given for it")
    return problems


def allowed_from(texts: list[str]) -> set[float]:
    out = set()
    for t in texts:
        for m in MONEY.finditer(t):
            out.add(money(m.group(0)))
        for m in re.finditer(r"(?<![\w.$])(\d+(?:\.\d{1,2})?)(?![\w%])", t):
            out.add(round(float(m.group(1)), 2))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("post", help="file with the post text, or - for stdin")
    ap.add_argument("--menu", type=Path, required=True)
    ap.add_argument("--allow-source", type=Path, action="append", default=[])
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    text = sys.stdin.read() if args.post == "-" else Path(args.post).read_text(encoding="utf-8")
    menu = load_menu(args.menu.read_bytes())
    problems = check(text, menu, allowed_from([p.read_text(encoding="utf-8") for p in args.allow_source]))
    verdict = "FAIL" if problems else "PASS"
    if args.json:
        print(json.dumps({"verdict": verdict, "problems": problems}, indent=2))
    else:
        print(f"Price check: {verdict}")
        for p in problems:
            print("  [FAIL] PRICE-MATCH: " + p)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
