# Week six: what engineering builds

Week 6, from the third season's second turn to the end of story day 42: four chapter files and a night list. Its design
is in `content/team/week-six/` (`week-six.md`, `week-six-numbers.md` and `week-six-lines-brief.md`, never shown to the
owner); this file holds only what the code needs. Beats are named by id; every number lives in the numbers file. Sizes:
**S** under a day of agent work, **M** a few days, **L** a week or more. Week 6's chapter beats are X1-X15 (one letter a
week, as week 5's Y). This file sits in `docs/design/weeks/` because `docs/design/` is at its directory-width limit.

## The chapters

| File | Spans | Lands | Carries |
|---|---|---|---|
| `day_thirty_six.toml` | X1 → B26 | B26, the week's star, a glowing step held to a morning | the season's second turn (item 1), the season's returning chore with no order card, a staged build from banked stores and its waking step (item 3), X1-X3, SL42 |
| `day_thirty_seven.toml` | B26 → B27 | B27, on a trip count and the region's clock | R3 opened (item 4): trips that fight, a dig card, a count and its finds; the season's second chore (item 2); a standing fight on a group threat at the region's entrance, the card that holds its side and a second chain row (item 5); a story night; the jobs; X4-X7, SL43 |
| `day_thirty_eight.toml` | B27 → B28 | B28, a glowing story step held to the region's clock | the week's joint project and its order card (item 9's build), a told expedition step and its lead-in (item 6), an arrival offer of the work kind, X8-X10, SL44 |
| `day_thirty_nine.toml` | B28 → B29, then the night list | B29 and night 42, held to the calendar | a notable laid up as a chip with a cure (item 7), a tier opened, a fixed notable joining, a second cast role and that role's first offer (item 9), a find place (item 10), X11-X15, SL45-SL46, Camps 21 and 22, the end card at the edge of week 6's content |

Each is merged after the one before it (new ids only, the release lock's additive rules). Landing bands are D-93's at
`pace_scale` 1.0 (the numbers file). Every sharp floor falls before the turn, so sharp is held by mornings and the
region's clock. Week 7 opens on the next season's turn.

## The new kinds of things, and what they fit into

| New kind | Fits into (`docs/systems.md`) | Why not something new |
|---|---|---|
| The third season's second turn | Clock, Triggers, Standing actions, Chips | Week 5's second turn: pools refilled by standings on one-item pools, leftovers drained each on its own pool, no rule retired (`decisions/clock.md`); the season reads the first turn's clock store, offset |
| The last shipped chore order card retired | Chips, Standing orders | The `offered_until` field week 5 added to a shipped order card; row 43 of `choice-not-protection.md` |
| A second seasonal chore at the outpost | Chips (a cost on a standing's draw while shown), Cards (a cure and its town twin) | Week 5's second chore on the supply line: the season's trouble moves with the town |
| A staged build fed from stores at their caps, woken by a step | Cards, Standing orders, Triggers | The previous week's joint-project shape; A44's countdown on the step |
| A third region opened by a beat | Regions (a clock store, D-138), Cards (trips: `design/cards/banked-time.txt`), Combat (a fighting trip on the hands' side), Triggers | Week 4's second region: no region state |
| Digging as a method of an existing skill | Cards, Pacing curve | `regions.md`: new methods for existing skills, no new skills |
| A group threat at the region's entrance, held by a card and reached by a chain | Combat, Spells | D-225's group and chain; the chain row is data (item 5's check) |
| A told expedition step | Cards, Triggers, Knowledge | An earlier week's chosen expedition, told: a beat never rolls |
| A notable laid up | Chips (an effect on a side's strength while shown), Standing actions, Cards (a cure) | The hurt chip's shape (shows while a store holds, heals by itself, faster with a cure); a leave is for good (`design/people/leaves.txt`), so it is not one |
| A tier opened, a fixed notable joining, a second cast role, the role's first offer | People (`casts`, CASTING), Offers, Unlocks, Modifiers | Week 5's cast; an offer of no kind whose answers each queue a hands one-off carrying a lasting entry |

**New engine work: none planned.** Items 5 and 7 each start with a check of what the engine already allows (two chains on
two group threats in one save; a chip effect aimed at a side's strength); if either check fails, that item becomes engine
work, interface first, with its own blind contract tests (items 5b and 8).

## Work, by item

Order: 1 and 3 first (the first chapter needs only them); 2, 4 and 5 before `day_thirty_seven.toml`; 6 and 9's build
before `day_thirty_eight.toml`; 7, 9's people and 10 before `day_thirty_nine.toml`. 11 runs alongside each chapter and
**first measures the figures the design reads at the turn** (the design already measured them from CI's saved ends by a
local probe; item 11 makes that a stored, repeatable step). 12 needs 1-7 and 11; 13-15 follow the content; 16 with the
last chapter.

1. **The season's second turn** (**S**, opening, tests). (a) An `after_time` turn whose outcome starts a one-hour standing
   on a one-item pool that refills the season's shipped pools (the timed chore's, the crop's and the hunt's), and two
   more standings, each on its own one-item pool, that drain the previous season's two chore stores within the hour.
   (b) No rule is retired: a player-written rule on either drained chore stays, unfired. (c) The last shipped chore order
   card gains `offered_until` on a feature set at a turn that has already passed on every save (a trigger of its own, so a
   save past that turn gets it at load). Fits into: Clock, Standing actions, Chips, Standing orders. Accept: a fixture
   turn drains each leftover to zero inside the hour and neither chip shows after; a player rule on each survives and
   fires nothing; the order card is not offered at the chore's first showing this season, and a planted field-less copy
   is.
2. **The season's second chore** (**S**, opening, tests). A store made by a standing on a finite pool the region beat
   fills; a chip on it whose effect raises the outpost upkeep standing's draw while shown; a hands cure and its town twin,
   each taking a store that sat at its cap; the hint dot; no order card. Check: a chip effect may target a standing's
   cost rate (the existing chips target make rates); if the loader refuses, extend the check, not the engine. Accept: a
   fixture with the chip shown draws more from the outpost store and the same tallies watched or away; a planted order card
   for the chip is refused by row 43's check.
3. **A staged build from banked stores, and its waking step** (**S**, content). The build's stages take four stores, every
   one with an uncapped maker; one order card; a glowing step shown at its last stage whose sole require is a morning
   clock (so its face draws a countdown); B26 at the step's finish; a held Camp level lifted by the last stage. No engine
   work. Accept: the loader's finite checks pass; a fixture save holding the stores at cap finishes the build on its order
   card and lands the step at the clock.
4. **The region opened by a beat** (**S**, opening, tests). The region's clock store from B26; a trip card on the hands
   that fights a threat on the hands' side and adds to a count store on every completion, won or lost, its makes on the
   won share only; its town twin, which does not fight (no town card fights yet; a fighting twin is a later item); a dig
   card pair on an existing skill; finds and chapter beats as triggers on the count and the clock. Check: a lost
   completion still adds to the count (CardCount and the tally rule, `player_checks.py`); the trip's inputs are spent on
   a loss. No engine work. Accept: a fixture with a planted loss adds to the count and makes nothing; the twin and the hands
   card add the same to the count; the finite checks treat the count as made by an uncapped maker.
5. **A group threat at the region's entrance, held and chained** (**S**, opening, tests). A standing fight on a second
   group threat whose losses take the outpost's store; a card that holds its side while it runs (a `while_running`
   entry); a second `[[workings]]` row with a chain on it, same kind pair as the first, its link a piece of the target.
   Check first: two chain rows on two group threats in one save (`engine/combat/chains.py`, `validate/chaincheck.py`);
   due, reach and the firing cap are computed per threat. **5b** if the check fails: the chain contract extended for more
   than one group, interface first (a paragraph in `engine/design/` "SPELLS" and `api/contract/fights/spells.txt`), and a blind
   contract case added to the existing suite with mutants (a chain resolving the other group's due fights; one group's
   reach read for the other). Accept: a fixture with both groups due lands each chain on its own threat, the same queued as
   watched; the reach shown equals the reach run on each.
6. **A told expedition step and its lead-in** (**S**, content). Two chapter beats as triggers on the clock and the count;
   a glowing step shown unready with its countdown, taking a store; the beat at its finish, with no odds; a journal page
   with no numbers. Accept: the step's face draws its countdown; no fight card or odds appear for the beat's subject.
7. **A notable laid up** (**S**, or **M** with 8; opening, tests). B28's outcome fills a store; a standing drains it an hour
   at a time; a chip shows while it holds, its effect a share off one side's strength; a hands cure and its town twin each
   draw the store; the hint dot; no order card. The beat after waits on a hidden clock the outcome starts, never on the
   store. Check first: a chip effect aimed at a side's strength (chip effects join every rate's stack, `cards/status.py`;
   side strength is a modifier target). If the loader or engine refuses it, extend the chip contract interface first (the
   engine's "Chips" design text), with item 8. Rejected: a lane slowed by name (the person is cast per save); a leave and
   a rejoin (a leave is for good). Accept: a fixture with the chip shown loses at the halved side's odds and at full odds
   once the store is empty; the cure shortens the chip by its draw; the next beat lands at the clock with no cure run.
8. **Blind contract tests for item 7, if it becomes engine work** (**S**, tests), from the chip contract alone, with a
   `MUTANTS.txt` (the effect still applied after the store empties; applied to every side; the cure drawing from the
   wrong store; the effect read at the store's level instead of its latch). Accept: each mutant goes red.
9. **The week's joint project, a tier, a fixed notable, a second cast role and its offer** (**M**, content, checks). (a)
   The joint project: a staged hands build on one order card, its stages taking a region store and three
   town stores, finished by a glowing step on a morning clock; B29 at the step's finish. (b) B29's outcome: the tier, a
   fixed notable's join (with `whereabouts`), a group join of two, a `casts` part for a second role read from the dig
   card's per-lane counts (fallback the trip's, then the earliest join), the role's later label and slot. (c) An offer of no
   kind, shown shortly after B29, asked in the role's slot, whose two answers each queue a different hands one-off whose
   completion keeps a sourced entry on one side's strength. Checks: the cast check refuses a lane already cast (the first
   role's); the role slot in the offer's text is gated on the role's feature (`cast_checks.py`); each answer keeps a lasting
   consequence (`tests/held/answers.json`). Accept: a fixture with planted dig counts casts the expected lane and passes over
   the first role's lane; a planted offer text using the slot before B29 fails the loader naming the key.
10. **The map's places** (**S**, content, client). A place revealed unlabelled by a skill find; two stamps on existing
    places (one at B26, one at B27). No place that disappears (the map reveals for good). Accept: the map checks pass;
    composites at 390×844 and 3840×2160, light and dark, looked at, with the earlier places.
11. **The simulator through week 6** (**M**, tests). First: store night 35's ends for sharp, typical and whenever and post
    the figures the design reads at the turn on the issue (every store, level and the camp's marker; the design's probe
    gives the expected values). Then the routes played on through the four chapters and the night list: policies that
    write a rule for each chip at its first showing (none for lazy), run the build's and the joint project's order cards,
    hold the trip, the dig card and the second-region trip in the mix at a route's share, hold the entrance's card by a
    route's choice, cast the chain row on the second group when it shows, answer the arrival offer by the kind's rule where
    set, answer the jobs and the cast role's offer (each answer on at least one route, so both paths are measured), run
    the laid-up chip's cure on typical and leave it on lazy, and tap or queue the three glowing steps. Readouts: the four
    bands, the per-visit decide counter (the target is every visit; the week before's last chapter fell well short of it),
    per-absence counts, the cap-loss readout at each chapter's end, the 2 AM test across the week,
    the preparation checks (the entrance held against unheld; the cure against none on the line's losses), the cast lane
    per route, each chain's length per cast, calendar days, sharp's decision ratio, and `--lines` state lists. Fits into:
    Simulator. Accept: every band inside on typical; a planted visit whose only change is a queued stage fails the decide
    counter; a planted fixture whose second-chore cure opens before its chip fails the unlock-order check.
12. **The chapters** (**M** each, content): the four files, each with its clocks, builds, order cards, offers, fights,
    side layer, Camp levels, aims, journal notes, end card, and its `beats.yaml` twin (item 13). Accept, each: the loader
    and the lock pass; the fight, chip, season and finite checks pass with every week-6 pool listed as feeding nothing
    progress needs; item 11's band holds for the chapter's beat; density targets hold on typical; a save rebased from each
    earlier chapter's end loads and plays on. Each finds' level also requires a fact of the chapter's own clock, so no
    earlier chapter's play changes (week 5's shape).
13. **`beats.yaml` and the flat check** (**S**, content). The chapters' twin lists (X1-X15, a night list for the last two),
    side entries SL42-SL46, the spine entries' changed gates, `moves` and `pays` (B26-B29), and the accepted exceptions
    recorded as accepted. Accept: the flat check raises nothing for week 6 beyond them.
14. **Lines** (**M**, content, one batch per chapter, one for the journal's notes, one small for the second chain's lines).
    From the brief once item 11's `--lines` exist. Accept: every key filled; the code checks pass; the pronouns readout
    lists no week-6 line.
15. **Art** (**M**, after item 12's ids settle). The season's grade (shipped) and two story nights, world layers, figures
    and six transient ids for poses (two posed on whichever lane a cast picked: the pose keys on the transient id, never
    a lane), four journal sketches and the map's stamps, picked from the packs first (`sprite-catalog`); stages 103-121
    in `tools/scene`. Accept: composites at 390×844 and 3840×2160, looked at.
16. **Week 5's edge card** (**S**, content). Nothing to edit: the content's one end card moves to week 6's last chapter's
    end feature when it ships in `CHAPTERS`.

## Where this meets the other plans

- **Week 5** (`docs/design/weeks/week-five-plan.md`): its "After week 5" is answered: the next season's turn drains the last
  season's two chip stores and retires no rule (item 1); B26 opens week 6 on the next joint project reached from B25's
  place (item 3); the Spells row gains a second group threat as a data row (item 5), and the interpreter never moves into
  the engine.
- **Banked time** (`banked-time-plan.md`): the region's trip is the trip shape again, fighting on the hands' side. "Who
  goes" stays a KNOWN GAP: every trip this week is one person, and the told expedition step is a beat, not a trip.
- **Combat** (`combat-plan.md`): a fighting trip, a second group threat; "whole losses that are people" stays open (item 7
  is a person laid up, never a loss).
- **Prestige** (`prestige-phases.md`): the first skill may reach its phase's top this week on typical; the click is the
  player's, shipped.
- **Choice, not protection** (issue #37 (g)): item 1 (c) retires the last shipped chore order card.
- **Issue #438** (finite resources): items 2-5 and 9 each run its content check.
- **Open work**: issue #30 (journal pages) gains three entries and four sketches.

## After week 6, where it plugs in

- **The next season's turn** drains this season's two chip stores (item 1's shape) and retires no rule.
- **B30** opens week 7, and its spine gate reads a skill level past what any route holds (the numbers file says which):
  it is rebuilt from measured state before week 7 is designed, as B23's, B25's and B26's were.
- **Who goes**: the first trip whose side is made of who goes (backup) is week 7's; item 4's non-fighting twin is where a
  fighting town card would plug in.
- **The building item 9 finishes** gains its cards in week 7, and the cast role from item 9 is where they land.
- **Arrivals**: the cap must rise before B34's count can be met.
