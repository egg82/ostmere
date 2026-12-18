# Units for the stretch math (Phase 2, step 7)

One scale for the five act mathematicians. Paths: `R` = `ostmere-github/app/ashfall_app/rules`, `E` =
`ostmere-github/app/ashfall_app/engine`, `T` = `ostmere-github/app/tests`. "Measured" cites the file and line;
"readout" is a simulator readout committed under `T/readouts/`, which CI fails on when stale
(`T/readout_snapshot.py:1-6`), and no rule number in opening, day one or day two has changed since it was written
(checked with `git diff eab25e1e HEAD`); "assumed" is a choice made here, to be replaced when the build sets it.

## 1. The clock

- **Game time is real time, 1:1, on and away alike.** A save's time is the real seconds since it started
  (measured, `ashfall_app/saves/service.py:50-51`). There is no speed-up and no offline cap. Units: `h` is a game hour
  and is a real hour.
- **A game day is 86,400 s** (measured, `ashfall_app/saves/journal.py:123`). "Played day" in the path means one of
  these.
- **Seasons ran 168 h each** in the old game: the Drift turned at 168 h and the Clear at 336 h (measured,
  `R/days/week_two/day_eight.toml:1`, `R/days/week_three/day_fifteen.toml:1`). So Still, Drift, Clear is a 504 h
  (21-day) cycle. Assumed kept unless an act says otherwise (S4 keeps seasons on the game clock).
- **Old story nights were clocks**: night a store filling 20 at 20/h (1 h), evening 5 at 20/h (measured,
  `R/days/week_one/day_one.toml:105,131`; `day_two.toml:180-198`). S2 drops clocks as gates.
- **Old days to real days.** Old story days 1-2 (opening, `day_one`, `day_two`, to B4) took after the 9-11 min
  opening: typical 12.5 h to B3 + 11.4 h to B4, about **24 h**; whenever about **46 h**; babysitter about **10 h**
  (readouts `dayone-*.txt`, `daytwo-*.txt`). After that, about one story day per real day.
- **A visit.** The opening is one session of 8.8 min (typical) to 10.9 min (human-paced model) (readouts
  `dayone-typical.txt:2`, `dayone-human.txt:1`). Later simulator visits last 12 min (`T/dayone/player/schedules.py:17`,
  the simulator's assumption), active 0.1-4.5 min of each. In a tinkering burst the owner saved a mix 27 times in
  about 12 min (issue-949.md, "UI").

## 2. The mix

**Shares.** A mix gives each card a share in basis points (10,000 = 100%), summing to at most 100%; the rest is idle and
shown (measured, `E/design/core/core.txt:17-19`). A nested mix scales its inner shares once. Each person has one split
(their lane); a group's share is a part of every free member's time, so a member added raises output with no retune
(`docs/decisions/mixes.md`, "A big town").

**The unit of work: the hand-hour (hh)**, one person (or the player's hands) at a full share for one hour. Assumed
name; the engine's own unit is the card's `work_s`.

**A card's rate** (measured, `E/design/cards/cards.txt:39-58`, `E/design/core/core.txt:10-16`):

```
completions per hour  c = share × (3600 / work_s) × W × L
output per hour         = c × A_out          (A_out = items per completion, under the modifiers on that output)
input per hour          = c × A_in
XP per hour             = share × xp_per_hour × L      (work-speed W does not raise XP)
W = work-speed stack on the card;  L = lane-speed stack (chips: tired ×0.5, cold ×0.8)
a stack = (1 + sum of adds) × product of multipliers; rounded once, down for makes and XP, up for costs
```

Tired and cold are measured (`R/opening.toml:468-490`). Standing actions (eating, a snare, the fire) are flat
items per hour with no share.

**A level** is a cumulative XP total (measured, `R/opening.toml:44`, `R/days/week_one/day_one.toml:9`,
`day_two.toml:11`): levels 2-5 at 6, 10, 20, 36 XP; each step after that is half again the last (level 16 at 4,760,
level 20 at 24,400, level 25 at 185,760). In the old game a level past a skill's finds made its card's work ×1.1,
compounding (measured, `day_one.toml:518-524`), so time per level grew about ×1.5 a level while its pay grew 10%.
Under S6 a level stops at the story's top; the act mathematicians state each top in XP and in hh of that skill's card.

**A store** (measured, `E/design/core/core.txt`): value moves linearly between events, held in [0, cap]. At the cap,
overflow is lost and makers keep running. Caps only rise (a modifier). A store that runs dry pauses its consumers, last
in the mix first; a paused card's share goes to the rest of the mix; it resumes when the store holds one hour of its
cost. So:

```
net  = sum of makers - sum of drains (cards and standing)          [items/h]
time to a goal  T = (need - have) / net                             [h]   (no answer when net <= 0)
time to full    = (cap - have) / net;   lasts = have / (-net) when net < 0
```

**The binding line** is the goal's input with the largest T. That is what S3's editor names.

**The scale the old game used** (measured):

| Kind | Old rate per hh | Old cap | Source |
|---|---|---|---|
| Raw gather, Act I start: stones, damp wood, roots | 600, 1,800, 720 | 12 | `R/opening.toml:91-101,272-300` |
| A person's raw gather (Lucy) | 600-1,800 | 12 | `R/days/week_one/day_two.toml:36-75` |
| Processed: stakes, cord | 6 | 24, 12 | `R/days/week_two/day_eight.toml:30-37,70-103` |
| Finite pool: beams | 3 | 12 | `R/days/week_three/day_fifteen.toml:40-48` |
| Snares (standing) | 1 catch/h each | 6 | `R/days/week_one/day_one.toml:136-148` |
| A build stage | 40 min of work + inputs | | `R/days/week_three/day_fifteen.toml:84-100` |
| Eating, one person | 1 smoked + 1 root per h | | `R/days/week_one/day_one.toml:160` |
| XP | 360-900 per hh | | `R/opening.toml:272-300` |

**The key finding.** In old days 1-2 raw gathering ran at hundreds an hour against caps of 12: 95-100% of the
stones, damp wood and roots made was lost at the cap (readouts `daytwo-*.txt`, "lost to caps"). No mix-made store
ever bound; clocks, XP levels and build time did. S1 needs limits a mix can move, so don't copy the old raw rates.

**The shared scale (assumed; every act uses it so the acts can be joined):**
- Raw gather at the start of Act I: **12 per hh**. Processed goods: **3-6 per hh** (the old mid-game, kept). A build
  stage: **40 min of the builder's work** plus its inputs.
- A level-up raises its card's rate **×1.1**, as before. A path pick or a new method changes a rate by **×1.5 to ×2**
  or retires the card. A season's change is **×0.5 to ×1.5** on one line, or a new demand.
- A store's cap holds **4-12 h of its main consumer's draw**, so stores fill in hours, not minutes, and the cap is a
  thing to raise rather than the only limit.
- People: an adult in a crew works 1 hh per hour, whatever else is on their split, and eats; a child works nothing.
- Later acts state their numbers relative to this (Act III stone = Act I stone × k), not in new absolute numbers.

## 3. The day 1-2 anchor

To compare against, never to hit (plan, "Ground rules"). Typical player, simulator readouts: day 1 is the opening
plus `day_one` to B3; day 2 is `day_two`, B3 to B4. "Decisions" is the readout's count of decision acts (mix
edits, rules, builds chosen, answers), from `T/dayone/checks/checks.py`. "New" counts things that appeared, and
"bigger" counts new kinds of thing (a beat, a feature, a skill row, a producer).

| | Day 1 (typical) | Day 2 (typical) | Source |
|---|---|---|---|
| Real time | opening 8.8 min, then 12.5 h | 11.4 h landed, 16.6 h seen | `dayone-typical.txt:1-8`, `daytwo-typical.txt:1-8` |
| Sessions | opening + 3 visits | 4 visits | same |
| Gaps between visits | 0, 3.0, 9.0 h | 9.0, 4.2, 3.2, 9.2 h | same |
| Active minutes | 8.8 + 3.8 + 3.2 + 0.8 = 16.6 | 0.2 + 0.3 + 0.1 + 0.1 = 0.7 | same |
| Decisions | 8 + 3 + 3 + 3 = 17 | 2 + 2 + 2 + 1 = 7 | same |
| New (bigger) | 102 (50) | 37 (22) | same |
| Visits with no decision | 0 of 4 | 0 of 4 | same |
| Offers with a real cost both ways (S7) | 0 | 1 (o_cart: your 4 h of hands, or Lucy's 4.8 h) | `R/days/week_one/day_two.toml:307-333` |
| Longest wait with nothing to decide, player present | 70 min (4,200 s) | 63 min (3,762 s) | `dayone-babysitter.txt:3`, `daytwo-babysitter.txt:2` |
| A day away opens | 2, 2, 0 new things | 3, 3, 1 | `dayone-typical.txt:9-11`, `daytwo-typical.txt:9-11` |

The human-paced model (day 1 only) agrees: 5 sessions, 18 active min, B3 at 7.5 h, no 3-min stretch without
something new inside a visit (`dayone-human.txt`). The whenever player on day 2 had 1 of 5 visits with no decision
(`daytwo-whenever.txt:5-6`).

**How often the binding line changed** (read from the data). Opening: damp wood, dry wood, stones, flint and nails
(Scavenging 2), roots and energy, Woodcutting 2, the evening clock: about **7 changes in 9 min**. Day 1: night clock
(1 h), wire (Scavenging 4-6), catch (3 snares at 1/h, about 4 h to 6 smoked), the visitor clock (1.5 h), the player's
tap: about **5 in 12.5 h**, one a visit. Day 2: evening and night clocks, shelter and woodstack (30 min work each),
the ridge walk (4 h): about **4 in 11 h**. Mostly clocks: keep the count (something new and a choice each visit),
not the mechanism.

**Real decisions** (S7): o_cart only. Tactical: which build first (twice), the first mix, the first rule, Lucy's
split. About 6 in all.

## 4. Units for the stretch math

Each stretch gets a block with these rows:

- **Length**: game hours from story point to story point at the cadence used, and played days (h / 24). Note any
  season turn inside it (168 h seasons).
- **Effort**: visits where the player must act, and attention minutes: **0.5 min per routine decision**, **3-5 min
  per mix rebuild** (assumed; bracketed by the anchor's 0.1-4.5 active min a visit and 27 s a save in a burst).
- **Waiting**: game hours from the last decision to the next thing that asks for one. Real hours are the same (1:1),
  so convert to visits:
  - **Cadence A (typical)**: gaps of 3, 9 and 4 h in turn, 12-min visits (measured as the simulator's assumption,
    `T/dayone/player/schedules.py:102`). That is 5.5 h between visits on average, about 4.3 visits per 24 h.
  - **Cadence B (twice a day)**: 08:00 and 20:00, gaps of 12 h (assumed), 2 visits per 24 h.
  - Visits finding nothing to decide = the wait ÷ the mean gap, rounded down. State it for both cadences.
- **Decisions**: count and mark each **real** (S7: a bounded cost on each answer, a reaction to done, declined, left,
  lapsed), **tactical** (build order, cure, share or re-tune whose best answer depends on the player's plan) or
  **upkeep** (one answer: not a decision). Give per-visit counts at A and B beside the anchor's 4.3 (day 1) and
  1.8 (day 2).
- **The moving limit** (S1): the binding store before and after, and "the old best mix (best when the stretch
  opened) reaches goal X in N h; the new demand makes it M h; the new best mix M' h". M ≤ 1.2 × N means the limit
  didn't move (assumed threshold).
- **Stores**: for every store the stretch adds, name its maker, its sink, and its cap in hours of draw.

## 5. Worked example: I-5, from the cellar to the first supper (B12 to B14)

The rates are the shared scale's (assumed). The hall's totals are the old P2's (measured,
`R/days/week_three/day_fifteen.toml:84-100`: 112 stakes, 24 stones, 16 cord, 8 beams, 4 pelts, 8 stages of 40 min).
Cord is left out below for brevity. The cast is assumed: a build crew of 3, Mary on the beds, a guard on the gate,
2 pelts in store, and a trap line making 0.2 pelts/h.

**Length.** About 60 h (2.5 played days), with the Clear turning inside it. At cadence A that is about 11 visits; at
B, 5.

**Before (the end of I-4).** The pot binds: meals for 9.

**The old best mix M0** (crew of 3: stakes 60%, beams 20%, stones 20%):
- Stakes: 3 × 0.6 × 6 = 10.8/h, so 112 takes 10.4 h. Beams: 3 × 0.2 × 3 = 1.8/h, so 8 takes 4.4 h. Stones: 3 × 0.2 ×
  12 = 7.2/h, so 24 takes 3.3 h.
- Pelts: 2 short at 0.2/h, so 10 h. The hall's stage work is 8 × 40 min = 5.3 hh of the player's hands, alongside.
- So **M0 reaches the hall in N = 10.4 h**, with stakes binding and pelts just behind.

**The new demand.** Frost takes the outer rows. Cure 1, covers: 3 covers × 2 pelts, plus 1 h of Mary's time each,
and a hard frost tears one a day (2 more pelts a day). Cure 2, warming the beds by hand: 20% of the player's share for
as long as the frost lasts, and it pays ash at 1/h (assumed).
- **With covers on M0**: pelts needed 4 + 6 = 10, with 2 held, at 0.2/h: **M = 40 h**. The hall now waits on pelts.
  The limit moved (40 against 10.4).
- **The answers re-price it:**
  - Hunt the deer: +5 pelts (assumed). 3 short, so 15 h, and the deer don't come back this Clear.
  - Warm the beds by hand instead: pelts need only 4, so 10.4 h. But the player's stage work runs at 80%: 5.3 hh /
    0.8 = 6.7 h, still inside the 10.4.
  - Move one crew member onto traps: +0.2/h, so 20 h, and stakes slow to 7.2/h (15.6 h).
  - No answer wins on every count. Hand-warming is fastest but costs the player's share and makes ash.
- **After B14.** The table is a standing demand: 12 people at 0.25 meals per person-hour is 3 meals/h (assumed), and
  the pot makes 6 per hh, so half a cook's hands. **Meals bind**, and that hands I-6 its problem.

**Decisions.** Real: frost cure, O-choir, O-sun, the deer (4). Tactical: build order, re-tune at the frost, re-tune
at B14 (3). 7 in 11 visits at A (0.6 a visit) or in 5 at B (1.4), against the anchor's 4.3 and 1.8. **Effort**:
4 × 0.5 + 3 × 4 = 14 attention minutes.

**Waiting.** Once the cure is picked, nothing asks a decision until the stakes are in: about 10 h, so 1 visit at A
with nothing to decide (2 if the 9 h gap lands there), 0 at B. Hall stages land with lines: new things, no choice.

**Flags raised:**
- Waiting: 10 h without a decision against the anchor's 70 min and 0 empty visits. For step 8 to fill.
- Always right: O-sun (meals ×1.25 or smoked cap ×1.5). Meals bind from B14 on every route; the smoked cap matters
  only to a cold-store cellar feeding a walk, no sooner than I-7.
- No sink: hand-warming's ash has no use until I-6. Flag it if ash can sit at its cap in I-5.

## 6. Flags the act mathematicians raise

Readouts for the design session, never pass or fail. Each says the stretch, the numbers and the rule that tripped.

1. **A long wait with nothing to decide**: over **3× the anchor's 70 min** present, or **2+ visits in a row with no
   decision** at cadence A (anchor: 0 of 8 typical visits; 1 of 5 whenever visits on day 2). Thresholds assumed. Name
   what fills it (step 8: story first).
2. **A limit that doesn't move**: M ≤ 1.2 × N, or the old best mix within 10% of the new best (assumed). S1 rewrites it.
3. **A store with no sink**: nothing in this stretch or the next uses it, or it sits at its cap on the old best mix
   (the old 95-100% lost to caps is the warning case).
4. **An answer always right on the numbers**: one answer lowers every open goal's T, or raises none of the binding
   line's costs, on every route. Say what would make the other worth taking.
5. **A level gate with no reason to raise the level** (S2). Old example: the field track's end at Scavenging 16,
   4,760 XP, 13.2 hh of scavenging (`R/days/week_one/day_three.toml:126`).
6. **Thin against the anchor**: under 1 real-or-tactical decision a visit at A, or no new kind of thing for 3 visits
   running (anchor: 4.3 and 1.8 a visit; every day-1 visit had something bigger). For comparison, not a quota.

## Not measured
- Readouts not re-run (no venv in the clone; read-only); CI holds them current.
- No human-paced readout exists for day 2.
