"""National Weather Service 7-day forecast for a point (api.weather.gov, free).

Two calls, both GeoJSON, no key (NWS asks for an identifying User-Agent,
which _http sets):

    https://api.weather.gov/points/{lat},{lon}   -> properties.forecast (a URL)
    https://api.weather.gov/gridpoints/{office}/{x},{y}/forecast
                                                 -> properties.periods (14 half-days)

Each period has name ("Friday", "Friday Night", "Thanksgiving Day"),
startTime (local, with offset), isDaytime, temperature, temperatureUnit,
shortForecast and probabilityOfPrecipitation.value (percent, may be null).

Numbers are returned as the strings the response holds ("68", "94"), so a
post can quote them exactly and the number check can trace them.
`daily()` folds the half-day periods into one row per local date (the
daytime high, the night low, the higher chance of rain), which is what a
"soup day or patio day" decision needs.
"""
from __future__ import annotations

import json

from .. import _http

POINTS = "https://api.weather.gov/points/{lat},{lon}"
FIXTURE = "nws-forecast-sample.json"
POINTS_FIXTURE = "nws-points-sample.json"
SOURCE = "National Weather Service"
HEADERS = {"Accept": "application/geo+json"}


def _coord(value) -> str:
    return f"{float(value):.4f}".rstrip("0").rstrip(".")


def points_url(lat, lon) -> str:
    return POINTS.format(lat=_coord(lat), lon=_coord(lon))


def forecast_url(points_raw: bytes) -> str:
    """The forecast URL inside a /points response."""
    url = (json.loads(points_raw).get("properties") or {}).get("forecast")
    if not url:
        raise ValueError("points response has no properties.forecast")
    return url


def fetch_points(lat, lon) -> bytes:
    return _http.get_bytes(points_url(lat, lon), headers=HEADERS)


def fetch(lat=None, lon=None, url: str = "") -> bytes:
    """The forecast response. Give `url` (cached from an earlier /points
    call) or a lat/lon pair (two requests)."""
    if not url:
        if lat is None or lon is None:
            raise ValueError("give lat and lon, or the forecast url")
        url = forecast_url(fetch_points(lat, lon))
    return _http.get_bytes(url, headers=HEADERS)


def _num(value) -> str:
    if value is None or value == "":
        return ""
    v = float(value)
    return str(int(v)) if v.is_integer() else str(v)


def parse(raw: bytes) -> list[dict]:
    props = json.loads(raw).get("properties") or {}
    out = []
    for p in props.get("periods") or []:
        start = p.get("startTime") or ""
        out.append({
            "name": p.get("name") or "",
            "start": start,
            "end": p.get("endTime") or "",
            "date": start[:10],
            "is_daytime": bool(p.get("isDaytime")),
            "temperature": _num(p.get("temperature")),
            "unit": p.get("temperatureUnit") or "",
            "precip": _num((p.get("probabilityOfPrecipitation") or {}).get("value")),
            "short_forecast": p.get("shortForecast") or "",
            "detailed_forecast": (p.get("detailedForecast") or "")[:400],
            "wind": p.get("windSpeed") or "",
        })
    return out


def updated(raw: bytes) -> str:
    props = json.loads(raw).get("properties") or {}
    return props.get("updateTime") or props.get("generatedAt") or ""


def daily(periods: list[dict]) -> list[dict]:
    """One row per local date: high (daytime period), low (night period),
    precip (the higher of the two, "" if neither had a value), the daytime
    name and short forecast (the night's when the day has already passed)."""
    days: dict[str, dict] = {}
    for p in periods:
        d = days.setdefault(p["date"], {"date": p["date"], "day_name": "", "high": "", "low": "",
                                        "unit": p["unit"], "precip": "", "short_forecast": "",
                                        "night_forecast": ""})
        if p["is_daytime"]:
            d.update(day_name=p["name"], high=p["temperature"], short_forecast=p["short_forecast"])
        else:
            d.update(low=p["temperature"], night_forecast=p["short_forecast"])
            if not d["day_name"]:
                d["day_name"] = p["name"]
        if p["precip"] and (not d["precip"] or float(p["precip"]) > float(d["precip"])):
            d["precip"] = p["precip"]
    return [days[k] for k in sorted(days)]


def check(periods: list[dict]) -> list[str]:
    problems = []
    if len(periods) < 6:
        problems.append(f"only {len(periods)} forecast periods")
    if not all(p["start"] and p["temperature"] and p["name"] for p in periods):
        problems.append("period without startTime/temperature/name")
    return problems


def check_raw(raw: bytes) -> list[str]:
    d = json.loads(raw)
    return [] if isinstance((d.get("properties") or {}).get("periods"), list) else ["no properties.periods"]
