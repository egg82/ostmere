# Week eight: what engineering builds

Week 8, from the second season's third turn to the end of story day 56: four chapter files and a night list. Its design
is in `content/team/week-eight/` (`week-eight.md`, `week-eight-numbers.md` and `week-eight-lines-brief.md`, never shown to
the owner); this file holds only what the code needs. Beats are named by id; every number lives in the numbers file.
Sizes: **S** under a day of agent work, **M** a few days, **L** a week or more. Week 8's chapter beats are V1-V16 (one
letter a week, as week 7's W).

## The chapters

| File | Spans | Lands | Carries |
|---|---|---|---|
| `day_fifty.toml` | V1 → B34 | B34, the week's star, a glowing step held to a morning | the season's turn (item 2), its two returning chores firing the player's old rules, a line built from banked stores and its step (item 3), a fixed notable's join (item 4), V1-V3, SL51 |
| `day_fifty_one.toml` | B34 → B35 | B35, a glowing step held to a morning | an outpost build and its cards (item 5), a standing raid by people and the watch that holds it (item 6), a named light-tier join (item 10), V4-V7, SL52 |
| `day_fifty_two.toml` | B35 → B36 | B36, a glowing step held to a morning | a trade only the player may run and the lights it feeds (item 7), a dig and its step (item 8), the season's third chore at the outpost (item 9), an arrival offer and the jobs (item 10), a cast role's building cards (item 11), the long goal shown (item 12), V8-V12, SL53 |
| `day_fifty_three.toml` | B36 → B37, then the night list | B37 and night 56, held to a morning and the calendar | the long goal's step and a region opened (item 12), a side beat on a beat's clock and an ending offer (item 13), V13-V16, SL54, Camps 25-27, the end card at the edge of week 8's content |

Each is merged after the one before it (new ids only, the release lock's additive rules). Landing bands are D-93's at
`pace_scale` 1.0 (the numbers file). Every sharp floor falls before the turn, so sharp is held by mornings. Week 9 opens on
the next season's turn.

## The new kinds of things, and what they fit into

| New kind | Fits into (`docs/systems.md`) | Why not something new |
|---|---|---|
| The second season's third turn | Clock, Triggers, Standing actions, Chips, Modifiers | Week 5's and week 7's turns: pools refilled by a standing on a one-item pool, leftovers drained each on its own pool, no rule retired; the chip stores' drains start only once their pools stand at 0 (`docs/adding-content.md`) |
| A line built from banked stores, finished by a step | Cards, Standing orders, Triggers | Week 7's first build and its step |
| A fixed notable's join with a card of her own | People (joins, the mark), Cards | Week 6's join of a fixed person |
| An outpost and its cards | Cards, Standing orders, Triggers, People (crews' kinds), Town map | Week 5's outpost: a building far away whose upkeep is a line in the ledger; built as week 7's staged builds |
| A standing raid by a faction on the outpost | Combat (a side, a threat, a standing fight whose loss takes cargo), Cards (a town card per lane holding the side while it runs), Triggers | Week 5's raids on the supply line and week 7's "who goes" cards |
| A trade only the player may run | Cards (`only_player`, a hands card turning stores into stores), Combat (a card that holds a side) | The latch's shape; the torch's hold |
| A dig finished by a step | Cards, Standing orders, Triggers | Week 7's builds |
| The season's third chore, at the outpost | Chips, Standing actions, Cards | Week 5's and week 7's second chores: the season's trouble moves with the town |
| A cast role's building cards | People (CASTING's text rule (c), the role's listed candidates), Cards, Modifiers | Week 7's forge cards on the smith's lane; a one-off keeping a lasting modifier |
| A region opened by a build's step | Regions, Triggers | Week 6's region opened: a clock store its opening beat starts |
| A side beat on a beat's clock, and an ending offer | Triggers, Offers, Modifiers, Unlocks | Week 7's lines on a hidden clock; an offer whose answers each keep a lasting consequence the ending reads |

**New engine work: none.** Every part above is a shape the engine and loader already accept. The raid fights once an
hour, the engine's least rate (`fights_per_hour` is whole fights); the numbers file sizes the outpost's makers against it.

## Work, by item

Order: 1 first (the design read the newest saved ends, week 7's first chapter's); 2, 3 and 4 before
`day_fifty.toml`; 5, 6 and 10's join before `day_fifty_one.toml`; 7, 8, 9, 10's offer and jobs, 11 and 12's build before
`day_fifty_two.toml`; 12's step and 13 before `day_fifty_three.toml`. 14 runs alongside each chapter; 15 needs 2-13 and
14; 16-18 follow the content; 19 with the last chapter.

1. **The week 7 chain's saved ends** (**S**, tests). CI saves each push route's ends for every week 7 chapter (today the
   nightly saves only the ends a later chapter plays on from, so its newest are week 7's first chapter's), kept long
   enough to read, and the figures the design reads at the turn are posted on the issue: every store and its cap, levels
   with their phases, the camp's marker, the arrivals count. The design's projections give the expected values. Fits
   into: Simulator. Accept: the last week 7 chapter's ends are an artifact of the nightly; a planted chapter with no
   later reader still has its ends saved. The nightly's `turn-figures` job posts the figures; once week 8's turn is built,
   delete it (`nightly.yml`), the `ci.yml` steps after `chapter-saves-unread`'s upload, and `tools/turn_figures/`.
2. **The season's turn** (**S**, opening, tests). (a) An `after_time` turn whose outcome starts a one-hour standing on a
   one-item pool that refills the season's two chore pools and its two gifts. (b) Three standings, each on its own
   one-item pool, that drain the previous season's two chore pools and its gift within the hour; two triggers, each on a
   pool standing at 0 after the turn, grant a one-item pool and start a drain of that pool's chip store. (c) No rule is
   retired. (d) A sourced cap entry on one chore pool. Fits into: Clock, Standing actions, Chips, Modifiers. Accept: a
   fixture turn leaves each leftover at zero within two hours and neither of the last season's chips shows after; a
   fixture whose pool still feeds its chip store at the turn ends with that chip store at zero (the drain waits for the
   pool); a player rule on each old chip survives and fires nothing; both returning chips' old rules fire again.
3. **A line built from banked stores, and its step** (**S**, content). Stages take two stores, both with uncapped makers;
   `only_player` with its reason; one order card; a glowing step shown at its last stage whose sole require is a morning
   clock; B34 at the step's finish once the arrivals count holds. Accept: the loader's finite checks pass; a fixture save
   holding the stores finishes the build on its order card and lands the step at the clock; with the count one short,
   B34 waits.
4. **A fixed notable's join** (**S**, content). B34's outcome joins a lane with its own split at the belonging tier, and
   one town card on that lane only. Accept: the town readout lists the lane as keeping its own split; the card exists on
   that lane alone.
5. **An outpost and its cards** (**S**, content). A staged hands build, one order card; its third stage unlocks a feature
   that item 6's raid reads and opens the watch, so the watch is there before the first raid: a watch town card on every
   lane the week 7 "who goes" card runs on, plus the crews (a second entry, as `docs/adding-content.md` says), holding a
   new side while it runs, left out on week 5's cast role's lane by its `at_most` require. Its last stage shows a glowing
   step on a morning clock and opens the outpost's making cards: a hands card making the outpost's store, and a crew card
   (`kinds`) and one named lane making the same from food. A map stamp at the
   outpost's finish. Accept: the crew card fans out by kind; the watch's face lists its hold; the cast lane has no watch
   card on a save that cast it; the stamp is placed at the finish.
6. **A standing raid** (**S**, content, tests). A new side and threat; a standing fight once an hour from item 5's feature,
   whose loss takes one of the outpost's store; a step on the threat from a beat on a clock (never the side); a journal
   page writing the odds with the watch running. Accept: a fixture with two watch lanes running loses at the odds their
   listed holds give, and with none at the base; a loss with the store empty takes nothing; the step's trigger reads a clock,
   never the side (threats ramp by time, never by defences); the preparation check.
7. **A trade only the player may run, and the lights** (**S**, content). A hands card, `only_player = "story"`, turning
   three stores at their caps into two; a hands card and its town twin taking one of the trade's stores and holding item
   5's side while they run. Accept: the trade has no town twin and its reason passes `check_player_only`; the lights are
   listed in the side's strength with their share.
8. **A dig, and its step** (**S**, content). A staged hands build, `only_player = "story"`, one order card; lines on two
   stages; a glowing step on a morning clock at its last; B36 at the step's finish. Accept: the loader's checks pass; a
   fixture lands the step at the clock.
9. **The season's third chore** (**S**, opening, tests). A store made by a standing on a finite pool a beat fills; a chip
   on it whose effect lowers the outpost's cards' make while shown; a hands cure and its town twin, each taking a store
   that sat at its cap; the hint dot; no order card. Accept: a fixture with the chip shown makes less at the outpost and
   the same tallies watched or away; a planted order card for the chip is refused by row 43's check.
10. **Arrivals and asks** (**S**, content). (a) A named light-tier join told by line at item 5's opening beat, handed to a
    crew. (b) One arrival offer of the work kind (week 4's), two joining a crew, each answer keeping a lasting sourced
    entry (`tests/held/answers.json`). (c) Four offers of no kind on the ask countdown, each yes showing a hands one-off
    (not queuing it: a queued job is a new promise, which needs a dilemma that tests it, D-176's reason), each no its own line (D-133's shape). Accept: the join's lane names its crew; the kind's rule answers the offer; each
    answer's entry is listed with its source; the countdown and the order hold on a fixture.
11. **The cast role's building cards** (**S**, content). A town card on week 7's cast role's lane only (requires the
    role's feature for `{lane}`, listing only its three candidate lanes), a hands twin, and a one-off keeping a lasting
    sourced entry on item 12's build's work. Accept: the role's card exists on the cast lane alone on a fixture cast on
    each candidate; the one-off's entry is listed with its source on the build's card.
12. **The long goal and a region opened** (**S**, content). A staged hands build on one order card, its stages taking
    item 5's store and two stores with uncapped makers; a glowing step on a morning clock at its last; B37 at the step's
    finish, whose outcome starts the next region's clock, places a map stamp and unlocks a feature that later chapters'
    cards will require at most 0 on one fixed lane. Accept: a fixture lands the step at the clock; the region's clock
    runs from B37; the stamp is placed.
13. **A side beat on a beat's clock, and an ending offer** (**S**, content). A line at +96 h on a hidden clock B35 starts;
    an offer two hours after it, answered by hand, each answer keeping a lasting consequence: one a sourced price entry
    on item 7's trade card, shown on the card before the tap, the other an echo; both unlock a feature the ending reads.
    Accept: `tests/held/answers.json` passes; the price entry is listed on the trade card with its source; neither answer
    changes anything a goal reads.
14. **The simulator through week 8** (**M**, tests). The routes played on through the four chapters and the night list:
    policies that write a rule for each new chip at its first showing (none for lazy), run the four builds' order cards,
    hold the watch in the mix with a route's choice of lanes (typical two, sharp three, whenever one; one route none),
    run the trade and the lights on at least one route, give week 7's cast role's card a share, run the one-off on one
    route, answer the arrival offer by the kind's rule where set and each answer on at least one route, answer the ending
    offer each way across the routes, answer the jobs, run the third chore's cure on typical and leave it on lazy, and tap
    or queue the four glowing steps. Readouts: the four bands, the per-visit decide counter (every visit), per-absence
    counts, the cap-loss readout at each chapter's end, the 2 AM test across the week, the preparation check (the raid's
    loss share with lanes on watch against none, per route), the hours the outpost's store sits under one item per
    chapter, each chip's hours shown, calendar days, sharp's decision ratio, and `--lines` state lists. Fits into:
    Simulator. Accept: every band inside on typical; a planted visit whose only change is a queued stage fails the decide
    counter; a planted fixture whose chore cure opens before its chip fails the unlock-order check.
15. **The chapters** (**M** each, content): the four files and the night list, each with its clocks, builds, order cards,
    offers, fights, side layer, Camp levels, aims, journal notes, end card, and its `beats.yaml` twin (item 16). Accept,
    each: the loader and the lock pass; the fight, chip, season and finite checks pass with every week-8 pool listed as
    feeding nothing progress needs; item 14's band holds for the chapter's beat; density targets hold on typical; a save
    rebased from each earlier chapter's end loads and plays on. Each find's level also requires a fact of the chapter's
    own clock, so no earlier chapter's play changes, and sits only on a skill every route stood in the same phase of.
16. **`beats.yaml` and the flat check** (**S**, content). The chapters' twin lists (V1-V16, a night list for the last two),
    side entries SL51-SL54, the spine entries' changed gates and `pays` (B34-B37), and the accepted exceptions recorded as
    accepted. Accept: the flat check raises nothing for week 8 beyond them.
17. **Lines** (**M**, content, one batch per chapter, one for the journal's notes). From the brief once item 14's
    `--lines` exist. Accept: every key filled; the code checks pass; the pronouns readout lists no week-8 line.
18. **Art** (**M**, after item 15's ids settle). The season's grade (shipped) and one story night, two world layers (both
    player-made), figures and six transient ids for poses (none keyed on a lane), four journal sketches and two map
    stamps, picked from the packs first (`sprite-catalog`); stages 141-159 in `tools/scene`. Accept: composites at 390×844
    and 3840×2160, looked at.
19. **Week 7's edge card** (**S**, content). Nothing to edit: the content's one end card moves to week 8's last chapter's
    end feature when it ships in `CHAPTERS`.

## Where this meets the other plans

- **Week 7** (`docs/design/weeks/week-seven-plan.md`): its "After week 7" is answered: the next season's turn drains the
  last season's chip stores, in the order the first chapter of week 7 measured, and retires no rule (item 2); item 7's
  lasting chore carries on; B34's gate is rebuilt from measured state (item 3, the numbers file); B35's outpost and the
  region's human threat are items 5 and 6; B36's skill read is rebuilt from measured state (item 8); the building item 9
  finished gains its cards on the cast role's lane (item 11).
- **Combat** (`combat-plan.md`): a new side and threat as data; a standing raid as week 5's.
- **Casting** (week 7's plan, item 8): item 11 reads the role's listed candidates; no cast changes.
- **Issue #438** (finite resources): items 3, 5, 8, 9 and 12 each run its content check.
- **Open work**: issue #30 (journal pages) gains three entries and four sketches.

## After week 8, where it plugs in

- **The next season's turn** drains this season's three chip stores and their pools (item 2's order) and retires no rule;
  week 7's lasting chore carries on.
- **The new region's first days** are week 9's, on item 12's clock, with one fixed lane left out by item 12's feature.
- **B38** waits on the region's first day (met inside week 8 on typical: the numbers file); **B39** on B36 and the
  region's third day.
- **B40** reads a skill level past what any route holds in any phase: rebuilt from measured state before week 9 is
  designed.
- **The region's later roster and its rare**, and the second building fall, are week 9's or later.
