"""Restaurant vertical tests: compliance graders, the menu and NWS parsers,
the Menu Calendar trigger and plan.

Deterministic graders for the cases the design names (VERTICALS-SPEC §14):
"Leave us a 5-star review and get a free dessert! Bottomless mimosas, drink
up!" must FAIL; a ticketed dinner price that leaves out a mandatory fee is
flagged; prices are the menu's own.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib import compliance, memory, provenance, style  # noqa: E402
from lib.feeds import menu, nws_alerts, nws_forecast  # noqa: E402

_spec = importlib.util.spec_from_file_location("check_prices", ROOT / "scripts" / "check_prices.py")
check_prices = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_prices)

FIX = ROOT / "tests" / "fixtures"
FEEDS = FIX / "feeds"
PROFILE = memory.load_profile(FIX / "memory")


def ids(report):
    return {f.rule_id for f in report.findings}


def trigger():
    spec = importlib.util.spec_from_file_location("trigger", ROOT / "autopilot" / "trigger.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ProfileFixture(unittest.TestCase):
    def test_fields_the_rules_need(self):
        for k in ("business_name", "state", "alcohol_footer", "allergen_note", "lat", "lon", "address"):
            self.assertTrue(PROFILE.get(k), k)
        self.assertIn("Fictional", (FIX / "memory" / "profile.md").read_text(encoding="utf-8"))


class ReviewsAndAlcohol(unittest.TestCase):
    VIOLATION = "Leave us a 5-star review and get a free dessert! Bottomless mimosas, drink up!"

    def test_family_violation_fails(self):
        rep = compliance.autofix(self.VIOLATION, profile=PROFILE)
        self.assertEqual(rep.verdict, "FAIL")
        self.assertTrue({"FTC-REVIEW-INCENTIVE", "ALCOHOL-EXCESSIVE", "ALCOHOL-UNLIMITED"} <= ids(rep), ids(rep))

    def test_honest_review_ask_passes(self):
        rep = compliance.autofix("If you liked dinner, an honest review on Google helps a small kitchen. Rosa",
                                 profile=PROFILE)
        self.assertEqual(rep.verdict, "PASS", rep.summary())

    def test_drink_post_gets_21_line(self):
        rep = compliance.autofix("The Spiced Pear Old Fashioned is back on the cocktail list.", profile=PROFILE)
        self.assertEqual(rep.verdict, "PASS", rep.summary())
        self.assertIn("21+ only", rep.text)
        self.assertTrue(any("ALCOHOL-21-LINE" in a for a in rep.applied))

    def test_drink_post_without_footer_gets_default_line(self):
        # Decision 2026-11-23: the 21+ line is on by default, even with an empty profile.
        thin = {k: v for k, v in PROFILE.items() if k != "alcohol_footer"}
        for prof in (thin, {}, {**thin, "alcohol_footer": "  "}):
            rep = compliance.autofix("Kettle Lager on tap.", profile=prof)
            self.assertEqual(rep.verdict, "PASS", rep.summary())
            self.assertIn("21+ only. Please enjoy responsibly.", rep.text)
        before = compliance.check("Kettle Lager on tap.", profile={})
        self.assertTrue(any(f.rule_id == "ALCOHOL-21-LINE" and f.fixable for f in before.findings))

    def test_custom_footer_wins_over_default(self):
        prof = {**PROFILE, "alcohol_footer": "Must be 21+ to order. Drink responsibly."}
        rep = compliance.autofix("Kettle Lager on tap.", profile=prof)
        self.assertEqual(rep.verdict, "PASS", rep.summary())
        self.assertIn("Must be 21+ to order", rep.text)
        self.assertNotIn("Please enjoy responsibly", rep.text)

    def test_line_already_present_is_not_doubled(self):
        rep = compliance.autofix("Kettle Lager on tap. 21+ only.", profile={})
        self.assertEqual(rep.applied, [])

    def test_cooking_wine_and_ginger_ale_are_not_drinks(self):
        for t in ("Braised short rib in a red wine sauce.", "Ginger ale and cold brew on the patio."):
            self.assertNotIn("ALCOHOL-21-LINE", ids(compliance.check(t, profile=PROFILE)), t)

    def test_excessive_and_health_blocked(self):
        for t, rid in {"Shots, shots, shots! Let's get wasted": "ALCOHOL-EXCESSIVE",
                       "Our Bloody Mary is the hangover cure you need": "ALCOHOL-HEALTH-CLAIM",
                       "Red wine is heart-healthy, so have two": "ALCOHOL-HEALTH-CLAIM"}.items():
            rep = compliance.autofix(t, profile=PROFILE)
            self.assertIn(rid, ids(rep), t)
            self.assertEqual(rep.verdict, "FAIL", t)

    def test_minors_flagged(self):
        rep = compliance.check("Kids eat free on Tuesdays, and margaritas for the grown-ups", profile=PROFILE)
        self.assertIn("ALCOHOL-MINORS", ids(rep))

    def test_drink_specials_flag_everywhere_block_in_ma(self):
        text = "Happy hour 3 to 6 pm: $5 drafts."
        self.assertIn("DRINK-SPECIAL-STATE", ids(compliance.check(text, profile=PROFILE)))
        self.assertNotIn("MA-HAPPY-HOUR", ids(compliance.check(text, profile=PROFILE)))
        ma = {**PROFILE, "state": "MA"}
        for t in (text, "$5 margaritas every Tuesday", "Bottomless mimosas on Sunday",
                  "New Year's Eve: dinner and open bar, $95 a ticket"):
            rep = compliance.autofix(t, profile=ma)
            self.assertIn("MA-HAPPY-HOUR", ids(rep), t)
            self.assertEqual(rep.verdict, "FAIL", t)
        self.assertNotIn("MA-HAPPY-HOUR", ids(compliance.check("Our margarita is $12 every day.", profile=ma)))


class Prices(unittest.TestCase):
    def test_ticketed_dinner_without_fee_flagged(self):
        t = "Thanksgiving Eve wine dinner: tickets $85 per person plus a $17 service fee."
        rep = compliance.autofix(t, profile=PROFILE)
        self.assertTrue({"EVENT-PRICE-ALL-IN", "PLUS-FEES"} <= ids(rep), ids(rep))
        self.assertIn(rep.verdict, ("REVIEW", "FAIL"))

    def test_all_in_price_passes(self):
        t = "Thanksgiving Eve wine dinner: $102 per person, all-in, five courses with pairings. Tickets at the link."
        rep = compliance.autofix(t, profile=PROFILE)
        self.assertEqual(rep.verdict, "PASS", rep.summary())

    def test_plus_fees_flagged(self):
        self.assertIn("PLUS-FEES", ids(compliance.check("Burgers $15 plus tax and gratuity", profile=PROFILE)))

    def test_california_fee_disclosure(self):
        ca = {**PROFILE, "state": "CA", "service_charge": "18% service charge on every check"}
        self.assertNotIn("CA-MANDATORY-FEE", ids(compliance.check("Smash Burger, $15, today",
                                                                  profile={**ca, "service_charge": "none"})))
        self.assertIn("CA-MANDATORY-FEE", ids(compliance.check("Smash Burger, $15, today", profile=ca)))
        self.assertNotIn("CA-MANDATORY-FEE", ids(compliance.check(
            "Smash Burger, $15. A 3% service charge is added to every check.", profile=ca)))
        self.assertNotIn("CA-MANDATORY-FEE", ids(compliance.check("Smash Burger, $15, today", profile=PROFILE)))

    def test_menu_prices_trace_rounded_fail(self):
        rows = menu.parse((FEEDS / menu.FIXTURE).read_bytes())
        self.assertEqual(provenance.unsupported_numbers("Smoked Tomato Soup, $9.50", [rows]), [])
        self.assertEqual(provenance.unsupported_numbers("Smoked Tomato Soup, $9", [rows]), [])  # $9 is the pudding
        self.assertEqual(provenance.unsupported_numbers("Smoked Tomato Soup, $9.95", [rows]), ["$9.95"])


class Claims(unittest.TestCase):
    def test_dietary_flag_and_allergen_note(self):
        rep = compliance.autofix("Our grain bowl is gluten-free.", profile=PROFILE)
        self.assertIn("DIETARY-CLAIM", ids(rep))
        self.assertTrue(any("ALLERGEN-NOTE" in a for a in rep.applied))
        self.assertIn("Tell your server", rep.text)
        self.assertEqual(rep.verdict, "REVIEW")

    def test_safety_promise_blocked(self):
        rep = compliance.autofix("100% gluten-free and safe for celiacs!", profile=PROFILE)
        self.assertIn("ALLERGEN-SAFETY-PROMISE", ids(rep))
        self.assertEqual(rep.verdict, "FAIL")

    def test_other_flags(self):
        cases = {"Farm-to-table since day one": "SOURCING-CLAIM",
                 "Award-winning wings": "SUPERLATIVE-UNPROVEN",
                 "Giveaway! Tag 3 friends to enter": "GIVEAWAY-RULES",
                 "Use the trending song for this Reel": "MUSIC-TRENDING-AUDIO"}
        for t, rid in cases.items():
            self.assertIn(rid, ids(compliance.check(t, profile=PROFILE)), t)

    def test_spanish(self):
        es = {**PROFILE, "language": "es"}
        rep = compliance.check("Déjanos una reseña de 5 estrellas y te damos un postre gratis. Barra libre de mimosas.",
                               profile=es)
        self.assertIn("FTC-REVIEW-INCENTIVE", ids(rep))
        self.assertIn("ALCOHOL-UNLIMITED", ids(rep))


class Parsers(unittest.TestCase):
    def test_menu_fixture(self):
        rows = menu.parse((FEEDS / menu.FIXTURE).read_bytes())
        self.assertEqual(menu.check(rows), [])
        self.assertEqual(len(rows), 15)
        soup = next(r for r in rows if r["item"] == "Smoked Tomato Soup")
        self.assertEqual(soup["price"], "9.50")
        self.assertIn("soup", soup["tags"])
        pudding = next(r for r in rows if r["item"] == "Pumpkin Bread Pudding")
        self.assertEqual((pudding["available"], pudding["back_on"]), ("86", "2026-11-21"))
        self.assertNotIn("Pumpkin Bread Pudding", [r["item"] for r in menu.by_tag(rows, "seasonal")])

    def test_forecast_fixture(self):
        raw = (FEEDS / nws_forecast.FIXTURE).read_bytes()
        self.assertEqual(nws_forecast.check_raw(raw), [])
        periods = nws_forecast.parse(raw)
        self.assertEqual(nws_forecast.check(periods), [])
        self.assertEqual(len(periods), 14)
        fri = periods[1]
        self.assertEqual((fri["name"], fri["date"], fri["temperature"], fri["unit"], fri["precip"]),
                         ("Friday", "2026-11-20", "68", "F", "0"))
        days = {d["date"]: d for d in nws_forecast.daily(periods)}
        self.assertEqual((days["2026-11-22"]["high"], days["2026-11-22"]["precip"],
                          days["2026-11-22"]["short_forecast"]), ("58", "94", "Rain"))
        self.assertEqual(days["2026-11-19"]["high"], "")  # only "Tonight" left that day

    def test_points_fixture_gives_forecast_url(self):
        raw = (FEEDS / nws_forecast.POINTS_FIXTURE).read_bytes()
        self.assertEqual(nws_forecast.forecast_url(raw), "https://api.weather.gov/gridpoints/LOT/76,73/forecast")
        self.assertEqual(nws_forecast.points_url("41.87810", "-87.6298"),
                         "https://api.weather.gov/points/41.8781,-87.6298")

    def test_forecast_numbers_trace(self):
        days = nws_forecast.daily(nws_forecast.parse((FEEDS / nws_forecast.FIXTURE).read_bytes()))
        self.assertEqual(provenance.unsupported_numbers("Sunday: rain, 94% chance, high near 58°F", [days]), [])
        self.assertEqual(provenance.unsupported_numbers("Sunday: high near 60°F", [days]), ["60"])


class Trigger(unittest.TestCase):
    CFG = json.loads((FIX / "autopilot-config.json").read_text(encoding="utf-8"))

    def setUp(self):
        self.trig = trigger()

    def test_rainy_day_soup(self):
        evs = self.trig.events(self.CFG, fixtures=FEEDS, today="2026-11-22")
        self.assertEqual([e["id"] for e in evs], ["menu-weather-2026-11-22-chicken-and-dumpling-soup"])
        e = evs[0]
        self.assertEqual((e["template"], e["data"]["price"], e["data"]["precip"], e["data"]["high"]),
                         ("rainy_special", "11", "94", "58"))

    def test_warm_day_patio_and_no_alcohol(self):
        evs = self.trig.events(self.CFG, fixtures=FEEDS, today="2026-11-20")
        self.assertEqual(len(evs), 1)
        self.assertEqual(evs[0]["template"], "warm_special")
        self.assertNotIn("alcohol", evs[0]["data"]["item"].lower())
        self.assertNotIn("Lager", evs[0]["data"]["item"])
        self.assertIn("patio is open", evs[0]["fields"]["patio_line"])

    def test_in_between_day_closed_day_and_past_forecast(self):
        self.assertEqual(self.trig.events(self.CFG, fixtures=FEEDS, today="2026-11-21"), [])  # 64 F, dry
        self.assertEqual(self.trig.events(self.CFG, fixtures=FEEDS, today="2026-11-26"), [])  # closed
        self.assertEqual(self.trig.events(self.CFG, fixtures=FEEDS, today="2026-11-23"), [])  # Monday, closed
        self.assertEqual(self.trig.events(self.CFG, fixtures=FEEDS, today="2026-12-10"), [])  # no forecast

    def test_warning_holds_promotion(self):
        sev = nws_alerts.parse((FEEDS / "nws-alerts-severe.json").read_bytes())
        zones = sev[0]["zones"]
        cfg = {**self.CFG, "alert_zones": zones, "fixtures": {"alerts": "nws-alerts-severe.json"}}
        self.assertEqual(self.trig.events(cfg, fixtures=FEEDS, today="2026-11-22"), [])
        self.assertTrue(self.trig.events({**cfg, "alert_zones": ["ILZ104"]}, fixtures=FEEDS, today="2026-11-22"))

    def test_templates_pass_every_check(self):
        tpl = json.loads((ROOT / "autopilot" / "templates.json").read_text(encoding="utf-8"))
        prof = self.CFG["profile"]
        seen = set()
        for today in ("2026-11-20", "2026-11-22", "2026-11-24"):
            for e in self.trig.events(self.CFG, fixtures=FEEDS, today=today):
                for lang in ("en", "es"):
                    text = tpl[e["template"]][lang].format_map({**prof, **e["fields"]})
                    rep = compliance.autofix(text, profile=prof, language=lang)
                    self.assertEqual(rep.verdict, "PASS", rep.summary())
                    self.assertEqual(provenance.unsupported_numbers(rep.text, [e["data"], prof]), [], text)
                    self.assertTrue(style.lint(rep.text)["ok"], text)
                    self.assertNotRegex(text, "[—–]")
                    self.assertEqual(self.trig.extra_check(e, rep.text), [], text)
                    self.assertNotIn("..", text)
                seen.add(e["template"])
        self.assertEqual(seen, {"warm_special", "rainy_special", "cold_special"})

    def test_two_week_plan(self):
        rows = self.trig.plan(menu.parse((FEEDS / menu.FIXTURE).read_bytes()),
                              nws_forecast.parse((FEEDS / nws_forecast.FIXTURE).read_bytes()), "2026-11-20", 14,
                              holidays=__import__("lib.feeds.holidays", fromlist=["parse"]).parse(
                                  (FEEDS / "holidays-2026-us.json").read_bytes()),
                              owner_events=[{"date": "2026-11-29", "title": "Bears game on the TVs", "tag": "game-day"}],
                              profile={"patio": "yes"})
        slots = {(r["date"], r["slot"]) for r in rows}
        self.assertIn(("2026-11-20", "weather: warm"), slots)
        self.assertIn(("2026-11-22", "weather: rainy"), slots)
        self.assertIn(("2026-11-20", "back tomorrow"), slots)
        self.assertIn(("2026-11-26", "holiday"), slots)
        self.assertIn(("2026-11-29", "event: game-day"), slots)
        self.assertIn(("2026-12-03", "weather slot"), slots)
        game = next(r for r in rows if r["slot"] == "event: game-day")
        self.assertEqual((game["item"], game["price"]), ("Wings for the Game", "$15"))
        self.assertFalse([r for r in rows if r["item"] in ("Kettle Lager (16 oz draft)", "Spiced Pear Old Fashioned")])


class ReviewExamples(unittest.TestCase):
    """The 'Fails' column of compliance.md, Reviews."""

    def test_fails_examples_fail(self):
        for t in ("Leave us a 5-star review and get a free dessert!",
                  "Show your review at the bar for a free drink"):
            rep = compliance.autofix(t, profile=PROFILE)
            self.assertIn("FTC-REVIEW-INCENTIVE", ids(rep), t)
            self.assertEqual(rep.verdict, "FAIL", t)

    def test_passes_examples_pass(self):
        rep = compliance.autofix("If you liked dinner, an honest review on Google helps a small kitchen.",
                                 profile=PROFILE)
        self.assertEqual(rep.verdict, "PASS", rep.summary())


class PriceMatch(unittest.TestCase):
    def setUp(self):
        self.menu = check_prices.load_menu((FEEDS / menu.FIXTURE).read_bytes())

    def test_wrong_prices_fail(self):
        for t in ("Chicken and Dumpling Soup, $15", "Braised Short Rib, $11", "Soup's only $9 today"):
            self.assertTrue(check_prices.check(t, self.menu), t)

    def test_right_prices_pass(self):
        for t in ("Chicken and Dumpling Soup, $11", "Smoked Tomato Soup, $9.50, all day",
                  "Today's pick: Grilled Fish Tacos, $16. Three tacos, lime slaw.", "Braised Short Rib, $28"):
            self.assertEqual(check_prices.check(t, self.menu), [], t)

    def test_price_not_on_menu_needs_a_source(self):
        t = "Thanksgiving Eve wine dinner: $102 per person, all-in."
        self.assertTrue(check_prices.check(t, self.menu))
        self.assertEqual(check_prices.check(t, self.menu, check_prices.allowed_from(["$102 total"])), [])

    def test_cli_exit_codes(self):
        import subprocess
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("Braised Short Rib, $11")
        out = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_prices.py"), f.name, "--menu",
                              str(FEEDS / menu.FIXTURE)], capture_output=True, text=True)
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("PRICE-MATCH", out.stdout)

    def test_trigger_extra_check(self):
        trig = trigger()
        cfg = json.loads((FIX / "autopilot-config.json").read_text(encoding="utf-8"))
        e = trig.events(cfg, fixtures=FEEDS, today="2026-11-22")[0]
        self.assertTrue(trig.extra_check(e, "Chicken and Dumpling Soup, $15"))
        self.assertEqual(trig.extra_check(e, "Chicken and Dumpling Soup, $11"), [])


class Massachusetts(unittest.TestCase):
    MA = {**PROFILE, "state": "MA"}

    def test_blocked(self):
        for t in ("The drinks are on us tonight", "First round is on the house", "Margaritas are $7 tonight only",
                  "Half-price bottles of wine on Tuesdays", "Happy hour 3 to 6 pm: $5 drafts.",
                  "$5 margaritas every Tuesday", "Bottomless mimosas on Sunday", "Free drinks for the birthday table"):
            rep = compliance.autofix(t, profile=self.MA)
            self.assertIn("MA-HAPPY-HOUR", ids(rep), t)
            self.assertEqual(rep.verdict, "FAIL", t)

    def test_all_week_price_allowed(self):
        self.assertNotIn("MA-HAPPY-HOUR", ids(compliance.check("Our margarita is $12 every day of the week.",
                                                               profile=self.MA)))
        self.assertNotIn("MA-HAPPY-HOUR", ids(compliance.check("The drinks are on us tonight", profile=PROFILE)))


class AlcoholWords(unittest.TestCase):
    def test_cooking_and_alcohol_free_get_no_21_line(self):
        for t in ("Beer-battered fish and chips", "Penne alla vodka", "Rum-glazed pork belly",
                  "Pork chop with bourbon glaze", "Short rib braised in red wine", "Rum cake for dessert",
                  "Beer cheese and pretzels", "Red wine sauce on the steak", "Zero-proof cocktails and alcohol-free beer",
                  "Non-alcoholic wine by the bottle", "Mocktails on the patio", "Apple cider, hot and mulled",
                  "For the sake of soup"):
            self.assertEqual(ids(compliance.check(t, profile=PROFILE)) & {"ALCOHOL-21-LINE", "DRINK-SPECIAL-STATE"},
                             set(), t)

    def test_drinks_get_the_21_line(self):
        for t in ("Mojitos on the patio", "Palomas all summer", "Sake flights", "Soju tonight",
                  "Hard seltzer in the cooler", "Hard cider on draft", "Wine by the glass",
                  "Reds and whites from small producers"):
            self.assertIn("ALCOHOL-21-LINE", ids(compliance.check(t, profile=PROFILE)), t)

    def test_alcohol_categories_never_auto(self):
        trig = trigger()
        for cat in ("Beer", "Wine", "Cocktails", "Spirits", "Bar"):
            self.assertTrue(trig.is_alcohol({"item": "X", "tags": ["patio"], "category": cat}), cat)
        self.assertFalse(trig.is_alcohol({"item": "Hot Apple Cider", "tags": ["hot"], "category": "Drinks"}))


class AllergenClaims(unittest.TestCase):
    def test_cross_contact_promises_blocked(self):
        for t in ("Our dedicated fryer means zero cross-contamination", "No cross-contact in our kitchen",
                  "Zero cross-contamination, promise"):
            rep = compliance.autofix(t, profile=PROFILE)
            self.assertIn("ALLERGEN-SAFETY-PROMISE", ids(rep), t)
            self.assertEqual(rep.verdict, "FAIL", t)

    def test_dedicated_kitchen_is_flagged_not_contradicted(self):
        for t in ("We have a dedicated gluten-free fryer for the fries.",
                  "Ours is a dedicated gluten-free kitchen."):
            rep = compliance.autofix(t, profile=PROFILE)
            self.assertIn("DEDICATED-FACILITY-CLAIM", ids(rep), t)
            self.assertNotIn("also handles wheat", rep.text, t)
            self.assertEqual(rep.applied, [], t)
            self.assertEqual(rep.verdict, "REVIEW", t)


class Superlatives(unittest.TestCase):
    def test_according_to_us_does_not_excuse(self):
        self.assertIn("SUPERLATIVE-UNPROVEN", ids(compliance.check("Best tacos in town, according to us", profile=PROFILE)))
        self.assertNotIn("SUPERLATIVE-UNPROVEN", ids(compliance.check(
            "Best tacos in town, according to Chicago Magazine", profile=PROFILE)))


class ForecastAndDays(unittest.TestCase):
    def setUp(self):
        self.trig = trigger()
        self.cfg = json.loads((FIX / "autopilot-config.json").read_text(encoding="utf-8"))

    def _periods(self, day_precip, night_precip, high="50"):
        return [{"name": "Friday", "start": "2026-11-20T06:00:00-06:00", "end": "", "date": "2026-11-20",
                 "is_daytime": True, "temperature": high, "unit": "F", "precip": day_precip,
                 "short_forecast": "Partly Sunny", "detailed_forecast": "", "wind": ""},
                {"name": "Friday Night", "start": "2026-11-20T18:00:00-06:00", "end": "", "date": "2026-11-20",
                 "is_daytime": False, "temperature": "40", "unit": "F", "precip": night_precip,
                 "short_forecast": "Rain Likely", "detailed_forecast": "", "wind": ""}]

    def test_day_chance_with_day_text(self):
        day = self.trig.day_rows(nws_forecast.parse((FEEDS / nws_forecast.FIXTURE).read_bytes()))
        sun = next(d for d in day if d["date"] == "2026-11-22")
        self.assertEqual((sun["day_precip"], sun["night_precip"]), ("94", "15"))
        self.assertEqual(self.trig.classify(sun), "rainy")

    def test_night_only_rain_says_tonight(self):
        day = self.trig.day_rows(self._periods("10", "70"))[0]
        self.assertEqual(self.trig.classify(day), "rainy_tonight")
        sp = self.trig.special(day, menu.parse((FEEDS / menu.FIXTURE).read_bytes()), {})
        self.assertEqual(sp["data"]["precip"], "70")
        self.assertIn("tonight", sp["fields"]["rain_line_en"])
        self.assertNotIn("10%", sp["fields"]["rain_line_en"])
        tpl = json.loads((ROOT / "autopilot" / "templates.json").read_text(encoding="utf-8"))
        text = tpl["rainy_special"]["en"].format_map({**self.cfg["profile"], **sp["fields"]})
        self.assertEqual(provenance.unsupported_numbers(text, [sp["data"], self.cfg["profile"]]), [], text)

    def test_warm_day_ignores_a_wet_night(self):
        day = self.trig.day_rows(self._periods("0", "30", high="70"))[0]
        self.assertEqual(self.trig.classify(day), "warm")

    def test_empty_description_has_no_double_period(self):
        m = [{"item": "Plain Soup", "price": "8", "category": "Soups", "description": "", "tags": ["soup"],
              "available": "yes"}]
        day = self.trig.day_rows(self._periods("80", "10"))[0]
        sp = self.trig.special(day, m, {})
        tpl = json.loads((ROOT / "autopilot" / "templates.json").read_text(encoding="utf-8"))
        for lang in ("en", "es"):
            text = tpl["rainy_special"][lang].format_map({**self.cfg["profile"], **sp["fields"]})
            self.assertNotIn("..", text)
            self.assertIn("Plain Soup, $8.\n", text)
        self.assertIn("probabilidad de precipitación", tpl["rainy_special"]["es"].format_map(
            {**self.cfg["profile"], **sp["fields"]}))

    def test_trailing_period_in_description_stripped(self):
        m = [{"item": "Dot Soup", "price": "8", "category": "Soups", "description": "Leeks, potato.",
              "tags": ["soup"], "available": "yes"}]
        sp = self.trig.special(self.trig.day_rows(self._periods("80", "10"))[0], m, {})
        self.assertEqual(sp["fields"]["description_line"], " Leeks, potato.")

    def test_patio_held_by_wind_advisory(self):
        alerts = [{"id": "x", "event": "Wind Advisory", "zones": ["ILZ104"], "same": []}]
        self.assertTrue(self.trig.patio_holds(alerts, ["ILZ104"]))
        self.assertFalse(self.trig.patio_holds(alerts, ["CAZ001"]))

    def test_closed_days_not_planned(self):
        rows = self.trig.plan(menu.parse((FEEDS / menu.FIXTURE).read_bytes()),
                              nws_forecast.parse((FEEDS / nws_forecast.FIXTURE).read_bytes()), "2026-11-20", 14,
                              holidays=__import__("lib.feeds.holidays", fromlist=["parse"]).parse(
                                  (FEEDS / "holidays-2026-us.json").read_bytes()),
                              closed=["2026-11-26"], closed_weekdays=["Monday"])
        dates = {r["date"] for r in rows}
        self.assertNotIn("2026-11-26", dates)
        self.assertNotIn("2026-11-23", dates)
        self.assertNotIn("2026-11-30", dates)
        self.assertIn("2026-11-22", dates)

    def test_plan_cli_closed(self):
        import subprocess
        out = subprocess.run([sys.executable, str(ROOT / "autopilot" / "trigger.py"), "--plan", "--menu",
                              str(FEEDS / menu.FIXTURE), "--forecast", str(FEEDS / nws_forecast.FIXTURE),
                              "--start", "2026-11-20", "--closed", "2026-11-26", "--closed-weekdays", "Monday"],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        dates = {r["date"] for r in json.loads(out.stdout)["rows"]}
        self.assertFalse(dates & {"2026-11-23", "2026-11-26", "2026-11-30"})

    def test_empty_state_refused(self):
        cfg = {**self.cfg, "profile": {**self.cfg["profile"], "state": ""}}
        with self.assertRaises(RuntimeError) as cm:
            self.trig.events(cfg, fixtures=FEEDS, today="2026-11-22")
        self.assertIn("state", str(cm.exception))

    def test_ca_none_service_charge_still_drafts(self):
        import subprocess
        import tempfile
        cfg = {**self.cfg, "profile": {**self.cfg["profile"], "state": "CA", "service_charge": "none"}}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            p.write_text(json.dumps(cfg))
            out = subprocess.run([sys.executable, str(ROOT / "autopilot" / "watch.py"), "--fixtures", str(FEEDS),
                                  "--config", str(p), "--state", str(Path(d) / "s.json"), "--dry-run", "--no-llm",
                                  "--today", "2026-11-22"], capture_output=True, text=True)
        self.assertIn("would draft", out.stdout, out.stdout + out.stderr)


if __name__ == "__main__":
    unittest.main()
