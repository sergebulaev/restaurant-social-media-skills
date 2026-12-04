# Compliance for restaurant posts

What the writer and the Menu Calendar check on every post, with the source,
an example and the fix. Machine half: `compliance-rules.json` (same ids), run
by `scripts/check_post.py` and the autopilot. Rules every vertical shares
(review incentives, fake reviews, paid partners, music, ticket fees,
placeholders): `compliance-common.md`.

Verified 2026-11-19 against the sources named; citations re-read
2026-12-04 (primary sources unless a line says otherwise); reviewed
quarterly. **Not
legal advice.** Liquor law is state and local law: your license, your state
liquor authority and your city decide what you may offer and advertise.
Where this file says "not verified", the bundle did not confirm the rule
from a primary source.

Contents
- How to read a finding
- Reviews (FTC and the review sites)
- Prices: all-in totals and "plus fees"
- Alcohol
- Drink specials and the states
- Dietary, allergen and sourcing claims
- Superlatives and giveaways
- States
- Images
- Music
- What the check does not cover

## How to read a finding

| Level | Meaning | What the writer does |
|---|---|---|
| block | the post cannot go out as written | rewrites the passage, says what changed |
| fix | a required element is missing | adds it from the profile (allergen note); if the profile lacks it, asks, never invents. The 21+ line is the exception: with no `alcohol_footer` it uses the default "21+ only. Please enjoy responsibly." |
| flag | a person must decide | keeps it, shows it, the owner decides |

## Reviews (FTC and the review sites)

The common rule FTC-REVIEW-INCENTIVE (block) catches "leave us a 5-star
review and get a free dessert". What the sources say, checked 2026-11-19,
re-read 2026-12-04:

- **FTC Consumer Reviews and Testimonials Rule, 16 CFR 465.4** (in force
  2024-10-21): bans compensation or incentives in exchange for reviews
  "expressing a particular sentiment, whether positive or negative". A
  reward for a 5-star review is illegal.
- A reward for **any** review, whatever its sentiment, is not banned by Part
  465 itself, but **Google** removes incentivized reviews ("reviews and
  ratings influenced by a payment, discount, free goods or services, or any
  other benefit offered to the reviewer", Maps User Generated Content
  Policy, Incentivized or Biased Reviews) and **Yelp** forbids incentives
  ("Don't offer freebies, discounts, or payment in exchange for reviews")
  and asking for reviews at all ("Don't ask anyone to review your
  business"). The
  bundle blocks every reward-for-review post: it would break Google's policy
  even where it does not break the FTC rule.
- Asking for an honest review with no reward is fine on Google ("an honest
  review on Google helps a small kitchen"). Do not ask for Yelp reviews.

| Fails | Passes |
|---|---|
| "Leave us a 5-star review and get a free dessert!" | "If you liked dinner, an honest review on Google helps a small kitchen." |
| "Show your review at the bar for a free drink" | "Thank you for the kind words, Dana. See you Friday." (reply, quoted only with consent) |

## Prices: all-in totals and "plus fees"

| Id | Level | Rule | Fails | Fix |
|---|---|---|---|---|
| EVENT-PRICE-ALL-IN | flag | A ticketed dinner, show or seat is advertised at the total price with every mandatory fee | "Wine dinner, $85 per person" when a $17 service fee is added at checkout | "Wine dinner, $102 per person, all-in" |
| PLUS-FEES | flag | "Plus fees", "plus service charge", "+ tax and gratuity", "fees not included" next to a price | "$85 a seat plus a $17 service fee" | lead with the total; a breakdown may follow in smaller words |
| CA-MANDATORY-FEE | flag | California, only when `service_charge` in the profile names a charge (skipped for empty, "none", "no"): the fee is shown, with its purpose, wherever a price is advertised | "Smash Burger, $15" when a mandatory service charge is added to every check | "Smash Burger, $15. A <service_charge as on your menu> is added to every check; it goes to the kitchen and floor staff." |

- **FTC Rule on Unfair or Deceptive Fees, 16 CFR Part 464** (effective
  2025-05-12, 90 FR 2066; rule text at 90 FR 2166). It covers live-event
  tickets and short-term lodging (464.1). 464.2(a): no price may be
  advertised without clearly and conspicuously disclosing the total price;
  464.2(b): the total price must be more prominent than any other pricing
  information. Government charges, shipping charges and optional extras may
  be left out of the total (464.1, "Total price").
- **Scope for restaurants.** The final rule's preamble says restaurants are
  no longer subject to it (the rule was narrowed to tickets and lodging).
  The FTC FAQ describes live events as "concerts, sporting events, music,
  theater, and other live performances". So: a dinner sold with a live
  performance (a jazz dinner, a dinner show) is likely covered; a plain
  ticketed wine dinner may not be (no primary source settles it, not
  verified). The bundle treats every ticketed dinner the same way, all-in,
  because drip pricing is also a deceptive practice under FTC Act §5 and the
  safe price is the one the guest pays.
- **California, Civil Code 1770(a)(29)** (Honest Pricing Law, operative
  2024-07-01): advertising a price without all mandatory fees is unlawful.
  1770(a)(29)(D), added by SB 1524 (Stats. 2024, ch. 43, in effect
  2024-06-29), exempts a mandatory fee "for individual food or beverage
  items sold directly to a customer by a restaurant, bar, ..." ((D)(i)) only
  if the fee "shall be clearly and conspicuously displayed, with an
  explanation of its purpose, on any advertisement, menu, or other display
  that contains the price of the food or beverage item" ((D)(ii)). The
  exemption does not cover third-party delivery platforms ((D)(iv)). Section
  1770 was last amended by Stats. 2024, ch. 853 (AB 3281, effective
  2025-01-01); (D) reads as SB 1524 added it. Read 2026-12-04 from the
  Internet Archive copy of leginfo of 2025-11-14 (the live site refused
  scripts; a 2026 amendment would not show there: not verified) and the
  Attorney General's page `oag.ca.gov/hiddenfees` (HTTP 200).
- **Prices belong to their dish (PRICE-MATCH, `scripts/check_prices.py`).**
  Not a legal rule but the commonest real mistake: every price in a post must
  be its own dish's menu price, within 60 characters of the dish name or a
  word from it. "Chicken and Dumpling Soup, $15", "Braised Short Rib, $11"
  and "Soup's only $9 today" all fail against a menu where those cost 11, 28
  and 9.50 or 11. A price that is not on the menu (an event total) passes
  only from a file with the owner's own words. The autopilot runs it too
  (`extra_check` in `autopilot/trigger.py`).
- The writer never computes a total the owner did not give: if the post
  says "$85 plus fees", it asks for the total. Voluntary tips are not
  mandatory fees.

## Alcohol

| Id | Level | Rule | Fails | Fix |
|---|---|---|---|---|
| ALCOHOL-21-LINE | fix | On by default: a post that features a drink with alcohol carries the owner's 21+ line (`alcohol_footer`), or "21+ only. Please enjoy responsibly." when the profile has none | "The Spiced Pear Old Fashioned is back." | same, plus "21+ only. Please enjoy responsibly." |
| ALCOHOL-EXCESSIVE | block | No urging to drink more or faster, to get drunk, drinking games, "one for the road" | "Bottomless mimosas, drink up!" | "Mimosas with brunch, Saturday and Sunday." |
| ALCOHOL-UNLIMITED | flag | Bottomless or unlimited drinks for a fixed price | "Bottomless mimosas" | confirm your state allows it; Massachusetts and Illinois ban it outside private functions |
| ALCOHOL-HEALTH-CLAIM | block | No health, energy, cure or diet claim for an alcoholic drink | "Our Bloody Mary is the hangover cure" | "Our Bloody Mary: house mix, celery salt rim." |
| ALCOHOL-MINORS | flag | Alcohol not paired with kids, students, cartoons or candy | "Kids eat free, margaritas for the grown-ups" | two posts: the kids' night and the drink |

What counts as a drink: beer, lager, IPA, stout, draft, pints, wine, rosé,
prosecco, sangria, cocktails, margaritas, mimosas, mojitos, palomas, sake,
soju, hard seltzer, hard cider, whiskey, bourbon, tequila, mezcal, vodka,
gin, rum, shots, "by the glass", "reds and whites", happy hour, on tap (and
the Spanish words). Not a drink: cooking uses (beer-battered, penne alla
vodka, rum-glazed, bourbon glaze, braised in red wine, rum cake, beer cheese,
wine sauce), apple cider, and anything marked alcohol-free, zero-proof or
non-alcoholic, or a mocktail. The autopilot also treats every menu item in a
Beer, Wine, Cocktails, Spirits or Bar category as alcohol and never
features it.

Sources and scope, checked 2026-11-19, re-read 2026-12-04:
- **TTB advertising rules** (27 CFR part 4 subpart G for wine, part 5
  subpart N for spirits, part 7 subpart N for malt beverages) bind
  producers, importers and wholesalers. They state they do not apply to a
  retailer unless it is also one of those, directly or through an affiliate
  (4.60, 5.231, 7.231). A restaurant that brews its own beer (a brewpub) is
  a producer and is covered; a restaurant that only pours is not. Health
  statements: 4.64(i), 5.235(d), 7.235(e): no health-related statement that
  is untrue or misleading; a specific health claim only if substantiated and
  qualified with the health risks. The TTB rules say nothing about minors or
  about excessive drinking as such; the wine rule does bar an ad suggesting
  a wine "has intoxicating qualities" (4.64(a)(8)(iii)). TTB Industry
  Circular 2024-1 (2024-10-30) covers social media advertising by industry
  members.
- For a restaurant the health-claim block rests on the FTC Act (an unproven
  health claim is deceptive) and on keeping posts out of trouble with state
  liquor rules, which often copy the federal wording (state by state: not
  verified).
- **Meta:** alcohol ads in the US must target people 21 or older (Meta
  Advertising Standards, Alcohol). For organic posts there is no 21+ rule;
  Meta suggests age restrictions for Pages whose topic includes alcohol
  (Facebook Help 778445532225441). Meta's Community Standards (Restricted
  Goods and Services) allow a business Page or Instagram profile to post
  alcohol offers, but Meta itself restricts their visibility to adults 18
  and over; a private person may not sell or gift alcohol on Meta at all.
  Instagram professional accounts can set a minimum age (Instagram Help
  853772598370828). The 21+ line on every drink post is the bundle's
  conservative default, not a legal requirement. It is on by default, even
  with an empty profile: the checker appends `alcohol_footer` or, when that
  field is empty, "21+ only. Please enjoy responsibly." There is no profile
  switch to turn it off; change the wording through `alcohol_footer`.
- Industry codes (Beer Institute Advertising and Marketing Code, DISCUS Code
  of Responsible Practices) ask for adult audiences and no excessive or
  irresponsible drinking; voluntary, binding on members, not re-checked on
  2026-11-19.

## Drink specials and the states

| Id | Level | Rule | Fails |
|---|---|---|---|
| DRINK-SPECIAL-STATE | flag | A happy hour, 2-for-1, half-price or "$5 drafts" special: check your state's rules before posting | "Happy hour 3 to 6 pm: $5 drafts" |
| MA-HAPPY-HOUR | block (MA only) | Massachusetts: no advertising of free drinks, drinks cheaper than the rest of the calendar week, unlimited drinks for a fixed price, or drinking games | "$5 margaritas every Tuesday", "Margaritas are $7 tonight only", "Half-price bottles of wine", "The drinks are on us", "First round is on the house", "Bottomless mimosas Sunday" |

**Massachusetts, 204 CMR 4.03** (verified from the regulation and the ABCC
compliance reminder re-issued 2025-10-10): no on-premises licensee may
(a) offer free drinks; (b) deliver more than two drinks to one person at a
time; (c) sell drinks below the price regularly charged during the same
calendar week (private functions excepted); (d) sell unlimited drinks for a
fixed price; (e) charge some customers less than the public that day;
(f) sell beer or mixed drinks by the pitcher except to two or more people;
(g) increase the volume of a drink without raising the price
proportionately; (h) encourage drinking games or drinks as prizes. And
4.03(2): "No licensee shall advertise or promote in any way, whether within
or without the licensed premises, any of the practices prohibited". 204 CMR
4.04 allows free food, a drink inside a meal package, wine by the bottle or
carafe with meals or to more than one person. A drink price that holds all
week ("Our house margarita: $12") is fine. The ABCC reminder adds that an
"open bar" for a fixed price is allowed only at a private function, and that
letting a third party sell tickets whose price includes alcohol transfers
the license privilege (a violation): a public New Year's Eve "open bar"
ticket is out in Massachusetts. Re-read 2026-12-04 from Internet Archive
copies of the mass.gov regulation PDF (the file posted in 2017, archived
2026-01-17) and of the 2025 reminder
(re-issued 2025-10-10); mass.gov refused scripts.

Other states restrict drink specials or advertising them too. Illinois,
235 ILCS 5/6-28(b) (read on ilga.gov 2026-12-04), bars two drinks for the
price of one, unlimited drinks for a fixed price (except private functions
and the 6-28.5 packages), a bigger pour without a proportionate price,
drinking games, and advertising any of these; 6-28.5 permits time-limited
happy hours and meal packages. The bundle has not verified the other
states one by one, so every drink special is flagged outside
Massachusetts. Check your state liquor authority's rules on happy hours,
drink discounts and advertising before posting one.

## Dietary, allergen and sourcing claims

| Id | Level | Rule | Fails | Fix |
|---|---|---|---|---|
| DIETARY-CLAIM | flag | Gluten-free, organic, healthy, low-fat, keto, vegan, dairy-free: only for dishes the owner confirmed | "Our grain bowl is gluten-free and healthy" (no one checked) | describe the dish: "farro, roasted beets, greens" |
| ALLERGEN-NOTE | fix | A free-from or allergen claim carries the owner's allergen note (`allergen_note`) | "Nut-free brownies today" | same, plus "Made in a kitchen that also handles ... Tell your server about any allergy." |
| ALLERGEN-SAFETY-PROMISE | block | No promise that a dish is safe for people with allergies or celiac disease, and no promise about cross-contact | "100% gluten-free and safe for celiacs!", "Our dedicated fryer means zero cross-contamination", "No cross-contact here" | "Made without wheat. Our kitchen handles wheat; tell your server about any allergy." |
| DEDICATED-FACILITY-CLAIM | flag | "Dedicated gluten-free fryer", "a dedicated gluten-free kitchen": the owner confirms it is true today (and records it in `facts.md`); the "kitchen also handles wheat" note is then not appended, because it would contradict the claim | "We have a dedicated gluten-free fryer" (unconfirmed) | keep it once confirmed; never add "so there is no cross-contact" |
| SOURCING-CLAIM | flag | Local, farm-to-table, never frozen, house-made, wild-caught: true today? | "Farm-to-table since day one" | name the farm from `facts.md` |

Sources, checked 2026-11-19, re-read 2026-12-04:
- **Gluten-free: 21 CFR 101.91.** "Gluten-free" means, among other things,
  that any unavoidable gluten is below 20 ppm (101.91(a)(3)(ii)). The rule
  applies to packaged food; FDA's Q&A "recommend[s] restaurants making a
  'gluten-free' claim on their menus to be consistent with our 'gluten-free'
  definition" and shares complaints about restaurant food with state and
  local authorities. A recommendation, not a binding rule for a plated dish,
  but the claim must still be true.
- **Claims on restaurant food: 21 CFR 101.10.** A restaurant that makes a
  nutrient content claim ("low fat") or a health claim must provide the
  nutrition information on request, on a reasonable basis (databases,
  recipes, analysis).
- **"Healthy": 21 CFR 101.65(d)(3)**, updated by the final rule at 89 FR
  106064 (2024-12-27; effective 2025-04-28; compliance date 2028-02-25).
  "Healthy" is a defined nutrient content claim, so 101.10 applies.
- **Organic: 7 CFR 205.** Restaurants are retail establishments (205.2) and
  are exempt from certification (205.101), but organic claims must still be
  true and follow the labeling rules; knowingly selling or labeling a
  product as organic outside the rules carries a civil penalty
  (205.100(c)).
- **Allergens:** the FDA Food Code, 3-602.12(C) (added in the 2022
  edition, same words in the 2026 edition, FDA's most recent, posted
  2026-09-30): "The permit holder shall notify consumers by written
  notification of the presence of major food allergens as an ingredient in
  unpackaged food items"; it binds where your state adopted one of those
  editions (state by state: not verified). **Massachusetts** requires a menu
  notice asking guests to tell the server about food allergies (G.L. c.140
  §6B(b)(2); 105 CMR 590.011(C)(2), as cited by the MA DPH Food Allergen
  Awareness Guidance 2024, read from an Internet Archive copy; the
  regulation itself not read). A post is not a menu, but the same note belongs
  on any post that makes an allergen claim.
- Sourcing claims have no single federal rule for menus; an untrue one is a
  deceptive claim under FTC Act §5. State truth-in-menu laws: not verified.

## Superlatives and giveaways

| Id | Level | Rule | Fails | Fix |
|---|---|---|---|---|
| SUPERLATIVE-UNPROVEN | flag | "Award-winning", "#1", "voted best", "best X in town": name who said so and when, or drop it ("according to us" does not count; "according to" needs a named source) | "Award-winning wings" | "Named one of the city's best wings by <publication>, <year>" (from `facts.md`) |
| GIVEAWAY-RULES | flag | A giveaway links official rules, releases Meta, and does not require tagging or sharing | "Giveaway! Tag 3 friends to enter" | "Giveaway: comment your favorite soup to enter. No purchase necessary. Rules: <link>. Not sponsored by Meta." |

Meta's Pages, Groups and Events Policies (Promotions, read 2026-11-19,
re-read 2026-12-04): the
promotion must comply with the law (official rules, terms, eligibility),
participants must release Meta and acknowledge Meta does not sponsor it, and
it "must not require or incentivize participants to share, repost, tag
others". State sweepstakes rules (no purchase necessary, registration in a
few states for large prizes): not verified one by one.

## States

| State | What changes | Source |
|---|---|---|
| MA | Drink specials: free, discounted-for-a-day, unlimited drinks and drinking games may not be offered or advertised (MA-HAPPY-HOUR blocks); menus carry an allergy notice | 204 CMR 4.03; G.L. c.140 §6B |
| CA | A mandatory restaurant fee is shown with its purpose wherever a price is advertised (CA-MANDATORY-FEE) | Civil Code 1770(a)(29)(D) |
| IL | 235 ILCS 5/6-28(b) (read on ilga.gov 2026-12-04): no 2-for-1, no unlimited drinks for a fixed price outside private functions and the 6-28.5 packages, no bigger pour at the same price, no drinking games, and no advertising of these. Flagged by DRINK-SPECIAL-STATE and ALCOHOL-UNLIMITED; no Illinois-only block rule | 235 ILCS 5/6-28, 6-28.5 |
| All others | Drink specials flagged for the owner to check; allergen notice where the state adopted Food Code 2022 or 2026 | state liquor and food codes (not verified one by one) |

Set `state` in the profile: state rules run only for their state.

## Images

- **No AI image stands in for a dish on the menu.** A generated picture of
  "our short rib" shows guests a plate they will not get, which is
  misleading, and it is the first thing a reviewer points out. The writer
  refuses it however it is asked and offers the owner's own photo or a
  typographic card (price, dish, the day's forecast).
- AI images are allowed only as a clearly labeled concept or seasonal
  illustration that is not a menu item (an autumn pattern behind a
  "Thanksgiving hours" card), with `aiGenerated: true` set in Publora for
  Instagram, TikTok, YouTube and X (`images.md`).
- A guest, a child, a staff member or a guest's pet in a photo needs a
  `consent.md` entry. Kids in a photo never share the frame with alcohol.
- Cards carry the menu's price exactly and the source line for the weather
  ("National Weather Service").
- No league or team logos on game-day cards.

## Music

Reels and TikToks from a business account use only the commercial
libraries (Meta Sound Collection, TikTok Commercial Music Library) or audio
you own: Instagram's main music library "is intended for personal,
non-commercial use" (Instagram Help 402084904469945). Common rule
MUSIC-TRENDING-AUDIO flags "use the trending song". Live music you post from
your own room also involves the performers' and songwriters' rights (venue
licenses cover performance in the room, not necessarily posting video;
not verified).

## What the check does not cover

Your liquor license conditions, local ordinances, your state's version of the
Food Code, health department grades, nutrition labeling for chains with 20+
locations (menu calorie rules, 21 CFR 101.11; not checked here), trademark
use of team and league names, and the review sites' own rules beyond what is
quoted above. The check reads words, not pictures: the owner looks at every
photo.
