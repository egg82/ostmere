# Week seven: what engineering builds

Week 7, from the first season's third turn to the end of story day 49: four chapter files and a night list. Its design is in `content/team/week-seven/` (`week-seven.md`, `week-seven-numbers.md` and
`week-seven-lines-brief.md`, never shown to the owner); this file holds only what the code needs. Beats are named by id;
every number lives in the numbers file. Sizes: **S** under a day of agent work, **M** a few days, **L** a week or more.
Week 7's chapter beats are W1-W16 (one letter a week, as week 6's X).

## The chapters

| File | Spans | Lands | Carries |
|---|---|---|---|
| `day_forty_three.toml` | W1 → B30 | B30, the week's star, a glowing step held to a morning | the season's turn (item 1), its returning chore firing the player's old rule, a staged build from banked stores and its step (item 3), W1-W3, SL47 |
| `day_forty_four.toml` | B30 → B31 | B31, a glowing step held to a morning | a trip that fights on a side made of who goes (item 4); a cast role's building cards on its lane and a capped one-off that opens the step (item 5); the season's second chore (item 2); an arrival offer of the work kind (item 10); the jobs (item 11); W4-W7, SL48 |
| `day_forty_five.toml` | B31 → B32 | B32, a glowing step held to a morning | a held-store card on the hands and on one fixed lane (item 6), three named arrivals with their own card, the town's long goal and its order card (item 9), two lead-in lines and the step (item 7), W8-W10, SL49 |
| `day_forty_six.toml` | B32 → B33, then the night list | B33 and night 49, held to a morning and the calendar | a lasting chore with cures (item 7), a store drained and a leave on a clock the beat starts (item 7), a tier opened, a role cast from named candidates (items 8, 9), an arrival offer, W11-W16, SL50, Camps 23 and 24, the end card at the edge of week 7's content |

Each is merged after the one before it (new ids only, the release lock's additive rules). Landing bands are D-93's at
`pace_scale` 1.0 (the numbers file). Every sharp floor falls before the turn, so sharp is held by mornings. Week 8 opens on
the next season's turn.

## The new kinds of things, and what they fit into

| New kind | Fits into (`docs/systems.md`) | Why not something new |
|---|---|---|
| The first season's third turn | Clock, Triggers, Standing actions, Chips, Modifiers | Week 6's turn: pools refilled by a standing on a one-item pool, leftovers drained each on its own pool, no rule retired (`decisions/clock.md`); the arrivals cap a sourced cap entry (week 4's) |
| A second seasonal chore below ground | Chips (an effect on a card's make while shown), Cards (a cure and its twin) | Week 6's second chore: the season's trouble moves with the town |
| A staged build from banked stores, finished by a step | Cards, Standing orders, Triggers | Week 6's first build and its waking step |
| A trip on a side made of who goes | Combat (a side; a FightDef on the trip's card), Cards (a town card per lane holding the side while it runs), Triggers | The banked-time plan's backup: a support card on each member's lane adding to the trip's side; week 6's `while_running` cards already hold a side. Without the conditional stack entry: a lane sent while nobody walks holds an empty side, which its face says |
| A lane left out of a town card by a cast | Unlocks (an `at_most` require on a cast feature) | An authored require, never a name matched (`decisions/mixes.md`; the casting contract's features) |
| A cast role's cards | People (CASTING's text rule (c)), Cards | Week 6's cast role, whose building's cards were left to week 7 |
| A capped one-off that opens a step | Cards (a one-off is a card with a cap), Triggers | Week 1's one-off actions |
| A held store made on the hands and on one fixed lane | Cards, Stores | The latch's shape: stores into a store; the twin on one authored lane |
| A lasting chore made by a beat | Chips, Standing actions, Cards | A season's chore with a long pool instead of a season's |
| A leave on a beat's clock | People (leaves), Triggers | Week 3's leave part; the clock is a hidden store as week 6's |
| Casting from named candidates | People (CASTING) | **Engine work, item 8**: the shipped pick reads every single named lane, and this role must come from three |
| A tier opened by a staged build's step | People (tiers), Cards | Week 6's tier |

**New engine work: one item (8).** Item 4 starts with a check of what the loader already allows (an `at_most` require on
a cast feature with `{lane}` expanded, in a town card); if it refuses, item 4b is a loader change, interface first.

## Work, by item

Order: 1 and 3 first (the first chapter needs only them); 2, 4, 5, 10 and 11 before `day_forty_four.toml`; 6, 8 and 9's
build before `day_forty_five.toml`; 7 and 9's cast before `day_forty_six.toml`. 12 runs alongside each chapter and **first
makes the figures the design reads at the turn a stored CI step** (the design read them locally; no CI run had saved them).
13 needs 1-11 and 12; 14-16 follow the content; 17 with the last chapter.

1. **The season's turn** (**S**, opening, tests). (a) An `after_time` turn whose outcome starts a one-hour standing on a
   one-item pool that refills the season's two shipped pools, and four standings, each on its own one-item pool, that drain
   the previous season's two chip stores and their two makers' pools within the hour. (b) No rule is retired. (c) A sourced
   cap entry on the arrivals count. Fits into: Clock, Standing actions, Chips, Modifiers. Accept: a fixture turn drains each
   leftover to zero inside the hour and neither of the last season's chips shows after; a player rule on each survives and
   fires nothing; the arrivals count runs past its old cap.
2. **The season's second chore** (**S**, opening, tests). A store made by a standing on a finite pool a beat fills; a chip
   on it whose effect lowers the digging cards' make while shown; a hands cure and its town twin, each taking a store that
   sat at its cap; the hint dot; no order card. Accept: a fixture with the chip shown makes less from the digging and the
   same tallies watched or away; a planted order card for the chip is refused by row 43's check.
3. **A staged build from banked stores, and its step** (**S**, content). Stages take three stores, every one with an
   uncapped maker; one order card; a glowing step shown at its last stage whose sole require is a morning clock; B30 at the
   step's finish; a held Camp level lifted by the last stage. Accept: the loader's finite checks pass; a fixture save holding
   the stores at cap finishes the build on its order card and lands the step at the clock.
4. **A trip on a side made of who goes** (**M**, opening, tests). A new side; a hands trip card fighting a new threat on it,
   adding to a count store on every completion, won or lost, its makes on the won share only; a town card on each lane that
   may go (the lanes and crews week 6's side-holding twin runs on), taking nothing and holding the side while it runs; week
   5's cast role's lane left out by an `at_most` require on its cast feature. **Check first:** a town card's `requires` takes `at_most` on an `unlocked`
   feature whose id holds `{lane}`, expanded per lane (CASTING's text rule (c) covers `at_least`). **4b** if the check fails:
   the loader accepts it, interface first (a paragraph in `api/contract/town/casting.txt`, "CASTING"), with a contract case
   and a mutant (the require read on the wrong lane). Accept: a fixture with two lanes running their cards loses the trip at
   the odds the side's listed holds give, and with none at the base; the trip's face shows those odds before the tap; the
   week 5's role's lane has no such card on a save that cast it; a lane's card running while the trip does not changes nothing but
   that lane's time; a planted loss adds to the count and makes nothing.
5. **A cast role's building cards and a capped one-off** (**S**, content). A hands card and a town card on the cast role's lane only
   (requires the role's feature for `{lane}`), each turning two stores into one; a one-off whose completion keeps a lasting
   sourced entry on every supply-run card's work; a capped one-off (three) whose third completion shows a glowing step with a
   morning countdown. Accept: the role's card exists on the cast lane alone on a fixture cast on each candidate; the one-off's
   entry is listed with its source; the step shows at the third completion and lands at its clock.
6. **A held store, on the hands and on one fixed lane** (**S**, content). After B31: a hands card and a town card on one
   authored lane turning two stores into a third that never decays. Accept: the loader's checks pass; the store keeps its
   level across a long fixture advance with no taker running.
7. **A lasting chore, a store drained and a leave, on a beat's clock** (**S**, opening, tests). Two lead-in lines and a
   glowing step (B32). B32's outcome: a hidden clock; a standing on a long pool making a store; a chip on it whose effect
   halves one walk's make while shown; three cures (two taking a store with an uncapped maker, one taking item 6's store);
   the hint dot; no order card. Two beats on the clock: one drains a store, one carries a leave with its eating standing
   stopped and a map stamp change (#698). Neither reads the chip's store. Accept: a fixture with every cure running and one
   with none land both beats at the same instant; the chip shows while its store holds and each cure shortens it by its
   drain; the left lane's cards are out of play and nobody else's shares change.
8. **Casting from named candidates** (**S**, engine, interface first, tests). CASTING gains an optional authored list on
   the `casts` part naming the role's candidate lanes; with it, a role's candidates are the listed lanes that also meet
   today's rule (single, ruled, named, not pooled, not a station); without it, today's rule unchanged. The loader refuses a
   listed lane that is not a candidate under today's rule, a lane listed twice, and an empty list. The interface paragraph
   goes in `api/contract/town/casting.txt`, "CASTING", first; then a blind contract case added to the existing casting suite
   from that paragraph alone, with mutants (a listed lane ignored; an unlisted lane cast; the earliest-declared fallback
   taken over every eligible lane instead of the listed ones; the list's order read as priority). Accept: each mutant goes
   red; every shipped cast (no list) casts the same lane on the shipped route saves as before, by a fixture per role.
9. **Three named arrivals, the long goal, a tier and the cast** (**M**, content, checks). (a) A beat joins three named lanes
   with their own split, each with a town card of its own (on those three lanes only) taking a store only won trips make. (b)
   The long goal: a staged hands build on one order card, its stages taking four stores, one of them item 5's, finished by a
   glowing step on a morning clock that also requires item 7's leave beat; B33 at the step's finish. (c) B33's outcome: the
   tier, a crew join, the cast of a role from the three by item 8's list, reading their card's per-lane counts (fallback the
   earliest declared of the three), the role's later label, and a map stamp on the town's place. Checks: the cast check refuses
   a lane already cast; a slot for the role is gated on its feature (`cast_checks.py`). Accept: a fixture with planted counts
   casts the expected lane; a fixture with no counts casts the first-declared of the three, never another lane; a planted text
   using the role's slot before B33 fails the loader naming the key.
10. **Two arrival offers** (**S**, content). Two offers of the work kind (week 4's), each joining a crew, each answer keeping a
    lasting sourced entry (`tests/held/answers.json`). Accept: the kind's rule answers each; each answer's entry is listed
    with its source.
11. **The jobs** (**S**, content). Four offers of no kind on the ask countdown, each yes queuing a hands one-off, each no its
    own line (D-133's shape). Accept: the countdown and the order hold on a fixture.
12. **The simulator through week 7** (**M**, tests). First: make CI store night 42's saved route ends (a chapter-saves
    part for `thirtynine` on main or the nightly, kept long enough to read) and post the figures the design reads at the
    turn on the issue: every store and its cap, levels with their phases, the camp's marker; the design's local read gives
    the expected values. Then the routes played on through the four chapters and the night list: policies that write a rule
    for each new chip at its first showing (none for lazy), run the two builds' order cards, hold the trip in the mix with a
    route's choice of lanes sent (typical two, sharp three, whenever one; one route none), give week 6's cast role's card a
    route's share, run the capped one-off to its third, answer the offers by the kind's rule where set and each answer on at
    least one route, answer the jobs, run the lasting chore's cures on typical (one route with the held-store cure) and leave
    it on lazy, and tap or queue the four glowing steps. Readouts: the four bands, the per-visit decide counter (every visit),
    per-absence counts, the cap-loss readout at each chapter's end, the 2 AM test across the week, the preparation check (the
    trip's loss share with lanes sent against none, per route), the hours week 5's outpost store sits under one item per chapter,
    each chip's hours shown, the cast lane per route, calendar days, sharp's decision ratio, and `--lines` state lists. Fits
    into: Simulator. Accept: every band inside on typical; a planted visit whose only change is a queued stage fails the
    decide counter; a planted fixture whose chore cure opens before its chip fails the unlock-order check.
13. **The chapters** (**M** each, content): the four files and the night list, each with its clocks, builds, order cards,
    offers, fights, side layer, Camp levels, aims, journal notes, end card, and its `beats.yaml` twin (item 14). Accept,
    each: the loader and the lock pass; the fight, chip, season and finite checks pass with every week-7 pool listed as
    feeding nothing progress needs; item 12's band holds for the chapter's beat; density targets hold on typical; a save
    rebased from each earlier chapter's end loads and plays on. Each find's level also requires a fact of the chapter's own
    clock, so no earlier chapter's play changes (week 6's shape), and sits only on a skill every route stood in the same
    phase of.
14. **`beats.yaml` and the flat check** (**S**, content). The chapters' twin lists (W1-W16, a night list for the last two),
    side entries SL47-SL50, the spine entries' changed gates and `pays` (B30-B33), and the accepted exceptions recorded as
    accepted. Accept: the flat check raises nothing for week 7 beyond them.
15. **Lines** (**M**, content, one batch per chapter, one for the journal's notes). From the brief once item 12's `--lines`
    exist. Accept: every key filled; the code checks pass; the pronouns readout lists no week-7 line.
16. **Art** (**M**, after item 13's ids settle). The season's grade (shipped) and one story night, a world layer, a ground
    layer and a lit window, figures and four transient ids for poses (none keyed on a lane), four journal sketches and two
    map stamp changes, picked from the packs first (`sprite-catalog`); stages 122-140 in `tools/scene`. Accept: composites at
    390×844 and 3840×2160, looked at.
17. **Week 6's edge card** (**S**, content). Nothing to edit: the content's one end card moves to week 7's last chapter's
    end feature when it ships in `CHAPTERS`.

## Where this meets the other plans

- **Week 6** (`docs/design/weeks/week-six-plan.md`): its "After week 6" is answered: the next season's turn drains the last
  season's two chip stores and retires no rule (item 1); B30's gate is rebuilt from measured state (item 3, the numbers
  file); who goes is built for walks (item 4); the building week 6 finished gains its cards on the cast role's lane
  (item 5); the arrivals cap rises (item 1) and the week brings enough for B34's count (items 9, 10).
- **Banked time** (`banked-time-plan.md`): backup on a trip, as its "What this leaves for later" describes, without the
  conditional stack entry. Stance and wide expeditions stay KNOWN GAPS.
- **Combat** (`combat-plan.md`): a new side and threat as data; the entrance hold from week 6 is left as measured (a
  readout).
- **Casting** (week 5's plan, items 3-4): item 8 extends the contract; every shipped cast is unchanged.
- **Issue #438** (finite resources): items 2-5, 7 and 9 each run its content check.
- **Open work**: issue #30 (journal pages) gains four entries and four sketches.

## After week 7, where it plugs in

- **The next season's turn** drains this season's two chip stores (item 1's shape) and retires no rule; item 7's lasting
  chore carries on.
- **B34** opens week 8: its arrivals count is met by night 49 on every route by this design, so its gate is the other half
  and is rebuilt from measured state.
- **B35's outpost** and its trade: the region's human threat (its days 7-14 roster) is week 8's, with the outpost.
- **B36** reads a skill level past what any route holds in any phase: rebuilt from measured state before week 8 is designed.
- **The building item 9 finishes** gains its cards on item 9's cast role's lane in week 8.
