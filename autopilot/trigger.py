"""Menu Calendar: the restaurant's menu + the NWS forecast -> specials.

Two uses, one set of rules:

1. Autopilot (autopilot/watch.py), daily. Contract:
       events(config, fixtures, today) -> list of
       {"id", "title", "template", "fields", "data", "angle", "card"}
   One event at most: today's weather special. Cold or rainy -> a soup or
   comfort dish; warm and dry -> a patio or cold dish. The id is
   `menu-weather-<date>-<item>`, so the same special is drafted once
   (dedup by date + item). No event when the day is in between, on a closed
   date or weekday, when no menu item carries a matching tag, while an NWS
   warning is in effect for the restaurant (no promotion during a storm
   warning), or, for a patio post, during a wind, air quality, heat or fog
   advisory. The autopilot never features an item tagged `alcohol` or in a
   Beer/Wine/Cocktails/Spirits/Bar category. `extra_check` fails a text whose
   prices do not belong to their dishes (scripts/check_prices.py).

2. The two-week plan (skills/restaurant-menu-calendar):
       python3 autopilot/trigger.py --plan --menu menu.csv --forecast forecast.json \
           [--holidays holidays.json] [--events events.csv] [--start YYYY-MM-DD] [--days 14] \
           [--closed 2026-11-26] [--closed-weekdays Monday]
   prints a JSON list of plan rows (date, slot, item, price, why, source).
   Days beyond the 7-day forecast get a "weather slot, decided on the day".

Every number a post may use is in `data` as the string the source holds:
the menu price ("9.50"), the forecast high ("58") and chance of rain ("94").
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.util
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

_spec = importlib.util.spec_from_file_location("check_prices", ROOT / "scripts" / "check_prices.py")
check_prices = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_prices)

THRESHOLDS = {"cold_high_max": 45, "rain_precip_min": 50, "warm_high_min": 65, "warm_precip_max": 20}
TAGS = {"rainy": ("soup", "hot", "comfort"), "cold": ("soup", "hot", "comfort"),
        "warm": ("patio", "cold", "grill")}
TEMPLATE = {"rainy": "rainy_special", "rainy_tonight": "rainy_special", "cold": "cold_special",
            "warm": "warm_special"}
NEVER_AUTO = {"alcohol"}
ALCOHOL_CATEGORIES = {"beer", "beers", "wine", "wines", "cocktail", "cocktails", "spirits", "bar", "liquor",
                      "drinks with alcohol", "hard cider", "sake", "seltzers"}
PATIO_HOLDS = {"Wind Advisory", "Air Quality Alert", "Heat Advisory", "Dense Fog Advisory"}


# ------------------------------------------------------------------ helpers
def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def price_label(price: str) -> str:
    p = price.strip()
    return p if p.startswith("$") or not p else f"${p}"


def day_rows(periods: list[dict]) -> list[dict]:
    """One row per date with the daytime and the night chance of precipitation
    kept apart (lib.feeds.nws_forecast.daily keeps only the higher one): a
    post about the day quotes the day's chance with the day's text, and a
    night-only chance is said as "tonight"."""
    rows = {d["date"]: {**d, "day_precip": "", "night_precip": ""} for d in nws_forecast.daily(periods)}
    for p in periods:
        rows[p["date"]]["day_precip" if p["is_daytime"] else "night_precip"] = p["precip"]
    return [rows[k] for k in sorted(rows)]


def _f(value: str) -> float:
    return float(value) if value not in (None, "") else 0.0


def classify(day: dict, t: dict | None = None) -> str | None:
    """'rainy', 'rainy_tonight', 'cold', 'warm' or None for one day_rows() row (degrees F)."""
    t = {**THRESHOLDS, **(t or {})}
    high = float(day["high"]) if day.get("high") else None
    if _f(day.get("day_precip")) >= t["rain_precip_min"]:
        return "rainy"
    if _f(day.get("night_precip")) >= t["rain_precip_min"]:
        return "rainy_tonight"
    if high is not None and high <= t["cold_high_max"]:
        return "cold"
    if high is not None and high >= t["warm_high_min"] and _f(day.get("day_precip")) <= t["warm_precip_max"]:
        return "warm"
    return None


def is_alcohol(m: dict) -> bool:
    return bool(set(m.get("tags", [])) & NEVER_AUTO) or m.get("category", "").strip().lower() in ALCOHOL_CATEGORIES


def pick(menu: list[dict], kind: str, date: str, exclude: set | None = None) -> dict | None:
    """A deterministic rotation: the same date always picks the same item,
    the next day moves on. Only available items, never `alcohol` ones."""
    tags = TAGS["rainy" if kind == "rainy_tonight" else kind]
    pool = [m for m in menu_feed.by_tag(menu, *tags) if not is_alcohol(m) and m["item"] not in (exclude or set())]
    if kind in ("rainy", "rainy_tonight"):  # soup first on a rainy day, when there is soup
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
    tonight = kind == "rainy_tonight"
    precip = (day["night_precip"] if tonight else day["day_precip"]) or "0"
    data = {"date": day["date"], "day_name": day["day_name"], "high": day["high"], "unit": day["unit"],
            "precip": precip, "short_forecast": day["short_forecast"],
            "night_forecast": day.get("night_forecast", ""),
            "item": item["item"], "price": item["price"], "price_label": price_label(item["price"]),
            "description": item.get("description", ""), "category": item.get("category", ""),
            "source_forecast": nws_forecast.SOURCE, "source_menu": "the restaurant's menu"}
    patio = str(profile.get("patio", "")).lower() == "yes" and kind == "warm"
    desc = item.get("description", "").strip().rstrip(".").strip()
    if tonight:
        rain_en = (f"{data['day_name']} tops out near {data['high']}°{data['unit']}, then "
                   f"{data['night_forecast'].lower()} tonight, with a {precip}% chance of precipitation after dark, "
                   "says the National Weather Service.")
        rain_es = (f"Hoy la máxima ronda los {data['high']}°{data['unit']} y esta noche: {data['night_forecast']}, "
                   f"con {precip}% de probabilidad de precipitación, según el Servicio Meteorológico Nacional.")
    else:
        rain_en = (f"{data['day_name']}'s forecast from the National Weather Service: "
                   f"{day['short_forecast'].lower()}, with a {precip}% chance of precipitation and a high near "
                   f"{data['high']}°{data['unit']}.")
        rain_es = (f"Pronóstico del Servicio Meteorológico Nacional para hoy: {day['short_forecast']}, "
                   f"{precip}% de probabilidad de precipitación y máxima de {data['high']}°{data['unit']}.")
    fields = {**data, "forecast_lc": day["short_forecast"].lower(),
              "description_lc": _lower_first(desc),
              "description_line": f" {desc}." if desc else "",
              "rain_line_en": rain_en, "rain_line_es": rain_es,
              "patio_line": " The patio is open." if patio else ""}
    return {"kind": kind, "item": item, "data": data, "fields": fields}


def is_closed(date: str, closed: list[str] | None = None, closed_weekdays: list[str] | None = None) -> bool:
    """`closed`: ISO dates ("2026-11-26", weekday names also accepted);
    `closed_weekdays`: ["Monday"]."""
    weekday = dt.date.fromisoformat(date).strftime("%A").lower()
    days = [c.strip().lower() for c in (closed or []) + (closed_weekdays or [])]
    return date in days or weekday in days


def patio_holds(alerts: list[dict], zones: list[str] | None = None) -> list[dict]:
    """Advisories that make a patio post wrong (wind, smoke, heat, fog)."""
    return [a for a in alerts if a.get("event") in PATIO_HOLDS
            and (zones is None or set(zones) & set(a.get("zones", []) + a.get("same", [])))]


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
    if not str(profile.get("state", "")).strip():
        raise RuntimeError("profile.state is empty in autopilot/config.json: set your two-letter state "
                           "(drink, fee and allergen rules depend on it)")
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
    if is_closed(today, config.get("closed", []), config.get("closed_weekdays", [])):
        return []
    day = next((d for d in day_rows(periods) if d["date"] == today), None)
    if not day or not day["high"]:
        return []
    sp = special(day, menu, profile, config.get("thresholds"))
    if not sp:
        return []
    if sp["kind"] == "warm" and patio_holds(alerts, zones):
        return []  # no patio post during a wind, smoke, heat or fog advisory
    item, data = sp["item"], sp["data"]
    angle = {"rainy": "rainy-day comfort", "rainy_tonight": "rainy-evening comfort", "cold": "cold-day comfort",
             "warm": "warm, dry day"}[sp["kind"]]
    return [{
        "id": f"menu-weather-{today}-{slug(item['item'])}",
        "title": f"{data['day_name']} {angle}: {item['item']}",
        "template": TEMPLATE[sp["kind"]],
        "fields": sp["fields"],
        "data": data,
        "menu": menu,
        "angle": (f"Today's special for a {angle}, from the National Weather Service forecast for the "
                  f"restaurant ({data['short_forecast']}, high {data['high']} {data['unit']}, "
                  f"{data['precip']}% chance of precipitation"
                  f"{' tonight' if sp['kind'] == 'rainy_tonight' else ''}). Feature only this menu item at exactly its menu price. "
                  "No alcohol, no review requests, no health or dietary claims the menu does not make."),
        "card": {"kind": "post",
                 "text": f"Today: {item['item']}, {data['price_label']}\n{_pretty(today)}: "
                         f"{data['short_forecast']}, high {data['high']} {data['unit']}"},
    }]


def extra_check(event: dict, text: str) -> list[str]:
    """watch.py hook: every price in the text is its own dish's menu price."""
    menu = [{"item": m["item"], "price": m["price"], "value": check_prices.money(m["price"])}
            for m in event.get("menu", []) if m.get("price")]
    return [f"PRICE-MATCH: {p}" for p in check_prices.check(text, menu)] if menu else []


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
         profile: dict | None = None, thresholds: dict | None = None, closed: list[str] | None = None,
         closed_weekdays: list[str] | None = None) -> list[dict]:
    """Closed dates and weekdays get no row at all."""
    profile = profile or {}
    first = dt.date.fromisoformat(start)
    window = [(first + dt.timedelta(days=i)).isoformat() for i in range(days)]
    forecast = {d["date"]: d for d in day_rows(periods)}
    rows: list[dict] = []
    for date in window:
        day = forecast.get(date)
        if day and day["high"]:
            sp = special(day, menu, profile, thresholds)
            if sp:
                rows.append({"date": date, "slot": f"weather: {sp['kind']}", "item": sp["item"]["item"],
                             "price": sp["data"]["price_label"],
                             "why": f"{day['short_forecast']}, high {day['high']} {day['unit']}, "
                                    f"precipitation {sp['data']['precip']}%"
                                    + (" tonight" if sp["kind"] == "rainy_tonight" else ""),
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
    seasonal = sorted((m for m in menu_feed.by_tag(menu, "seasonal") if not is_alcohol(m)),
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
    game = sorted((m for m in menu_feed.by_tag(menu, "game-day") if not is_alcohol(m)),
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
    rows = [r for r in rows if not is_closed(r["date"], closed, closed_weekdays)]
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
    ap.add_argument("--closed", action="append", default=[], help="closed date YYYY-MM-DD (repeat)")
    ap.add_argument("--closed-weekdays", action="append", default=[], help="e.g. Monday (repeat)")
    args = ap.parse_args()
    menu = menu_feed.parse(args.menu.read_bytes())
    raw = args.forecast.read_bytes() if args.forecast else nws_forecast.fetch(args.lat, args.lon)
    hol = holidays_feed.parse(args.holidays.read_bytes()) if args.holidays else []
    evs = load_events_csv(args.events.read_text(encoding="utf-8")) if args.events else []
    rows = plan(menu, nws_forecast.parse(raw), args.start, args.days, hol, evs, {"patio": args.patio},
                closed=args.closed, closed_weekdays=args.closed_weekdays)
    print(json.dumps({"forecast_updated": nws_forecast.updated(raw), "rows": rows}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
