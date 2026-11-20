"""Menu Calendar: the restaurant's menu + the NWS forecast -> specials.

Two uses, one set of rules:

1. Autopilot (autopilot/watch.py), daily. Contract:
       events(config, fixtures, today) -> list of
       {"id", "title", "template", "fields", "data", "angle", "card"}
   One event at most: today's weather special. Cold or rainy -> a soup or
   comfort dish; warm and dry -> a patio or cold dish. The id is
   `menu-weather-<date>-<item>`, so the same special is drafted once
   (dedup by date + item). No event when the day is in between, when no
   menu item carries a matching tag, or while an NWS warning is in effect
   for the restaurant (no promotion during a storm warning).
   The autopilot never features an item tagged `alcohol`.

2. The two-week plan (skills/restaurant-menu-calendar):
       python3 autopilot/trigger.py --plan --menu menu.csv --forecast forecast.json \
           [--holidays holidays.json] [--events events.csv] [--start YYYY-MM-DD] [--days 14]
   prints a JSON list of plan rows (date, slot, item, price, why, source).
   Days beyond the 7-day forecast get a "weather slot, decided on the day".

Every number a post may use is in `data` as the string the source holds:
the menu price ("9.50"), the forecast high ("58") and chance of rain ("94").
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib.feeds import holidays as holidays_feed  # noqa: E402
from lib.feeds import menu as menu_feed  # noqa: E402
from lib.feeds import nws_alerts, nws_forecast  # noqa: E402

THRESHOLDS = {"cold_high_max": 45, "rain_precip_min": 50, "warm_high_min": 65, "warm_precip_max": 20}
TAGS = {"rainy": ("soup", "hot", "comfort"), "cold": ("soup", "hot", "comfort"),
        "warm": ("patio", "cold", "grill")}
TEMPLATE = {"rainy": "rainy_special", "cold": "cold_special", "warm": "warm_special"}
NEVER_AUTO = {"alcohol"}


# ------------------------------------------------------------------ helpers
def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def price_label(price: str) -> str:
    p = price.strip()
    return p if p.startswith("$") or not p else f"${p}"


def classify(day: dict, t: dict | None = None) -> str | None:
    """'rainy', 'cold', 'warm' or None for one daily() row (degrees F)."""
    t = {**THRESHOLDS, **(t or {})}
    precip = float(day["precip"]) if day.get("precip") else 0.0
    high = float(day["high"]) if day.get("high") else None
    if precip >= t["rain_precip_min"]:
        return "rainy"
    if high is not None and high <= t["cold_high_max"]:
        return "cold"
    if high is not None and high >= t["warm_high_min"] and precip <= t["warm_precip_max"]:
        return "warm"
    return None


def pick(menu: list[dict], kind: str, date: str, exclude: set | None = None) -> dict | None:
    """A deterministic rotation: the same date always picks the same item,
    the next day moves on. Only available items, never `alcohol` ones."""
    pool = [m for m in menu_feed.by_tag(menu, *TAGS[kind])
            if not (set(m["tags"]) & NEVER_AUTO) and m["item"] not in (exclude or set())]
    if kind == "rainy":  # soup first on a rainy day, when there is soup
        soups = [m for m in pool if "soup" in m["tags"]]
        pool = soups or pool
    if not pool:
        return None
    pool = sorted(pool, key=lambda m: m["item"])
    return pool[dt.date.fromisoformat(date).toordinal() % len(pool)]


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:] if text else text


def special(day: dict, menu: list[dict], profile: dict, t: dict | None = None) -> dict | None:
    kind = classify(day, t)
    if not kind:
        return None
    item = pick(menu, kind, day["date"])
    if not item:
        return None
    data = {"date": day["date"], "day_name": day["day_name"], "high": day["high"], "unit": day["unit"],
            "precip": day["precip"] or "0", "short_forecast": day["short_forecast"],
            "item": item["item"], "price": item["price"], "price_label": price_label(item["price"]),
            "description": item.get("description", ""), "category": item.get("category", ""),
            "source_forecast": nws_forecast.SOURCE, "source_menu": "the restaurant's menu"}
    patio = str(profile.get("patio", "")).lower() == "yes" and kind == "warm"
    fields = {**data, "forecast_lc": day["short_forecast"].lower(),
              "description_lc": _lower_first(item.get("description", "")),
              "patio_line": " The patio is open." if patio else ""}
    return {"kind": kind, "item": item, "data": data, "fields": fields}


def is_closed(date: str, closed: list[str]) -> bool:
    """`closed` holds ISO dates ("2026-11-26") and weekday names ("Monday")."""
    weekday = dt.date.fromisoformat(date).strftime("%A").lower()
    return any(c.strip().lower() in (date, weekday) for c in closed or [])


def active_warnings(alerts: list[dict], zones: list[str] | None = None) -> list[dict]:
    """Warnings (not watches or advisories) that cover the restaurant. With
    `zones` (UGC or SAME codes), only alerts naming one of them count."""
    out = []
    for a in alerts:
        if not (a.get("event") or "").endswith("Warning"):
            continue
        if zones is not None and not (set(zones) & set(a.get("zones", []) + a.get("same", []))):
            continue
        out.append(a)
    return out


def load_menu(config: dict, fixtures: Path | None) -> list[dict]:
    if fixtures:
        return menu_feed.parse((Path(fixtures) / menu_feed.FIXTURE).read_bytes())
    path = config.get("menu_file") or config.get("profile", {}).get("menu_file")
    if not path:
        raise RuntimeError("no menu_file in autopilot/config.json")
    p = Path(path)
    p = p if p.is_absolute() else ROOT / p
    return menu_feed.parse(p.read_bytes())


def _pretty(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{d.strftime('%a')} {d.strftime('%b')} {d.day}"


# ------------------------------------------------------------------ autopilot
def events(config: dict, fixtures: Path | None = None, today: str = "") -> list[dict]:
    profile = config.get("profile", {})
    today = today or dt.date.today().isoformat()
    fx = config.get("fixtures", {})
    menu = load_menu(config, fixtures)
    problems = menu_feed.check(menu)
    if problems:
        raise RuntimeError("menu: " + "; ".join(problems))
    if fixtures:
        raw = (Path(fixtures) / fx.get("forecast", nws_forecast.FIXTURE)).read_bytes()
        alerts = nws_alerts.parse((Path(fixtures) / fx.get("alerts", nws_alerts.FIXTURE)).read_bytes())
        zones = config.get("alert_zones") or []
    else:
        lat, lon = profile.get("lat"), profile.get("lon")
        if not (lat and lon):
            raise RuntimeError("profile lat and lon are needed for the forecast")
        raw = nws_forecast.fetch(lat, lon, url=config.get("forecast_url", ""))
        alerts = nws_alerts.parse(nws_alerts.fetch(point=f"{lat},{lon}"))
        zones = None  # the point query already covers the restaurant
    periods = nws_forecast.parse(raw)
    problems = nws_forecast.check(periods)
    if problems:
        raise RuntimeError("NWS forecast: " + "; ".join(problems))
    if active_warnings(alerts, zones):
        return []  # hold promotions while a warning is in effect
    if is_closed(today, config.get("closed", [])):
        return []
    day = next((d for d in nws_forecast.daily(periods) if d["date"] == today), None)
    if not day or not day["high"]:
        return []
    sp = special(day, menu, profile, config.get("thresholds"))
    if not sp:
        return []
    item, data = sp["item"], sp["data"]
    angle = {"rainy": "rainy-day comfort", "cold": "cold-day comfort", "warm": "warm, dry day"}[sp["kind"]]
    return [{
        "id": f"menu-weather-{today}-{slug(item['item'])}",
        "title": f"{data['day_name']} {angle}: {item['item']}",
        "template": TEMPLATE[sp["kind"]],
        "fields": sp["fields"],
        "data": data,
        "angle": (f"Today's special for a {angle}, from the National Weather Service forecast for the "
                  f"restaurant ({data['short_forecast']}, high {data['high']} {data['unit']}, "
                  f"{data['precip']}% chance of rain). Feature only this menu item at exactly its menu price. "
                  "No alcohol, no review requests, no health or dietary claims the menu does not make."),
        "card": {"kind": "post",
                 "text": f"Today: {item['item']}, {data['price_label']}\n{_pretty(today)}: "
                         f"{data['short_forecast']}, high {data['high']} {data['unit']}"},
    }]


# ------------------------------------------------------------------ two-week plan
def load_events_csv(raw: str) -> list[dict]:
    """Owner's events: date,title[,tag] (tag: game-day, ticketed, music, holiday...)."""
    rows = []
    for r in csv.DictReader(io.StringIO(raw)):
        r = {k.strip().lower(): (v or "").strip() for k, v in r.items() if k}
        if r.get("date") and r.get("title"):
            rows.append(r)
    return rows


def plan(menu: list[dict], periods: list[dict], start: str, days: int = 14,
         holidays: list[dict] | None = None, owner_events: list[dict] | None = None,
         profile: dict | None = None, thresholds: dict | None = None) -> list[dict]:
    profile = profile or {}
    first = dt.date.fromisoformat(start)
    window = [(first + dt.timedelta(days=i)).isoformat() for i in range(days)]
    forecast = {d["date"]: d for d in nws_forecast.daily(periods)}
    rows: list[dict] = []
    for date in window:
        day = forecast.get(date)
        if day and day["high"]:
            sp = special(day, menu, profile, thresholds)
            if sp:
                rows.append({"date": date, "slot": f"weather: {sp['kind']}", "item": sp["item"]["item"],
                             "price": sp["data"]["price_label"],
                             "why": f"{day['short_forecast']}, high {day['high']} {day['unit']}, "
                                    f"rain {day['precip'] or '0'}%",
                             "source": "NWS forecast + menu"})
        elif date > max(forecast or [start]):
            rows.append({"date": date, "slot": "weather slot", "item": "", "price": "",
                         "why": "beyond the 7-day forecast: decided on the day", "source": "NWS forecast"})
    for m in menu:
        back = m.get("back_on", "")
        if m["available"] in ("86", "no") and back:
            eve = (dt.date.fromisoformat(back) - dt.timedelta(days=1)).isoformat()
            if eve in window:
                rows.append({"date": eve, "slot": "back tomorrow", "item": m["item"],
                             "price": price_label(m["price"]), "why": f"86'd, back on {back} (menu back_on)",
                             "source": "menu"})
    seasonal = sorted((m for m in menu_feed.by_tag(menu, "seasonal") if not set(m["tags"]) & NEVER_AUTO),
                      key=lambda m: m["item"])
    for i, date in enumerate(window[::7]):
        if seasonal:
            m = seasonal[i % len(seasonal)]
            rows.append({"date": date, "slot": "seasonal spotlight", "item": m["item"],
                         "price": price_label(m["price"]), "why": "menu tag: seasonal", "source": "menu"})
    for h in holidays or []:
        if h["date"] in window and h.get("global", True):
            rows.append({"date": h["date"], "slot": "holiday", "item": "", "price": "",
                         "why": f"{h['name']}: hours, closures, holiday menu", "source": "US holidays"})
    game = sorted((m for m in menu_feed.by_tag(menu, "game-day") if not set(m["tags"]) & NEVER_AUTO),
                  key=lambda m: m["item"])
    for e in owner_events or []:
        if e["date"] not in window:
            continue
        tag = e.get("tag", "")
        item = game[0] if tag == "game-day" and game else None
        rows.append({"date": e["date"], "slot": f"event: {tag or 'owner'}", "item": item["item"] if item else "",
                     "price": price_label(item["price"]) if item else "",
                     "why": e["title"] + (" (ticketed: all-in price)" if tag == "ticketed" else ""),
                     "source": "owner's events"})
    order = {"holiday": 0, "event": 1, "weather": 2, "back": 3, "seasonal": 4}
    rows.sort(key=lambda r: (r["date"], order.get(r["slot"].split(":")[0].split(" ")[0], 9)))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", action="store_true", required=True)
    ap.add_argument("--menu", type=Path, required=True)
    ap.add_argument("--forecast", type=Path, help="saved NWS forecast JSON (else --lat/--lon fetch it)")
    ap.add_argument("--lat")
    ap.add_argument("--lon")
    ap.add_argument("--holidays", type=Path)
    ap.add_argument("--events", type=Path, help="CSV: date,title,tag")
    ap.add_argument("--start", default=dt.date.today().isoformat())
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--patio", default="")
    args = ap.parse_args()
    menu = menu_feed.parse(args.menu.read_bytes())
    raw = args.forecast.read_bytes() if args.forecast else nws_forecast.fetch(args.lat, args.lon)
    hol = holidays_feed.parse(args.holidays.read_bytes()) if args.holidays else []
    evs = load_events_csv(args.events.read_text(encoding="utf-8")) if args.events else []
    rows = plan(menu, nws_forecast.parse(raw), args.start, args.days, hol, evs, {"patio": args.patio})
    print(json.dumps({"forecast_updated": nws_forecast.updated(raw), "rows": rows}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
