# Restaurant Social Media Skills for Claude and Codex

<p align="center">
  <img src="https://img.shields.io/github/v/release/sergebulaev/restaurant-social-media-skills?color=B45309&label=release" alt="Latest release">
  <img src="https://img.shields.io/badge/Claude_Code-Compatible-D97757?logo=anthropic&logoColor=white" alt="Claude Code Compatible">
  <img src="https://img.shields.io/badge/Codex-Compatible-111827" alt="Codex Compatible">
  <img src="https://img.shields.io/badge/Claude-Skills-8A63D2" alt="Claude Skills">
  <img src="https://img.shields.io/badge/License-MIT-22C55E.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/PRs-welcome-F59E0B.svg" alt="PRs Welcome">
</p>

**Claude skills for restaurant social media.** Three skills for restaurant
owners, chefs and managers: a **monthly content calendar**, a **post writer
that checks the rules restaurants trip on** (no free dessert for a review,
all-in prices for ticketed dinners, 21+ drink posts with no "drink up",
honest gluten-free and allergen claims), and the **Menu Calendar**: it reads
your menu CSV and the National Weather Service 7-day forecast for your
address and plans two weeks of specials: soup on the cold, rainy days, the
patio and cold drinks on the warm, dry ones, game-day specials for the games
you show, and the 86'd dish back on the day you set, with every price taken
exactly from your menu. Posts land as drafts in [Publora](https://publora.com/?utm_source=restaurant-social-media-skills&utm_medium=skill&utm_content=readme)
for Instagram, Facebook, TikTok, Threads, X and more; Google Business
Profile gets the same text to paste. Restaurant social media post ideas included: 100+ of them.


## What you can do

- "Plan the next two weeks of specials from my menu and the forecast" ->
  Sunday's 94% chance of rain becomes a soup post with the soup's exact menu
  price; Friday's sunny 68 degrees becomes a patio post; an event card for the
  game you named; drafts in Publora.
- "Check this post: Leave us a 5-star review and get a free dessert! Bottomless
  mimosas, drink up!" -> FAIL: a reward for a review is banned, "drink up"
  encourages excessive drinking; bottomless specials flagged; rewritten.
- "Write a post for our wine dinner, $85 plus a $17 service fee" -> the
  all-in $102 leads the post (FTC fees rule, no drip pricing).
- "Make an AI photo of our short rib" -> no: a picture of a dish you serve
  must be the dish; a typographic card or your own photo instead.


## The 3 skills

| Skill | What it does | Say |
|---|---|---|
| `restaurant-content-planner` | First run: a short interview about your restaurant (saved as memory). Then a month plan: dated hooks, data posts, evergreen ideas, network and format per post | "Plan my posts for next month" |
| `restaurant-post-writer` | A post per network in your voice, the FTC reviews, fees and alcohol check with every fix shown, a data card or your photo, a draft in Publora | "Write a post about our new brunch menu" |
| `restaurant-menu-calendar` | **Menu Calendar.** Your menu CSV plus the National Weather Service 7-day forecast, holidays and the events you name become a two-week calendar of specials posts: soup on the cold and rainy days, the patio and cold drinks on the warm dry ones, 86'd items back on the day you set, every price quoted exactly from your menu. | "Plan the next two weeks of specials from my menu and the forecast" |

## Start in Claude Desktop (no coding)

1. Make a folder for your restaurant's social media, for example `Social`.
2. In Claude Desktop open **Customize**, **Plugins**, **Add**, **Add
   marketplace**, **Add from a repository**, paste
   `sergebulaev/restaurant-social-media-skills` and install the plugin.
3. Optional: connect the **Publora** connector (drafts and scheduling) and
   the **Pixfaro** connector (data cards) under Customize, Connectors.
4. Start a session in your `Social` folder and say: **"Plan my posts for next month"**.

## Other ways to install

**Claude Code**

```
/plugin marketplace add sergebulaev/restaurant-social-media-skills
/plugin install restaurant-social-media-skills@restaurant-social-media-skills
```

**Codex CLI**

```bash
codex plugin marketplace add sergebulaev/restaurant-social-media-skills
codex plugin add restaurant-social-media-skills@restaurant-social-media-skills
```

**claude.ai (web)**: Customize, Plugins, Add marketplace,
`sergebulaev/restaurant-social-media-skills`.

**Any agent that reads SKILL.md (OpenClaw and others)**

```bash
npx skills add sergebulaev/restaurant-social-media-skills
```

## What it needs

| You have | What works |
|---|---|
| Nothing but Claude or Codex | memory, monthly plans, posts with the compliance check, the signature skill with data you paste; you copy the final text |
| A Publora account ([free Starter plan](https://publora.com/pricing?utm_source=restaurant-social-media-skills&utm_medium=skill&utm_content=readme): 3 accounts, 15 posts a month; Pro for more) | drafts land in Publora with the picture attached; scheduling after your yes; the autopilot |
| Optional: a Pixfaro key or connector ($1 free credit) | data cards for posts (about $0.02 each) |
| Optional: an Anthropic API key | the autopilot writes with Claude instead of templates |

Publora plans on [publora.com/pricing](https://publora.com/pricing?utm_source=restaurant-social-media-skills&utm_medium=skill&utm_content=readme) (read
2026-11-19): Starter free forever (3 social accounts, 15 posts a month, 3
scheduled at a time up to 7 days ahead, all networks except X); Pro from $5.99
per account a month.

## Rules it checks

- No reward for a review: the FTC Consumer Reviews and Testimonials Rule (16 CFR 465) bans it for positive reviews, Google's review policy for any review.
- FTC fees rule (16 CFR 464): all-in prices for ticketed events; "plus fees" flagged.
- Alcohol: 21+ line, no encouragement of excessive drinking, no health claims, nothing aimed at minors; state drink-special rules flagged (Massachusetts 204 CMR 4.03 blocked).
- Dietary and allergen claims (gluten-free, healthy, organic, nut-free) only when true, with your allergen note.
- Music in Reels and TikTok from the commercial libraries only; AI food images only as a labeled concept.


The rules are the bundle's reading of public sources, each with its source
and the date it was checked (`references/compliance.md`, verified
2026-11-19, reviewed quarterly). **Not legal advice; you are responsible
for your posts.**

## Autopilot: posts while you work

Every morning `.github/workflows/autopilot.yml` reads the National Weather
Service forecast for your restaurant, picks the day's special from your menu
(soup when it is cold or rainy, a patio dish when it is warm and dry,
nothing on an in-between day, nothing during a storm warning, never an
alcohol item) and leaves **one draft** in Publora, never a live post. Fork,
add your `menu.csv`, `autopilot/config.json` (with your lat/lon and closed
days) and the `PUBLORA_API_KEY` secret, done. Details:
`references/autopilot.md`. No model key? It writes from templates (`--no-llm`).

## Memory

Your business lives in `./restaurant-memory/` in your working folder:
profile (city, ZIPs, state, location for the forecast, whether you serve alcohol, your allergen note), voice, rules, facts,
ideas, lessons, consent. Plain markdown. Keep it private.

## Where the ideas come from

- **Your menu** (CSV export from your POS or a sheet): specials, prices, 86'd items.
- **National Weather Service** 7-day forecast and active alerts for your address (free, no key).
- **US holidays** and the restaurant year (Thanksgiving, Valentine's, Mother's Day, patio season).
- Your own: events you name (games, ticketed dinners, live music), suppliers, staff with consent.


Full list with URLs, schedules and the manual fallback: `references/sources.md`.
100+ post ideas: `references/post-ideas.md`. Year calendar: `references/calendar.md`.

<details>
<summary>For developers</summary>

- Runtime is Python standard library only. `lib/` holds the compliance lint
  (`lib/compliance.py` + `references/compliance-rules.json`), the number check
  (`lib/provenance.py`), feed parsers (`lib/feeds/`), Publora and Pixfaro
  clients, memory helpers.
- `python3 scripts/check_post.py post.txt --memory ./restaurant-memory --source data.json --fix`
- `python3 -m unittest discover -s tests` (offline), `python3 evals/run_evals.py --list`
  (behaviour evals against a fake Publora, needs the `claude` CLI).
- Part of a family of vertical social media skill bundles sharing one core;
  shared files are listed in `.vertical-core.json`.

</details>

---

MIT License.

Built by Serge Bulaev, founder of Publora.
