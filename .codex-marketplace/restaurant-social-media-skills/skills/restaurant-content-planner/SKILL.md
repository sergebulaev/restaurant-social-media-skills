---
name: restaurant-content-planner
description: "Monthly social media content calendar for a restaurant, cafe or bar: first-run interview (menu file, location, alcohol, networks, voice) saved as memory, then a month of posts from the menu, holidays, local events you name, seasonal produce and 100+ post ideas, with network, format and the rule each post needs. Use for: what should I post this month, restaurant content plan. Not for one post (use restaurant-post-writer) or weather specials (use restaurant-menu-calendar)."
license: MIT
---

# Restaurant Social Media Skills: content planner

A month of posts for one restaurant: what to post, when, on which
network, in which format, and where each idea comes from. The first run is a
short interview that fills the business memory; every later run plans from it.

## When to use

- "content calendar for my restaurant", "what should I post this month",
  "plan December", "social media plan for a restaurant owner".
- First time with this bundle: it runs the interview first.
- Not for writing a single post (use `restaurant-post-writer`), and not for the
  data-triggered post of the day (use `restaurant-menu-calendar`).

## Memory

Memory is the first of these folders that exists: (1) `./restaurant-memory/` in
the current working folder; (2) `memory/` inside this bundle, only when it is a
git clone (`.git` next to it); (3) the plugin setting `memory_dir`, which reads
`${user_config.memory_dir}` here, or the `RESTAURANT_MEMORY_DIR` environment variable,
skipped when empty, still a literal `${...}`, or not an absolute path; (4)
`${CLAUDE_PLUGIN_DATA}/memory`, skipped when literal; (5) no disk: chat mode,
one file in the project, handed back when it changes. Never write under the
plugin's own folder. If nothing exists, offer to create `./restaurant-memory/`
from `memory.example/`. Start every task by printing `memory: <absolute path>`.
Full rules: `../../references/memory.md`.

## Input

- The month (default: next month) and the networks (default: `profile.md`).
- How many posts a week (default: the cadence table below).
- Anything already booked: events, launches, closures, promotions.
- The menu CSV (`menu_file` in the profile) and the events the owner names
  (games shown, ticketed dinners, live music). The planner never invents an
  event: game-day posts only for games the owner said they show.

## Output

1. One line: `memory: <path>`.
2. A table, one row per post: date (local), network(s), pillar, idea, source
   (feed, calendar date, or the owner's own news), format, card kind or photo.
3. Under it, the three posts that matter most this month, with a first line.
4. The month file `restaurant-memory/plan-YYYY-MM.md` (same table) and new
   ideas appended to `ideas.md` as `proposed`.
5. One closing line: `learned: ...`.

## Steps

1. **Memory.** Resolve the folder and print it. If `profile.md` is still the
   template, run the interview (below) and stop after writing the answers,
   unless the owner also asked for the plan in the same message.
2. **Rules and lessons.** Read `rules.md`, `lessons.md` (candidates are soft
   preferences, promoted rules are hard), `ideas.md` (do not repeat a
   `declined` idea; do not reuse an idea `used` in the last 90 days).
3. **Dated hooks.** From `../../references/calendar.md`, take the month's
   dates that fit this business (state and audience from the profile).
4. **Data hooks.** From `../../references/sources.md`, list which feeds will
   produce posts this month and on which days (the signature post days come
   from `restaurant-menu-calendar`; plan the slot, not the numbers). Never put a
   number in the plan that you have not fetched or read from the menu: write
   "the day's soup at its menu price", not a guessed price, and never a
   forecast temperature for a day more than 7 days out (the NWS forecast
   covers 7 days; later days are "weather slot, decided on the day").
5. **Evergreen.** Fill the rest from `../../references/post-ideas.md`, matched
   to the business's pillars and to what the owner said they want more of.
6. **Balance.** Mix pillars across the month (see cadence). No two
   promotional posts in a row. At least one post per week that is pure help.
7. **Compliance pre-check.** For each idea, note the rule it will need
   (`../../references/compliance.md`), so the writer is not surprised: the
   plan names it ("drink post: needs the 21+ line", "ticketed dinner: all-in
   price", "no guest photo without consent", "gluten-free: owner must confirm").
8. **Write files**, show the table, end with `learned:`.

## The interview (first run only)

One message, numbered, skippable questions:

1. Restaurant name, the street address guests use, and the city, state and ZIP.
2. Your menu: the path to a CSV (item, price, category, description, tags, available) or paste it; we can build the CSV together from your printed menu.
3. Do you serve alcohol? If yes, the line you want on drink posts (default: "21+ only. Please enjoy responsibly.").
4. Your allergen note as printed on the menu, and which dishes you can truthfully call gluten-free, vegan or nut-free.
5. Any mandatory service charge or fee on checks or event tickets, exactly as worded on your menu (or "none").
6. Networks you use (Instagram, Facebook, TikTok, Google Business Profile...) and how often you want to post.
7. Who you want to reach: neighbors, office lunch, families, date night, game-day crowds, tourists.
8. Events you already know about: ticketed dinners, holidays you open or close, games you show, live music.
9. Paste 2-3 captions you wrote, so drafts sound like you; words or topics you never want in a post.


Write answers into `profile.md` and `voice.md`; anything skipped stays
`[confirm]`. Say in one line what each missing answer blocks.

## Cadence (default; the owner's choice wins)

| Network | Posts a week | Best for |
|---|---|---|
| Instagram | 3-5 (Reels and carousels) | the dish photo, specials, behind the line |
| Facebook | 3 | neighbors, events, hours and holiday closures |
| TikTok | 2-3 | kitchen video, the story of one dish |
| Google Business Profile | 1-2 (paste by hand: not a Publora network) | specials and events where people search |
| Threads / X / Bluesky | 1-3 | today's special in one line |


## Pillars

- **Today's plate** (Menu Calendar: weather specials, seasonal dishes, 86'd items back): the reason to come in this week.
- **Behind the line** (kitchen, suppliers, staff with consent, how a dish is made): trust and saves.
- **Events and dates** (holidays, ticketed dinners at all-in prices, game days you show): bookings.
- **Neighborhood** (local partners, the street, regulars with consent): shares and loyalty.


## Hard rules

- Plans name sources, not numbers. A number appears only in the writer's post,
  after it was fetched.
- No idea that depends on a guest, staff member or regular's photo or story
  without a line in `consent.md`.
- Days the restaurant is closed (`hours` in the profile, holidays the owner
  closes) get no promotion; a "closed Thursday, back Friday" post at most.
- Drink specials only where the state allows them (`../../references/compliance.md`, States);
  no ideas that reward reviews; no AI photo of a menu dish.
- Dates are local to `timezone` in the profile; say the timezone in the table.
- Voice rules: `../../references/voice-rules.md` (no em dashes in any first line).

## Anti-patterns

- A calendar of "national days" that have nothing to do with the business.
- Filling every day: two strong posts beat five filler posts.
- "Post about the menu" without saying which item, which source and which day.
- Six food holidays a month ("National Pickle Day") that match nothing you cook.
- A game-day special for a game you do not show, or a patio post in a month
  with no patio.

## Resources

- `../../references/calendar.md`, `../../references/sources.md`,
  `../../references/post-ideas.md`, `../../references/compliance.md`
- `../../references/memory.md`, `../../references/precedence.md`

## Related skills

- `restaurant-post-writer`: writes, checks and drafts each post of the plan.
- `restaurant-menu-calendar`: Menu Calendar, the data-triggered post.

License: MIT.
