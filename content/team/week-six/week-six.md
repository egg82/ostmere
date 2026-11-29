# Week six: from the Clear's second turn to night 42

Spoilers: this file is under `content/` and never shown to the owner. It picks up where `../week-five.md` ends (Y15, night
35) and runs from the Clear's second turn at save time 840 h to the end of story day 42, the Clear's last night, in four
chapters. Numbers are targets unless `week-six-numbers.md` marks them measured; lines are written from
`week-six-lines-brief.md`; engineering's side is `docs/design/weeks/week-six-plan.md` (spoiler-free). New canon is listed
at the end as proposals (tentative until the lead confirms), new decisions as D-235 to D-258.

Binding, carried: nothing is lost *because* the player was away (D-59); every return has something to spend and
something to decide (D-94); a side beat never gates a spine or chapter beat (D-97); watching earns nothing extra (the
2 AM test, held to players given the same rules and mixes the game has taught); D-119 (a staged hands build is run by one
order card); no progress gate reads a finite pool (D-169); a season's chore arrives with its hint dot and no ready-made
rule (D-155, `docs/design/choice-not-protection.md` row 43); tools and exact information arrive with what they serve, and a
lock ships with a lead-in (`decisions.md`, "Tools early, choices kept"). Two calls the owner made since week five are now
in `docs/decisions/`: a rule the player wrote for a chore stays when its season ends, unfired until the chore returns
(`clock.md`); workings are made from parts, never a fixed list (`combat.md`).

**Beat ids.** Week six's letter is **X** (D-235). Every letter is spent somewhere; X collides only with day five's visit
labels (`visit: X1` to `X5` in `beats.yaml`'s day-five list, a field no beat id is read from) and the closed
days-four-to-seven files, the same collision week five accepted for Y. W is the week label inside a live `accepts`
entry (D-103), Z and the rest are live beat ids, V the simulator's visits. Beats run X1 to X15; visits are named `36a`,
`37b` by the story day they start in. Side beats continue at SL42 (SL41 is day thirty-one's).

**How this was written.** One lead, drafting alone, as week five: no blind proposers or critics on the design. Four
lenses drawn by code (`python3 content/team/tools/draw_lenses.py week-six-design --writers 4`: what a stranger would get wrong;
what is traded for it, and who sets the price; the smallest object in the room; the day after), and every beat and side
beat was put through each before it was kept. The lines brief draws its own. The proposer-and-critic pass belongs to the
lines.

**Grounded in measured state.** Every number below that a gate or a build reads was set against the end of week five
as played on main (`week-six-numbers.md`, "What is measured"): levels, banked stores, the beats' landings and day
thirty-three's decide count. Where week five's design guessed (Arcana 25 for B23, Wayfinding 25 for B25), gates landed past
what any route reached; this week's gates read clocks, counts and builds whose inputs are banked or uncapped, and no
level gate.

## What week six is

The wind turns in the night and blows cold toward the burn, and in the morning the sky is thin and there is a sun. From
the yard, over the far hill, a white column stands straight up into the cold: the warm air out of the shaft, steaming.
The walkers lower a lamp down the shaft and it stops on the roof of an iron cage hanging on chains. They rig it with new
rope and charwood, and the drum turns a hand's width and the hill groans. The player warms the lift's stone and the cage
answers, and the black door, wedged open on Y13's bent bar, goes dead: laid against it afterwards, the wrist does nothing.
Down in the warm dark the galleries are lit red. Pale woodlice the size of cats graze the crust in hundreds and turn
together toward a lamp; on the second night they come up the shaft toward the lamps at the top. In the warm mud there are
bare footprints, a cookfire's smoke, and then a voice deep in a gallery saying names, one after another, without
stopping. The walkers find the people who say them: the Warm, who live by a hot spring, burn their dead, read names off
the lip of a crack and say them into it, and will not trade. Asked whose a name is, they give the name. The bedesman
comes back up and says nothing at the next burning. In the rock the walkers find a run of glass pipe, warm, broken at one
end, and Lucy says that if heat comes up a shaft it can come up a pipe, and somebody has to dig the trench. A tall stone
thing with a lantern for a head stands at a gallery mouth and turns its head to follow a lamp. The player goes in with
the tracker and two of the walkers, and the stone things go for everyone but the player, and step round the player the
way a clerk steps round a crate, and one scratches a mark on a slate each time it does. They are driven out, and the
tracker is carried up the shaft. The tracker mends, asks for the line's tally, and will walk the line again but not go
down. Far up the north road, in the clear cold, someone keeps a small fire, closer each night; Lucy leaves a pot of stew at
it and the pot comes back scrubbed, with a word in its soot nobody can read. The forge is lit on the seam heat, and the
skilled come in with an old man who looks at the player's wrist and says nothing, holds his hand out to Sorrel, and
waits. The new smith picks up the short-legged stool by the hall fire and says they'll have it level by morning. In the
morning it rocks the other way.

What the player feels, in order: wonder (a sun, the steam), dread (a cage in the dark), the dry joke (the hill groans),
the week's ★ (down into the warm dark) with its sting (the door that answered only to them, gone), dread underground,
grim (the lamps), wonder and then dread (footprints; names in the dark), the strangeness of the Warm, purpose (the pipe),
dread (the keeper), the player as a filed object (B28), warmth (the tracker sits up), unease (a fire on the road), the
forge's warmth and a stranger who knows something, and a small dry close (the stool).

The front half revealed the world; week five was its hinge. Week six opens the back half's first region, and its beats
start being about the player: B28 is the first in which the world treats the player as something other than a person.

## The four chapters

| Chapter (file) | Beat span | Story time | Near question (proposed canon) | Typical span |
|---|---|---|---|---|
| Day thirty-six (`day_thirty_six.toml`) | X1 → B26 ★ | day 36 | C-promise-42, *will the cage go down?* opened X2, advanced X3, paid B26 | 840-858 h |
| Day thirty-seven (`day_thirty_seven.toml`) | B26 → B27 | days 36-38 | C-promise-43, *who lives down there?* opened X6, advanced X7, paid B27 | 852-905 h |
| Day thirty-eight (`day_thirty_eight.toml`) | B27 → B28 | days 38-39 | C-promise-44, *what does the stone thing guard?* opened X9, advanced X10, paid B28 | 890-932 h |
| Day thirty-nine (`day_thirty_nine.toml`) | B28 → night 42 | days 39-42 | C-promise-45, *who keeps the fire on the road?* opened X12, advanced X13, paid B29; then C-promise-46, *will the stool sit level?* opened X14, paid X15 (the night's own list, `day_forty_two_night`, as `day_thirty_five_night`) | 918-1008 h |

The calendar holds both ends: the Clear's turn is a clock beat at 840 h (3 024 000 s) and the Still's (week seven) at
1008 h, so story days 36 to 42 are calendar days 36 to 42. Between, B26 to B29 are play-driven and held on sharp by
morning clocks and the region's clock: every sharp floor this week falls before the turn.

**What each chapter teaches, one new system at most per visit:** day thirty-six, the season's return with its chore and
no ready-made rule, and a build from banked stores; day thirty-seven, a new region (trips down the lift that fight,
digging ore, a raid on the lift head and what prepares against it, a second chain target for a working the player
already has), and the season's second chore; day thirty-eight, the town's long goal (the pipe), a lead-in to the week's
expedition, and an arrival offer; day thirty-nine, a hurt person's mending as a chip with a cure, the forge and esteem
tier, a cast smith and the forge's first answer, and the week's night.

**What changed from `spine.md` and `beats.yaml`, and why:**

1. **B26's gate is A45, B25 and X1** (D-239). The spine's "P6 lift" stays as A45's lead-in: A45 shows at P6's last stage.
   P6 needs the shaft, which only B25 (820 h on typical, measured) gives, and B26's band is 840-864; so P6 is built from
   stores banked at their caps at the end of week five (charwood, stakes and post stores at cap on every route, measured)
   and the beat is held by a morning. The spine's "your Arcana and Wayfinding" is carried by A45 training Arcana, never
   by a level row: a countdown and a level row cannot share a face (D-233), and Arcana stood at 15-16 on every route at
   the end of week five (measured), so any level placeholder would bind nothing.
2. **B27's gate is the walks' count, the region's clock and X7** (D-245), not "R3 open": R3 opens at B26's instant (day
   36), and B27's band is day 38.
3. **B28's gate is A47** (D-247), the player's glowing step into the gallery, ready at `r3_clock` ≥ 64: the spine's
   "R3 2 days + B27", made a step the player takes, as B20's A39 was. B28 gains N5 in `moves`: the hurt companion is the
   tracker (`cast.md`: loves the Ashwood, hates the Seams; this is why).
4. **B29's gate is A48** (D-246), the player binding the seam's heat into the forge, shown at P7's last stage and ready at
   the morning of day 41. P7 opens esteem tier, as `beats.yaml` has it.
5. **N7 is cast, not authored** (D-248): from the lane with the most ore dug (`{lane}_dig_ore`), by plan item 3's
   `casts` part, as N5 was.
6. **No one dies** (D-247). B28's cost is a person laid up for about two days: the tracker, a notable, who never dies.
7. **"Who goes" stays a KNOWN GAP** (D-242): every trip this week is one person, as week five decided; B28's companions
   are the story's, in a beat that is told. The first trip whose side is made of who goes is week seven's.
8. **The Clear has no day-night cycle** (week three), as before: one cold grade by day, two story nights (night 37, X5's
   lamps at the lift head; night 42, X15).
9. **The week's last beats are a night list** (`day_forty_two_night`): B29 closes day thirty-nine's list and pays its
   question, so the night's two beats need their own.

## Decided here: what week five left to week six

**1. The Clear's turn and the Drift's leftovers (D-236).** At 840 h the Drift's `drift_left` runs out by itself (336 from
672 h at 2 an hour). What it leaves: roof ash under the roofs' threshold on every route measured (0 on typical, 12.8 on
sharp, under the chip's 16), road ash at 0 on typical. Either chip could still show through the Clear on a route that left
its chore undone and banked ash past the line, so the turn drains both, each on its own one-item pool (D-221's lesson: a
drain costing two stores stops when either runs dry). No rule is retired: the player's rules on `ash_laden` and `drifted`
stay, unfired, until the Drift comes back (`decisions.md`, "Seasons change the game, more than slightly").

**2. The Clear's shipped order card (D-237).** Week three's frost card ("when frosted, {n3} covers the beds") is the last
shipped chore order card; D-155 kept it "until the Clear is next written". It is written now, to row 43: the frost comes
back with its hint dot, and the card is not offered again (an `offered_until` on the card, a feature set when the Still
turned, week five's shape for the roofs' card).

**3. P6 (D-239).** The next joint project, reached from B25's place: the lift. Its build is this week's first day.

**4. The Spells row (D-244).** A second group threat and a second chain-working as data rows: the crawler colony and a
`[[workings]]` row reaching it, its link a piece of the colony (chitin), no new kind pair. The owner's call (workings
are made from parts) holds: the colony's working is the pack's working with a different link and target.

**5. The tracker's arc.** `cast.md`: loves the Ashwood, hates the Seams. B28 is why.

**6. Stores with no sink at the end of week five** (measured, `weektwo-thirtythree.txt`, an 8 h absence): charwood,
stakes, cleared, wraps, windbreak and ashed ground lose all their making; post stores 58%; roots 85%; stones 18%. Week
six's sinks: P6 takes charwood, stakes, cord and post stores; P7 stones, ore, charwood and cleared; the post's rime takes
cleared; the lure takes charwood; the trips take post stores. Roots still have no sink; the lever stays the table's
eaters, never a sink made for its own sake. Wraps, windbreak and ashed ground are left alone this week (no beat needs them;
noted for week seven).

**7. Arrivals toward B34** (45 by day 50; 28 at the end of week five on every route, measured, against a cap of 40). Week
six brings five: the two of O-steam and three at B29 (N6 and two of the skilled), to 33. B34's 45 needs twelve more in week
seven and the arrivals cap raised past 40: week seven's to design.

**8. Sorrel's book (D-254).** Week five's last page falls at `drift_clock` 672 (840 h). While `book_given` holds, a page a
story day on `clear_clock` 534, 558, 582, 606, 630 and 654 (the mornings of days 37 to 42), each a little at odds with
the day before. No page mentions the old man, a hand held out, or a wrist.

## Finite pools: nothing progress needs can run out

Owner direction, binding: no finite resource can lock a careless player out of content or progress. The rule as week five:
**every store a gate or a required build reads has a maker that never runs out**; the season's pools feed only things the
story does not wait on.

| Finite pool | Filled by | Drawn by | What reads it | Lock possible? |
|---|---|---|---|---|
| `frost_left` (+168) | X1, through a one-hour standing | `frost` (1 an hour) | nothing: it times the beds' chore | no: machinery |
| `grow_left` (+168) | X1, the same | `beds` | nothing: optional food | no |
| `deer_down` (+12) | X1, the same | `hunt_deer` | nothing | no: an optional gift |
| `post_frost_left` (150) | B26 | `post_frost` | nothing: it times the post's chore | no: machinery |
| `roofs_clear_left`, `track_clear_left` (1 each) | X1 | `roofs_clear`, `track_clear` | nothing | no: machinery |
| `mend` (48) | B28 | `mending`, `dress_wound` | the chip `laid_up`; X11 reads `mend_clock`, never `mend` | no: X11 waits on a clock |

| Store progress takes this week | Taken by (required) | Its makers | Optional takers |
|---|---|---|---|
| charwood | P6 (36), P7 (40) | the Ashwood walks, the upkeep line, uncapped | `hang_torch` |
| stakes | P6 (24) | the stakes cards, uncapped | |
| cord | P6 (6) | `n4_cord` and the cord cards, uncapped | |
| post stores | P6 (12), the seam walks (B27 waits on five: 10) | the carts, from smoked, uncapped | the hill's walks, the upkeep, the colony's raid |
| stones | P7 (40) | the hill's walks, everyday cards, uncapped | |
| ore | P7 (20) | `dig_ore` and its twin, uncapped; the seam walks' won share | the forge's first iron (B29's offer) |
| cleared | P7 (20) | the clearing cards, uncapped | `bank_post` (the post's rime) |
| `seam_trips` | X4, X6, B27, X10 | every seam walk | none: a count, never drawn |
| chitin | nothing required | the seam walks' won share | `jump_colony` |

Shapes that needed care: **the colony's raid takes post stores**, which progress reads; it takes at the rate preparation
earns, and the carts refill from smoked, whose makers never run out, so a raided lift head is slower, never shut.
**The seam walks fight**; a lost walk spends its post stores and brings nothing back, so B27's count still rises (a walk
counts whether won or lost, as week four's trips did). **The tracker's mending is not a lock**: X11 waits on a clock B28
starts, so a player who never tends the wound gets X11 on time, and tending only shortens the chip.

## Day thirty-six (X1 → B26 ★): will the cage go down?

In the night the wind turns and blows cold toward the burn, and in the morning the sky has thinned to a pale sheet with
a sun in it. Over the far hill, from the yard, a white column stands straight up: the shaft's warm air steaming in the
cold. The walkers lower a lamp on a rope down the shaft and it stops on the roof of an iron cage on chains. With new
rope and charwood they rig the drum, and it turns a hand's width and the hill groans. The player lays both hands on the
lift's stone and moves heat into it, and the cage answers; and the black door, wedged open on the bent bar, goes cold.

### The pull, visit by visit

| Visit | Gap before | What moves the near question | The question the player carries out | Beat |
|---|---|---|---|---|
| 36a | after night 35 | the cold wind; a sun; steam over the hill | (what is the steam?) | X1; side SL42 |
| 36b | 3-9 h | a cage in the shaft | will the cage go down? | X2 (opens); the frost's chip |
| 36c | 3-9 h | the drum turns; the hill groans | | X3 (advances) |
| 36d | 0-9 h | the cage answers; the door goes dead | (down into the dark) | B26 ★ (pays) |

### Timeline

| Visit | The player does | What appears, and the step that opened it | Scene | Line moments |
|---|---|---|---|---|
| 36a (3-5 min) | reads X1; the deer against the beds' reaping; reads SL42 | X1 at 840 h: `clear_two`, the Clear's grade, the refills' standings, the two drains; SL42 at X1 + 1 h | pale sun low over the ridge, hard shadows, rime past the warm ground's edge; a white column over the far hill (map stamp) | l_x1_1 to l_x1_3, l_fiddle_wrapped (SL42) |
| 36b (3-5 min) | reads X2; meets P6 and its order card; meets the frost's chip with its hint dot and no rule offered | X2 at `clear_clock` ≥ 503, once X1: `lift` (P6), its order card, aim_lift; `frosted` at rime ≥ 12 (852 h) | (map stamp: the house on the hill) | l_x2_1, l_x2_2 (X2), l_p6_shown |
| 36c (3-5 min) | reads X3; P6's stages against the carts' post stores; the frost by hand, by rule or left | X3 at P6 stage 3 | | l_x3 (X3) |
| 36d (3-6 min) | taps or has queued **Wake the lift** (A45), shown at P6's last stage with its countdown; reads B26 | A45 ready at `clear_clock` ≥ 508 (848 h, first light of day 36); B26 at its finish | (map: the house's stamp gains the lift) | l_b26_1 to l_b26_4 |

### The Clear, again (fit pass)

**What it is:** the second Clear. **Instance of:** week three's Clear (the turn, a chip and its cures, cards on finite
pools, standings the turn fills) and week five's second Drift (a season come round: its pools refilled by standings on
one-item pools, the last season's leftovers drained, no rule retired). **Fits into:** Clock, Triggers, Standing actions,
Cards, Chips. No season state, no new clock: the season reads `clear_clock`, which has run since B13, offset by 504
(measured: 506.6 at 842.6 h on typical). **New only in two ways:** it is written to row 43 (no order card for either
chore), and its second chore is out at the post, so the season's trouble moves with the town, as the Drift's did.

**What comes back and what is new.** The frost on the beds, the beds' growing and the deer at the warm ground come back
as they were: a returning player meets what they learned in week three, and a rule saved then still fires. New: rime on
the post, and the long sight lines (the steam over the hill from the yard; X12's fire on the road).

| Store | Cap | Drawn | Notes |
|---|---|---|---|
| `frost_left` (week three's) | 168 | never | X1's standing adds 168; `frost` draws 1 an hour, so it ends at 1008 h, the Still's turn |
| `rime` (week three's) | 24 | never (the chip is its face) | `frost` makes 1 an hour |
| `grow_left`, `deer_down` (week three's) | as shipped | yes | X1's standings add 168 and 12 |
| `refill_left` | 1 | never | X1 adds 1; the standing `clear_back` draws it in an hour and adds the three refills |
| `roofs_clear_left`, `track_clear_left` | 1 | never | X1 adds 1 each; each drains its ash store within the hour |
| `post_frost_left` | 150 | never | B26 adds 150; `post_frost` draws 1 an hour, so it ends near the Still's turn on typical |
| `post_rime` | 24 | never (the chip is its face) | `post_frost` makes 0.5 an hour |

| Card / standing | Lane | Opened by | Bar (s) | Takes | Makes | Skill |
|---|---|---|---|---|---|---|
| `clear_back` (standing) | | X1 | | 1 `refill_left` an hour | 168 `frost_left`, 168 `grow_left`, 12 `deer_down` an hour | |
| `roofs_clear` (standing) | | X1 | | 1 `roofs_clear_left` an hour | drains 48 roof ash an hour | |
| `track_clear` (standing) | | X1 | | 1 `track_clear_left` an hour | drains 48 road ash an hour | |
| `post_frost` (standing) | | B26 | | 1 `post_frost_left` an hour | 0.5 post rime an hour | |
| `bank_post` | hands | the chip's first showing | 600 | 4 cleared; drains up to 12 post rime | | Scavenging |
| `{lane}_bank_post` (town card) | every lane | the chip's first showing | 2400 | 4 cleared; drains up to 12 post rime | | |

| Chip | Shows while | Cost (words) | Cure |
|---|---|---|---|
| `frosted` (week three's) | rime ≥ 12 | "beds slower" (as shipped) | `cover_beds`, `{lane}_cover_beds`; **no order card** (D-237): the hint dot, and the player's rule |
| `rimed_post` | post rime ≥ 12 | "the post burns more": `post_upkeep` draws +50% post stores | `bank_post` (hands, cuts in), `{lane}_bank_post`; **no order card**; the hint dot on its first showing |

**The beds.** As week three, and the frost costs the beds a quarter while it shows. Who covers is the decision (any lane,
the hands, or the player's own working from week three); a cover still takes two pelts, the Clear's pelt sink. Two covers
a day under a rule.

**The post.** The frost gets into the post's walls and the crew out there burn more to keep warm. Left alone the chip shows
from about a day after B26 to the Still's turn and the upkeep drinks half again as much of the post's store: the hill's and
the seam's walks are later, never stopped. Banking ash against the walls takes cleared, the store that sat at its cap all
week five, so the chore drains a store that was going to waste. One bank a day under a rule.

**The deer.** Week three's shape, refilled. Nothing waits on them; the herd is a gift.

**What the Clear adds and does not:** no rate raised (week three); both chips lower a rate only while they show.

### The lift (P6) (fit pass)

**What it is:** rigging the iron cage in the shaft with rope and timber, then waking it. **Instance of:** a staged hands
build run by one order card (P5's shape), finished by the player's glowing step (A43's), with A44's countdown on the step.
**Fits into:** Cards, Standing orders, Triggers, Stores. No engine work. Rejected: a lift state or a travel mechanic (the
lift is what opens the trips, which are cards); P6 shown at B25 in week five's span (it would change week five's plays and
readouts after they shipped: D-234's reason); a level row on A45 (D-233).

| Card | Lane | Opened by | Stages | Bar (s) | Takes (each stage) | Pays |
|---|---|---|---|---|---|---|
| `lift` (P6) | hands | X2 | 6 | 2400 | 6 charwood, 4 stakes, 1 cord, 2 post stores | stage 3: X3; stage 6: A45 shown and Camp 21 lifted |
| `wake_lift` (A45) | hands | shown at P6 stage 6 | | 600 | | B26 (glows; story, no odds) |

P6's order card: "when charwood reaches 12, work on the lift". Totals: 36 charwood, 24 stakes, 6 cord, 12 post stores, 4 h
of hands. **Why from banked stores:** charwood 36, stakes 36 and post stores 36 sat at their caps at the end of week five on
every route, and cord at 10-11 of 12 (measured), so P6 is bound by hands time alone and the beat by A45's morning: the
week's first day has a build that empties three stores that were wasting, and B26 lands in its band on every route.

### The beats

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| X1 | 36a | 840 h (`after_time` 3 024 000 s) | In the night the wind turns and blows cold, toward the burn. In the morning the sky is thin and pale and there is a sun in it, low, and real shadows on the ash. Over the far hill a white column stands straight up into the cold: the warm air out of the shaft, steaming. | up · none · wonder · none · PC · none · th-burn middle |
| X2 | 36b | `clear_clock` ≥ 503, once X1 | The walkers lower a lamp on a rope down the shaft. Twenty fathoms down it stops on something: the roof of an iron cage hanging on chains, and the chains run up into the dark to a drum set in the shaft wall. In the cage is a lever, its grip worn bright. | down · none · dread · none · PC, N5 · opens C-promise-42 · th-burn middle |
| X3 | 36c | P6 stage 3 | With the new rope wound on and four of them leaning on the bar, the drum turns a hand's width, the chains shriek, the whole hill groans under their feet, and the drum sticks fast. Martin sits down hard in the ash and stays there. | down · none · wry · none · PC · advances C-promise-42 · th-burn middle |
| B26 ★ | 36d | A45 finished, B25, X1 | As `spine.md`. The player lays both hands on the stone set in the drum's housing and moves heat into it, and the cage below answers: the lever lies over by itself and the chains take the weight. The black door, wedged open on the bent bar, goes cold to the touch. Laid in the hollow afterwards, the wrist does nothing. The tracker tries it with charcoal; nothing. Down in the warm dark the cage stops at a floor, and beyond it the rock is lit red. | as `beats.yaml` (up · yes_but · wonder · option · PC · advances C-promise-7 · th-seams start), and pays C-promise-42 |

**Mechanically:** X1 is a trigger at 3 024 000 s (`season = true`) whose outcome unlocks `clear_two`, `clear_back`,
`roofs_clear`, `track_clear`, adds `refill_left` 1, `roofs_clear_left` 1 and `track_clear_left` 1, and nothing else (the
beds' chip arrives on its own store). X2 shows P6 and its order card. X3 is a line. B26's outcome: `r3_clock` (hidden,
D-138's region clock shape, D-241), `walk_seams` and its twins, `seam_trips`, `post_frost_left` 150 and `post_frost`, the
post's chip and cures (they wait for the chip), the map's lift stamp, `e_days_10`, aim_seams, Lucy's jobs' countdown, and
feature `ward_spent`. B26 takes nothing: its cost is the door (the field is "option"), and nothing in play ever needed the
door again (A44 is capped and done). A save rebased past 840 h when week six ships gets X1 at the rebase instant.

**B26's must-nots:** the door going dead is shown (the wrist does nothing), never explained; no line says the ward moved,
was spent or went into the lift; no line says the player is sorry, or that anything was lost; the red below is "lit red",
nothing more.

### Side layer (day thirty-six)

| Id | Kind | Thread | Gate | What happens (facts) | Decision or spend |
|---|---|---|---|---|---|
| SL42 | thread | th-town | X1 + 1 h | The fiddler wraps the fiddle back in its cloth as the wind turns, ties it, and gives it to his wife to keep. Nobody asks him to play. | (none of its own: it shares 36a with X1's deer against the beds) |

SL42 answers SL37 without saying so: he played while the wind was warm; the cold wind ends it, by his own rule.

## Day thirty-seven (B26 → B27): who lives down there?

The walkers go down in the cage and walk the galleries, and dig. Pale woodlice the size of cats graze the crust round the
vents in hundreds, blind, and turn together toward a lamp; the walker puts the lamp out and stands in the dark while
they go over his boots. On the second night of the cold they come up the shaft toward the lamps at the top. In the warm
mud of a far gallery there are bare footprints, small and large, going down, and the smell of fish cooking; and deep in a
gallery a voice says names, one after another, slowly, and doesn't stop.

### The pull, visit by visit

| Visit | Gap before | What moves the near question | The question the player carries out | Beat |
|---|---|---|---|---|
| 36e | 3-9 h | the first walk down; the crawlers | (what else is down there?) | X4 |
| 37a | 3-9 h | the post's rime; a job | | the post's chip |
| 37b | 3-9 h | bare footprints; fish cooking | who lives down there? | X6 (opens); side SL43 |
| 37c | 3-9 h | the lamps at the lift head in the cold night | | X5 (night 37) |
| 37d | 3-9 h | names said in the dark | | X7 (advances) |
| 38a | 0-9 h | the Warm | (what do they do with the names?) | B27 (pays) |

### Timeline

| Visit | The player does | What appears, and the step that opened it | Scene | Line moments |
|---|---|---|---|---|
| 36e (3-5 min) | reads X4; the seam walks against the hill's walks and the carts; meets `dig_ore` | X4 at `seam_trips` ≥ 1: `dig_ore` and its twins, `ore`, `e_crawler` | (map stamp: the lift) | l_x4_1, l_x4_2 (X4) |
| 37a (3-5 min) | meets the post's chip with its hint dot; banks the post by hand, writes the rule or leaves it; answers a job | `rimed_post` at post rime ≥ 12 (about B26 + 24 h); `j_lift_bell` on the countdown | | (chip line); l_j_lift_bell |
| 37b (3-5 min) | reads X6; the ore against the post's store; reads SL43 | X6 at `seam_trips` ≥ 3; SL43 at `clear_clock` ≥ 540, once X1 | (map stamp) | l_x6_1, l_x6_2 (X6), l_deer_back (SL43) |
| 37c (3-5 min) | reads X5; meets the lift head's raid and **Hang a torch**; the jump's second target | X5 at `clear_clock` ≥ 549 (night 37), once B26: `colony_lift`, `hang_torch`, `jump_colony` (once the first chitin is held) | night grade, cold and clear, stars; the hill a dark shape with lamps at its top | l_x5_1, l_x5_2 (X5) |
| 37d (3-5 min) | reads X7; the seam walks' share | X7 at `r3_clock` ≥ 30, once X6 | | l_x7_1, l_x7_2 (X7) |
| 38a (3-6 min) | reads B27; meets the Warm's page | B27 at `seam_trips` ≥ 5, `r3_clock` ≥ 36, once X7: `e_warm`, aim_pipe's lead (X8 follows) | (map: a gallery stamp) | l_b27_1 to l_b27_5 |

### The seams as a region (fit pass)

**What it is:** R3, under the hill, reached by the lift. **Instance of:** week four's R2 (a region opened by a beat, its
threats on a region clock store, trips as uncapped cards with inputs and a count store, finds as triggers on the count).
**Fits into:** Regions (a clock store, D-138: no region state), Cards (trips: `design/cards/banked-time.txt`, "BANKED TIME"),
Triggers, Combat (a fighting trip: FightDef on the trip's card, the hands' side), Knowledge. No engine work. Rejected: a
region state; a lift-crossing mechanic (the cage is the trip card's site, nothing more); a side made of who goes (D-242:
week seven's).

| Store | Cap | Drawn | Notes |
|---|---|---|---|
| `r3_clock` | 8760 | never | hidden, +1 an hour from B26; the R3 roster's steps and B27, B28's ready hours read it |
| `seam_trips` | 8760 | never | every seam walk adds 1, won or lost, hands or town |
| `ore` | 12 (24 from Camp 22) | yes | seam iron, dug |
| `chitin` | 12 | yes | crawler shell, from a won walk: the colony's link |

| Card | Lane | Opened by | Bar (s) | Takes | Makes | Skill / fight |
|---|---|---|---|---|---|---|
| `walk_seams` | hands | B26 | 7200 | 2 post stores | won: 2 ore, 1 chitin; `seam_trips` +1 either way | Wayfinding (360 XP an hour); fights `crawler` (hands side), lost: nothing back |
| `{lane}_walk_seams` (town card) | every lane | B26 | 28800 | 2 post stores | 2 ore, 1 chitin; `seam_trips` +1 | does not fight: the town keeps to the galleries the walker has learned (no town card fights yet; a fighting twin waits for who goes) |
| `dig_ore` | hands | X4 | 1800 | | 1 ore | Scavenging |
| `{lane}_dig_ore` (town card) | every lane | X4 | 7200 | | 1 ore | |

**Why Scavenging digs:** no new skills (`regions.md`); R3's "Mining" is a method, and Scavenging is the skill that
already digs (ruins, cellars, Chequer works). **Why Wayfinding walks:** the walks are the network's, as the hill's were.

| Threat | Base | Step |
|---|---|---|
| `crawler` (R3, a walk's fight) | 10 (placeholder: the hands' side at Melee 21 wins about two in three) | +25% at `r3_clock` ≥ 96 (`t_crawler_step`; days 1-6 of R3 end there) |

A lost walk spent its post stores and brings nothing back; it never takes a person and never a hurt (the hands' hurt
chip stays the lone wolf's). Odds unknown until the first walk; the page (`e_crawler`) is written at X4 with its numbers
from then.

### The colony at the lift head (fit pass)

**What it is:** the crawlers, drawn by the lamps, coming up the shaft at night to the lift head, where the post's store
for the lift crew is kept. **Instance of:** a standing fight on a group threat (the pack's, D-225), its losses taking a
store (the line's, which takes post stores), with a card that holds its side while it runs (the tracker's and the dust's
shape) and a working whose chain resolves its due fights (the jump, D-225). **Fits into:** Combat, Spells, Standing
actions, Stores, the Chronicle. No engine work.

| Standing fight | Side | Threat | Fights an hour | On a loss | Tally |
|---|---|---|---|---|---|
| `colony_lift` (from X5) | `lift` | `colony` (a group of 8, base 10, placeholder) | 1 | 1 post store | `lift_fought`, `lift_lost`, `colony_chained` |

| What holds the `lift` side | How | Opened by |
|---|---|---|
| `hang_torch` (hands 900 s, town twin 3600 s; 1 charwood) | holds the side +200% while it runs: a charwood torch set burning in a side gallery draws the colony off the lamps | X5 |
| `jump_colony` (a `[[workings]]` row: heat into heat, link `piece`, 1 chitin; hands 1200 s) | its chain resolves up to 3 of the colony's due fights, each won, each its own line | X5, once chitin is held |
| nothing else | an unheld lift head loses about one fight in two | |

**Why charwood for the torch:** it burns hot, it is the store most wasted at the end of week five (100% of its making lost
on an 8 h absence, measured), and its makers never run out, so the preparation is uncapped. **The jump on the colony:**
the same working the player has (the owner's call: made from parts), a piece of the target as its link; its reach shown on
the card before the tap, from the table and Arcana's finds; chance never sets the length.

### Lucy's jobs (fit pass)

As weeks four and five (D-133, D-144): offers of no kind whose yes queues a hands one-off sized to its time; a no costs
nothing and has its own line; on `ask_wait`'s countdown after the last answer. From B26.

| Id | Lucy: somebody has to... (facts) | Yes: the job (hands, bar) and its one-off | Shown |
|---|---|---|---|
| `j_lift_bell` | hang a bell at the lift head so the crew know when the cage moves | `lift_bell` (900 s): 2 ore | from B26, on the countdown |
| `j_pit_cover` | lay a cover over the shaft's mouth at night | `pit_cover` (1200 s): 3 cleared | after `j_lift_bell` |
| `j_trench` | dig the pipe's trench across the yard | `trench` (1200 s): 3 stones | after `j_pit_cover`; waits for X8 |
| `j_tracker_water` | carry water up to the tracker | `carry_water` (600 s): drains 8 `mend` | after `j_trench`, the last; waits for B28 |

Each no has its own line; she finds someone, never who. No job is dangerous in the numbers.

### The beats

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| X4 | 36e | `seam_trips` ≥ 1 | Down in the galleries the walker's lamp shows the floor moving: pale woodlice the size of cats, hundreds, grazing the crust round a vent. Blind. They turn toward the lamp all at once. The walker puts it out and stands in the dark while they go over his boots, and lights it again when they've gone. | down · none · dread · none · PC · none · th-seams middle |
| X5 | 37c | `clear_clock` ≥ 549 (night 37), once B26 | In the cold night the crawlers come up the shaft toward the lamps at the lift head, up the chains and the walls, and the crew at the house throw the lamps down the shaft to draw them back, and lose a sack of the post's stores in the dark. | down · none · grim · stores · PC · none · th-seams middle |
| X6 | 37b | `seam_trips` ≥ 3 | In the warm mud of a far gallery, bare footprints, small and large, going down, and a smell of fish cooking somewhere below. | up · none · wonder · none · PC · opens C-promise-43 · th-seams middle |
| X7 | 37d | `r3_clock` ≥ 30, once X6 | Deep in a gallery a voice is saying names, one after another, slowly, without stopping. The walkers count past forty and come back up. | up · none · dread · none · PC · advances C-promise-43 · th-seams middle |
| B27 | 38a | `seam_trips` ≥ 5, `r3_clock` ≥ 36, X7 | As `spine.md`. At a hot spring in a long gallery live a people who call themselves the Warm. They burn their dead as the town does. At the lip of a crack in the gallery floor, warm air coming up it, generations of names are scratched into the rock, and an old woman reads them out and says each one down into the crack. They won't trade: not food, not iron, not a knife. Asked whose a name was, even the name just said, they give the name, and nothing else, and don't find the question strange. The bedesman listens to all of it and says nothing on the way back up. | as `beats.yaml` (down · no · wonder · time · PC, N4 · opens C-promise-17, advances C-promise-3, C-promise-4, C-promise-11 · th-seams middle), and pays C-promise-43 |

**Mechanically:** X4 is a trigger on `seam_trips` ≥ 1 and unlocks the digging and the crawler's page. X5 opens the lift
head's fight, the torch, the colony's working (its card shown once chitin ≥ 1, plan item 4) and starts the night grade
(`clear_clock` 549 to 558, a hidden clock the scene reads; the morning ends it). X6 and X7 are lines. B27's outcome writes
`e_warm` (a people page: what they do, never a fight, never odds), starts `pipe_clock` (hidden) for day thirty-eight, and
unlocks feature `warm_met`. Its cost is the walk ("time").

**B27's must-nots:** no line says what saying a name into the crack does; no line says the names are the dead's faces,
memories or anything but names; no line uses "pray", "god", "warmth" as a power, "Old Warmth", or the bedesman's taboo;
the old woman reads and says, nothing more; "they give the name, and nothing else" is shown in one exchange, never
summarised as a rule; no line explains the bedesman's silence.

### Side layer (day thirty-seven)

| Id | Kind | Thread | Gate | What happens (facts) | Decision or spend |
|---|---|---|---|---|---|
| SL43 | find | th-survive | `clear_clock` ≥ 540, once X1 | The herd is back at the warm ground's edge in the mornings, as at this time before, the young ones from last time grown. | the deer hunt against the beds and the seam walks (its odds on the card, known since week three) |

## Day thirty-eight (B27 → B28): what does the stone thing guard?

In the rock of a side gallery the walkers find a run of glass pipe, thick as a thigh, warm, broken off at one end, running
back into the rock. Lucy taps it with a knuckle and says that if heat comes up a shaft it can come up a pipe, and somebody
has to dig the trench. At the mouth of another gallery stands a tall stone frame with bone joints and a lantern for a head,
not moving, and its head turns to follow a walker's lamp past. A walker who goes too near is set back down outside the
mouth like a dropped tool, unhurt. A pair from the north come down to the town, having walked toward the steam.

### The pull, visit by visit

| Visit | Gap before | What moves the near question | The question the player carries out | Beat |
|---|---|---|---|---|
| 38b | 3-9 h | glass pipe in the rock; Lucy's trench | (will the heat come up?) | X8; P7 shown |
| 38c | 3-9 h | a stone frame with a lantern head | what does the stone thing guard? | X9 (opens); side SL44 |
| 38d | 3-9 h | the pair from the north | | O-steam |
| 39a | 3-9 h | a walker set down like a dropped tool | | X10 (advances); A47 shown |
| 39b | 0-9 h | into the gallery | (and the tracker?) | B28 (pays) |

### Timeline

| Visit | The player does | What appears, and the step that opened it | Scene | Line moments |
|---|---|---|---|---|
| 38b (3-5 min) | reads X8; meets P7 (its order card under the stones line); the digging against the seam walks | X8 at `pipe_clock` ≥ 4, once B27: `forge_pipe` (P7), its order card, aim_pipe | (map stamp: a gallery) | l_x8_1, l_x8_2 (X8), l_p7_shown |
| 38c (3-5 min) | reads X9; reads SL44; a P7 stage | X9 at `r3_clock` ≥ 48, once B27; SL44 at `pipe_clock` ≥ 8 | | l_x9_1, l_x9_2 (X9), l_bedesman_down (SL44) |
| 38d (3-5 min) | answers **O-steam**, or the kind's rule has | O-steam at `meals` ≥ 560, `pipe_clock` ≥ 10 | two figures at the wall in the cold (map: the road) | l_steam_1, l_steam_2 |
| 39a (3-5 min) | reads X10; meets **Go into the gallery** (A47), shown unready with its countdown | X10 at `seam_trips` ≥ 6, once X9 and `r3_clock` ≥ 56: A47 shown | | l_x10 (X10) |
| 39b (3-6 min) | taps or has queued A47; reads B28; meets the tracker's mending | A47 ready at `r3_clock` ≥ 64; B28 at its finish: `mend`, `mending`, `laid_up`, `dress_wound` | night grade in the shaft's mouth only: the cage coming up, lamps (the scene's yard stays the day's) | l_b28_1 to l_b28_5 |

### The pipe (P7) (fit pass)

**What it is:** seam heat piped up to town in Chequer glass, for a forge: the town's long goal for the week. **Instance
of:** a staged hands build run by one order card (P5's shape), its stages taking the town's stores and the region's, finished
by the player's glowing step (A43's), with a morning countdown (A44's). **Fits into:** Cards, Standing orders, Triggers,
Stores, People (tiers). No engine work. Rejected: a forge system (a forge is a building whose cards come at B29, week
seven's to grow); P7's stages taking smoked (the forge feeds nobody); a level row on A48 (D-233).

| Card | Lane | Opened by | Stages | Bar (s) | Takes (each stage) | Pays |
|---|---|---|---|---|---|---|
| `forge_pipe` (P7) | hands | X8 | 10 | 3600 | 4 stones, 2 ore, 4 charwood, 2 cleared | stage 5: X12 (with `mend_clock` 30); stage 8: X13 (with `mend_clock` 36); stage 10: Camp 22 lifted, A48 shown |
| `bind_forge` (A48) | hands | shown at P7 stage 10 | | 600 | | B29 (glows; story, no odds) | Spellcraft |

P7's order card: "when ore reaches 4, work on the pipe". Totals: 40 stones, 20 ore, 40 charwood, 20 cleared, 10 h of hands.
**Why ten stages:** shown about 897 h on typical and done about 960 h (B29's band, 960-984); what binds is ore (dug at the
route's share against the seam walks and the post's store) and stones (18 at cap, 24 from Camp 21, refilled by the hill's
walks), so the digging share is what moves the forge. A48 waits on the morning of day 41 (`clear_clock` ≥ 630, 966 h).

### The keepers (fit pass)

**What it is:** Chequer constructs guarding a keel gallery: met as a sight (X9), a warning (X10), and then the story's
expedition (B28). **Instance of:** a glowing story step whose finish is the beat (B20's A39: a chosen expedition, told,
costing nothing banked), led in by two lines and shown unready with its countdown. **Fits into:** Cards, Triggers,
Knowledge (`e_keeper`, a page with no odds). No engine work, no fight: the keepers are never a threat the player fights this
week (`creatures.md`: they attack anyone near a keel who is not a holder; the town has no side that could win, and a fight
card with odds would make the beat roll). Rejected: a fight card against keepers (a beat never rolls); a gallery the walks
can enter (the gallery is B30's, week seven).

| Card | Lane | Opened by | Bar (s) | Takes | Pays |
|---|---|---|---|---|---|
| `into_gallery` (A47) | hands | shown at X10, ready at `r3_clock` ≥ 64 | 1200 | nothing (so its face draws the countdown) | B28 (glows; story, no odds) |

### O-steam (fit pass)

**What it is:** two people from the north road who saw the steam over the hill in the clear air and walked toward it.
**Instance of:** week four's arrivals (D-145's `work` kind: roles food and build, D-147's lasting halves, the table's cost +1
an hour). **Fits into:** Offers (the kind's rule answers it), Triggers, Stores (arrivals), People (`told = line`). No
engine work.

| Offer | Shown | Answers | Each answer |
|---|---|---|---|
| O-steam (kind `work`) | `meals` ≥ 560, `pipe_clock` ≥ 10 | **To the food** / **To the building** | both join (n27, n28, arrivals +2); their first task by the answer (the beds and the reaping, or the digging and the pipe); keeps for good the beds ×1.10 or all digging (`dig_ore` and its twins) ×1.10; the table +1 an hour |

- **n27**, a woman of forty who cut peat in the north and talks about the cold as if it were a neighbour. **n28**, her
  husband, older, who walks with a hand on her shoulder in the dark and sees well enough by day. Names by code
  (`content/team/tools/draw_names.py`, `LATER`, drawn on after n25 in the same stream): n27 Sybil, n28 Ralph. Light tier: no
  backstory past the peat and the walk.

### The beats

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| X8 | 38b | `pipe_clock` ≥ 4, once B27 | In the rock of a side gallery, a run of glass pipe as thick as a thigh, warm to the hand, broken off at one end and running back into the rock. Lucy taps it with a knuckle and says that if heat comes up a shaft it can come up a pipe, and somebody has to dig the trench. | up · yes · wry · none · PC, N1 · none · th-seams middle |
| X9 | 38c | `r3_clock` ≥ 48, once B27 | At the mouth of a side gallery stands a tall frame of dressed stone with bone at the joints and a lantern for a head, lit, not moving. As a walker passes with a lamp, the head turns and follows the lamp all the way past. | down · none · dread · none · PC · opens C-promise-44 · th-seams middle |
| X10 | 39a | `seam_trips` ≥ 6, once X9 and `r3_clock` ≥ 56 | A walker goes in past the stone thing to look. He comes back out backwards, lifted and set down outside the mouth on his feet like a dropped tool, and the stone thing goes back to standing. He says it didn't hurt at all. | up · none · wry · none · PC · advances C-promise-44 · th-seams middle |
| B28 | 39b | A47 finished | As `spine.md`. The player goes into the gallery with the tracker and two of the walkers. The stone things come out of the dark and go for all three of them, and step round the player the way a clerk steps round a crate with a docket on it; one has a slate, and scratches a mark on it each time it steps round. They are driven out with the tracker over a walker's shoulder, and carried up the shaft in the cage. | as `beats.yaml` (down · no_and · dread · people · PC · advances C-promise-1 · th-self middle), moves gains N5, and pays C-promise-44 |

**Mechanically:** X8 shows P7 and its order card. X9 and X10 are lines; X10 shows A47. B28's outcome writes `e_keeper` (a
page: the frame, the lantern head, the slate; no odds), adds `mend` 48, opens `mending`, the chip `laid_up` and its cure,
starts `mend_clock` (hidden) for X11, and gives Lucy's last job its gate. Its cost is the tracker's two days ("people").

**B28's must-nots:** nothing says why the keepers step round the player; "filed", "docket" and "clerk" appear only as the
simile, once; the slate's mark is a mark, never a tally of anything, never matched to the player's wrist; no gore, no
blood named; the tracker is hurt, never "dying"; no line says the player could have stopped it.

### Side layer (day thirty-eight)

| Id | Kind | Thread | Gate | What happens (facts) | Decision or spend |
|---|---|---|---|---|---|
| SL44 | thread | th-faith | `pipe_clock` ≥ 8 | At the next burning the bedesman says the words, and when he comes to the names he stops, and stands a while, and says them, and goes home without eating. | (none of its own: it shares 38c with X9 and a P7 stage) |

SL44 is B27's "N4 goes quiet", one burning later. No line says what he thinks; no line names the Warm.

## Day thirty-nine (B28 → night 42): who keeps the fire on the road?

The tracker is laid up by the hall fire and Lucy has someone sit with them. Far up the north road, in the clear cold, a
small fire burns where nobody lives, and the next night it is closer. Lucy walks a pot of stew out to it and leaves it; in
the morning the pot is back at the gate, scrubbed, with a word written in its soot that nobody can read. The tracker sits
up and asks for the line's tally, and says they'll walk the line again but they won't go down. The pipe's first heat
comes up into the forge pit, and the player binds it, and the forge is lit on the seam. The skilled come in with the
people from the fire: an old man among them, stronger than the player, who looks at the player's wrist and says nothing,
and holds his hand out to Sorrel. The new smith picks up the short-legged stool and says they'll have it level by morning.

### The pull, visit by visit

| Visit | Gap before | What moves the near question | The question the player carries out | Beat |
|---|---|---|---|---|
| 39c | 3-9 h | the tracker laid up | (who tends them?) | the mending; a job |
| 39d-40a | 3-9 h each | P7's stages; the post; the colony | | side SL45 |
| 40b | 3-9 h | the tracker sits up | | X11 |
| 40c | 3-9 h | a fire far up the road | who keeps the fire on the road? | X12 (opens) |
| 40d-41a | 3-9 h each | P7's stages; Camp 22; finds | | side SL46 |
| 41b | 3-9 h | the pot back, scrubbed, a word in the soot | | X13 (advances) |
| 41c | 0-9 h | the forge lit; the old man | (what does he know?) | B29 (pays) |
| 41d | 3-9 h | the smith's first iron | | O-first-iron |
| 42a | 3-9 h | the stool | will the stool sit level? | X14 (opens, the night's list) |
| 42b-42c | 3-9 h each | levels, the line, the chores | | |
| 42d | 0-6 h | night 42; the stool rocks the other way | (week seven) | X15 (pays) |

### Timeline

| Visit | The player does | What appears, and the step that opened it | Scene | Line moments |
|---|---|---|---|---|
| 39c (3-5 min) | meets the chip `laid_up`; tends by hand, writes a rule or leaves it; the line without its tracker; answers a job | B28's outcome; `j_tracker_water` on the countdown | the tracker by the hall fire (transient `fire:laid_up`) | (chip line), l_j_tracker_water |
| 39d-40a (3-5 min each) | P7's stages against the digging and the seam walks; the torch against the raid; reads SL45 | SL45 at `mend_clock` ≥ 12 | | l_burners_trade (SL45); find lines |
| 40b (3-5 min) | reads X11; the tracker back on the line or not | X11 at `mend_clock` ≥ 24 | the tracker on the hall step with a stick | l_x11 (X11) |
| 40c (3-5 min) | reads X12; P7 against the post's store | X12 at P7 stage 5 and `mend_clock` ≥ 30 | (lines only: the fire is not a map place) | l_x12_1, l_x12_2 (X12) |
| 40d-41a (3-5 min each) | P7's stages; Camp 22; finds; reads SL46 | Camp 22 at P7's finish; SL46 at `clear_clock` ≥ 610, once X1 | | l_camp_22; l_starlight (SL46) |
| 41b (3-5 min) | reads X13 | X13 at P7 stage 8 and `mend_clock` ≥ 36 | the pot on the gate post, scrubbed (journal sketch, not the scene) | l_x13_1, l_x13_2 (X13) |
| 41c (3-6 min) | taps or has queued **Bind the heat** (A48), shown at P7's last stage; reads B29 | A48 ready at `clear_clock` ≥ 630 (966 h); B29 at its finish | the forge's glow in the yard; new figures at the fire | l_b29_1 to l_b29_6 |
| 41d (3-5 min) | answers **O-first-iron** | O-first-iron at B29 + 2 h | the smith at the forge (transient `forge:first`) | l_first_iron_ask, each answer's line |
| 42a (3-5 min) | reads X14 | X14 at B29 + 8 h | the smith carrying the stool across the yard | l_x14 (X14) |
| 42b-42c (3-5 min each) | the line's share for week seven; the chores; levels | | | |
| 42d (3-5 min) | reads X15; the week's end card | dusk 42 at save time ≥ 1002 h; X15 at dusk, once X14 | night grade, cold, stars, rime on everything; the stool by the fire | l_night_42, l_x15_1, l_x15_2 |

### The tracker's mending (fit pass)

**What it is:** B28's cost made a thing the player can see and act on: the tracker laid up for about two days, nursed or
not. **Instance of:** a chip with a cure in reach (the hands' hurt chip from B7, C5: shows while a store holds, heals over
hours by itself, faster with a cure card), its store filled by a beat's outcome and drained by a standing (the visitor's
drain shape). **Fits into:** Chips, Cards, Standing actions, Combat (a chip effect on a side's strength, as modifiers are).
No engine work. Rejected: a lane slowed by name (a chip's effect must name its target at authoring, and the tracker is
whoever the save cast; the line is what the tracker's card holds, so the line is what goes blind); a Leave and a rejoin
(a leave is for good: `design/people/leaves.txt`); a death (notables never die).

| Store | Cap | Drawn | Notes |
|---|---|---|---|
| `mend` | 48 | yes | B28 adds 48; `mending` draws 1 an hour; the cure draws 8 |
| `mend_clock` | 8760 | never | hidden, +1 an hour from B28; X11 and SL45 read it |

| Card / standing | Lane | Opened by | Bar (s) | Takes | Makes |
|---|---|---|---|---|---|
| `mending` (standing) | | B28 | | 1 `mend` an hour | |
| `dress_wound` | hands | B28 | 600 | 2 roots; drains up to 8 `mend` | |
| `{lane}_dress_wound` (town card) | every lane | B28 | 2400 | 2 roots; drains up to 8 `mend` | |

| Chip | Shows while | Cost (words) | Cure |
|---|---|---|---|
| `laid_up` | `mend` ≥ 1 | "nobody reads the tracks": the line's side −50% | `dress_wound`, `{lane}_dress_wound`; no order card; the hint dot |

Unaided, the chip shows 48 h (B28 to about day 41); one dressing a day under a rule takes it to about 26 h. Roots are
the spend (only a pot draws a stew store): roots lost most of their making on a long absence at the end of week five
(measured), so tending draws on a store with room. X11
waits on `mend_clock`, never on `mend`, so the story never waits on the care.

### The forge and esteem (fit pass)

**What it is:** the forge lit on the seam heat, esteem tier met, the skilled arriving with N6, and N7 rising.
**Instance of:** a joint project that opens a tier (P2's belonging: `beats.yaml`, P7 `opens: {tier: esteem}`), a fixed
notable joining by a beat's outcome (N4 at B21), a role cast from per-lane counts (N5 at B22, plan item 3's `casts`), and a
two-answer offer of no kind whose answers are each a lasting modifier (D-147's halves). **Fits into:** People, Offers,
Modifiers, Unlocks. No engine work.

**N6 joins** at B29's instant: a fixed person (`cast.md`: Thompson), lane `n26`, his first work the forge's (his card is
week seven's: he teaches at B31). **The skilled:** two more, told by line (arrivals +2, a group lane's join as week four's
crews). **N7 is cast** (D-248) among single lanes (never a group, never a lane already cast): the most `{lane}_dig_ore`
completions at B29's instant; with none or a tie, the most `{lane}_walk_seams`; then the earliest to join. B29's outcome
unlocks `smith_<lane>`, the lane's label becomes "the smith" (`later_labels`), and every line from B29 names them `{smith}`.
Rejected: a fixed smith (on a route where that lane never dug, "the one who'd dug the most iron" would be false).

| Offer | Shown | Answers | Each answer |
|---|---|---|---|
| O-first-iron (no kind; `{smith}` asks) | B29 + 2 h | **Pins for the carts** / **A gate for the cage** | shows a hands one-off at the forge, `iron_pins` or `iron_gate` (3600 s, 4 ore, 4 charwood; the player works the bellows for the smith), whose completion keeps for good `line` +100% (sourced `iron_pins`) or `lift` +100% (sourced `iron_gate`) |

Both answers move one fight against another, and each keeps a sourced entry on the side's strength (`docs/adding-content.md`,
item 4). The chronicle names the answer. Rejected: a forge card list opened at B29 (the forge's work is week seven's: P8's
inputs and N6's teaching), a choice of three (two is the shape every offer keeps).

### The beats

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| X11 | 40b | `mend_clock` ≥ 24 | The tracker sits up by the fire, bandaged to the shoulder, and asks how many carts the cats took while they were down. Told, the tracker says they'll walk the line again tomorrow, and that they won't go down the shaft again, and nobody argues. | up · none · warm · none · N5 · none · th-survive middle |
| X12 | 40c | P7 stage 5, `mend_clock` ≥ 30 | In the clear cold, far up the north road where nobody lives, a small fire, a point of light. The next night it is there again, closer. | down · none · dread · none · PC, N1 · opens C-promise-45 · th-town middle |
| X13 | 41b | P7 stage 8, `mend_clock` ≥ 36 | Lucy walks a pot of stew out to the fire and leaves it on a stone and comes back. In the morning the pot is on the gate post, scrubbed, and written in the soot on its bottom is a word, in letters nobody can read. | down · none · wry · none · N1 · advances C-promise-45 · th-town middle |
| B29 | 41c | A48 finished | As `spine.md`. The player lays both hands on the glass where it comes up into the forge pit and binds the heat into the hearthstone, and the forge comes up red and stays red. That evening the people from the road walk in: a glazier, a woman who works lead, and an old man in a good coat gone thin, who is stronger at it than the player; anyone who has the trick can tell. He looks at the player's wrist and says nothing. He holds his hand out to Sorrel; Sorrel looks at it and doesn't take it, and he looks at Sorrel a while. Lucy looks him up and down. The one who dug the most iron stands at the forge as if they had always meant to. | as `beats.yaml` (up · yes_but · warm · stores · N6, N7, N1, N3, PC · opens C-promise-12, advances C-promise-1, C-promise-2, C-promise-10 · th-mentor start), and pays C-promise-45 |
| X14 | 42a | B29 + 8 h | `{smith}` picks up the short-legged stool by the hall fire, turns it over, and says they'll have it level by morning. | up · none · wry · none · N7 · opens C-promise-46 · th-town middle |
| X15 | 42d | dusk 42, once X14 | Night 42, the Clear's last, rime on everything and the stars out. The stool is back by the fire with an iron foot on its short leg, and it rocks the other way. `{smith}` stands looking at it. | down · none · wry · none · N7, PC · pays C-promise-46 · th-town middle |

**Mechanically:** X11 to X13 are lines on clocks and stages. B29's outcome: `tier` esteem, N6's join (`n26`, mix
`town:camp`, `whereabouts`), the skilled's join, the cast (`smith`), O-first-iron's gate, `e_days_10`'s B29 note, and
feature `forge_lit`; its cost is P7's stores ("stores"). X14 is a trigger on `forge_clock` ≥ 8 (hidden, started by B29).
X15 is week six's last beat; its feature `week_six_end` takes the content's one end card when it ships.

**The must-nots for day thirty-nine.** N6 is "an old man" until a line gives his name (the voice pass: `{n26}` once he has
joined); his look at the wrist is a look; no line says he knows the player, knows the mark, was Chequer, or is old past his
looks; "stronger at it than the player" is said once, as what anyone with the trick can tell, never "mage" or "magic";
Sorrel's refusal is a fact without a reason; Lucy "looks him up and down" and says nothing. The word in the soot is
unreadable letters, never script, never Chequer, never matched to anything. The stool: an iron foot, it rocks the other
way, the smith looks; never "again", never a layer, a ruin or the cellar's stool.

### Side layer (day thirty-nine)

| Id | Kind | Thread | Gate | What happens (facts) | Decision or spend |
|---|---|---|---|---|---|
| SL45 | thread | th-town | `mend_clock` ≥ 12 | Marian takes a sack of charcoal down the shaft to trade with the Warm. They take it, and give her nothing for it, and she can't stand it, and goes down again with another sack. | (none of its own: it shares 39d with P7 against the digging) |
| SL46 | find | th-survive | `clear_clock` ≥ 610, once X1 | On the clearest night the hunters go out by starlight and come back with a deer each, which they've never managed in the dark. | the deer hunt's share; the Clear's last deer |

SL45 is the trade lens: the Warm set no price, and that is the price. SL46 is world.md's "starlight hunters": no rate is
raised (the Clear raises none); the line says what happened that night.

## Levels and finds (week six)

Measured at the end of week five on typical (`week-six-numbers.md`): Scavenging 20, Woodcutting 19, Foraging 16, Cooking 17,
Arcana 15, Melee 21, Spellcraft 15, Wayfinding 19; no skill at its phase's top (22). Melee may reach its top this week; a
skill at its top waits for the player's "Push past" click (shipped). Each find sits on the next speed-only level past
typical's measured level, and each also requires a fact of a week-six chapter clock, so it lands inside that chapter's
span and never shifts an earlier chapter's play (D-234's shape). A route already past the level gets it at the fact.

| Skill | Level | Requires | Pays |
|---|---|---|---|
| Wayfinding | 20 | `clear_two`, `r3_clock` ≥ 12 | find: from the top of the hill in the clear air, steam over a second vent far off (the map's `p_far_steam`, unlabelled) |
| Scavenging | 21 | `r3_clock` ≥ 24 | "Dig ore: 25% less time" |
| Foraging | 17 | `clear_two`, `pipe_clock` ≥ 6 | "Reap: 25% less time" |
| Spellcraft | 16 | X5, `pipe_clock` ≥ 12 | "Hang a torch: holds a third more" |
| Arcana | 17 | `jump_colony` held, `forge_clock` ≥ 2 | "The jump: one more" (the colony's reach +1) |

No find names the Warm, a keeper, the old man, the forge's binding, or anything of week seven.

## The Camp

| Level | At (camp items) | Pays |
|---|---|---|
| 21 | 7 200 000, held ("?") since week five (camp measured at 7 199 999.86 at the end of week five); lifted by P6 stage 6 | "Stones hold 24, was 18" (P7 takes 40) |
| 22 | 8 400 000, held ("?") from day thirty-six; lifted by P7's finish (stage 10: a camp level lifts at a card's cap) | "Ore holds 24, was 12" |
| 23 | 9 600 000, held ("?") past week six's content | (week seven) |

## Stated aims

| Aim | Starts at | Intent |
|---|---|---|
| aim_lift | X2 | get the cage moving |
| aim_seams | B26 | see what's down there |
| aim_pipe | X8 | bring the heat up to town |
| aim_mend | B28 | get the tracker back on their feet |

Aims are lines: no season name, no beat. aim_mend gives way at X11.

## The flat check, authored order

Spine and chapter beats from X1, in landing order on typical: X1 up, X2 down, X3 down, B26 up, X4 down, X6 up, X5 down, X7
up, B27 down, X8 up, X9 down, X10 up, B28 down, X11 up, X12 down, X13 down, B29 up, X14 up, X15 down. Across the week's
edge: B25 up, Y14 up, Y15 down, X1 up. Never three turns the same. X3 is down on purpose: an up X3 made two clean yeses
in a row with B25 across the edge, and with X1 and B26 three ups in four. X7 is up on purpose: a voice saying names means
people, not things, and a down X7 ran X5, X7 and B27 three down (the first scratch run flagged it). If the simulator lands
X5 before X6 on a route, the order is X4 down, X5 down, X6 up: still two. Outcomes: B26 yes_but, B27 no, X8 yes, B28
no_and, B29 yes_but (never two clean yes in a row). Registers, in that order: wonder, dread, wry, wonder, dread, wonder,
grim, dread, wonder, wry, dread, wry, dread, warm, dread, wry, warm, wry, wry (never three the same in a row). Costs: none,
none, none, option, none, none, stores, none, time, none, none, none, people, none, none, none, stores, none, none.

**Net:** chapter beats X1 +, X2 −, X3 −, X4 −, X5 −, X6 +, X7 +, X8 +, X9 −, X10 +, X11 +, X12 −, X13 −, X14 +, X15 − = −1;
spine B26 +, B27 −, B28 −, B29 + = 0. The week nets −1 (the flat check counts the chapter beats in the week), so
`week_net_up` raises nothing. The week reads lighter than its net through its texture (the sun, the groaning hill, the
dropped walker, the tracker sitting up, the stool), and its ★ is a wonder.

The near promises: C-promise-42 opened 36b, advanced 36c, paid 36d; C-promise-43 opened 37b, advanced 37d, paid 38a;
C-promise-44 opened 38c, advanced 39a, paid 39b; C-promise-45 opened 40c, advanced 41b, paid 41c; C-promise-46 opened 42a,
paid 42d. Expected flags to accept (D-256): near_untouched on 36a (the cage is found with the walkers' first lowering,
after the turn), 36e and 37c (the footprints come with the third walk; X5's lamps are not the near question), 38b (X8 is
the pipe) and 40b (the fire comes with P7's fifth stage); and thread_no_end for th-town moving from O-burners to X15 (the
acceptance week five carried, moved to the thread's new last entry). Visits with no beat raise nothing. A scratch run of
`flatcheck.py` over `beats.yaml` with this week's lists added raised only these (`week-six-numbers.md`, "Verified").

## Away from the screen

- **Every planned moment plays in full on return:** X1, the chips' first showings, SL42, X2, X3, X4, X5, X6, X7, SL43, X8,
  X9, SL44, O-steam, X10, X11, SL45, X12, SL46, X13, X14, X15, most of P6's and P7's stages and the colony's raids land while
  away on typical; each is revealed in order, one at a time.
- **Per absence:** night 35 → 36a brings X1 and SL42 (the turn's refills and drains are one moment with X1); B26 is A45's
  finish; X4 is the first walk's finish; X5 and the post's chip can share an absence (two); X6, X7, B27 are on their own
  counts and clocks; X8 and P7's card are one; X9 and SL44 can share one (two); O-steam is its own; B28 is A47's finish;
  X11, X12, X13 are a clock and two stages; B29 is A48's, with O-first-iron two hours later (two on an overnight return);
  X14 is 8 h past B29; X15 the dusk. An overnight return bringing four or five things is welcome (owner, 2026-11-24); the
  design never caps one.
- **The 2 AM test:** the chips are answered by rules every tool-using route has written before (a chip condition), never
  offered; the seam walks, the digging and the hill's walks are flows in the mix; P6 and P7 by their order cards; O-steam
  by the kind's rule; the jobs, O-first-iron and the asks in the visit they show, one-offs queued When ready; A45, A47 and
  A48 are glowing steps shown unready with their countdowns and queueable; the raids, the colony and the walks' fights are
  flows; the torch and the dressing are cards a rule can run; the jump on the colony lands the same chain queued as watched.
- **Rebased saves:** a save past 840 h when week six ships gets X1 at the rebase instant; nothing else of week six can be
  past.

## Sharp's floor-bound stretches

Every sharp floor this week falls before the turn. Sharp is held by mornings and the region's clock: B26 by A45's (848 h),
B27 by `r3_clock` 36 (about 884 h on sharp), B28 by A47's `r3_clock` 64 (about 912 h), B29 by A48's (966 h). Between them
sharp has two far goals sharing the town: the seam walks and the digging against the post's store and the carts, and from
X8 the pipe against the colony's raid and the deer. The decide counter keeps the target of every visit with a decision.

## Art

All picked from the packs by `sprite-catalog` first; drawn only where the kit lacks it.

- **Grades:** the Clear (week three's: pale sun, cool and clean, hard shadows, rime past the warm ground's edge) from X1 to
  week seven's turn; nights 37 and 42 (the Clear's night: black, stars, the fire and the forge the only warm points).
- **World layers:** frost on the beds while `frosted` shows (week three's); the steam column over the far hill (a map
  stamp, and a thin layer on the scene's horizon from X1 to the Still's turn: transient `horizon:steam`); the forge's glow
  in the yard from B29 (player-made, warm).
- **Player-made (warm):** the forge and its pit (from B29); the stool's iron foot (X15, a prop change).
- **Figures:** the fiddler wrapping the fiddle (SL42, transient `fire:wrap`), the tracker laid up by the fire (transient
  `fire:laid_up`, posed on whichever lane is cast: the pose keys on the transient id, never a lane), the tracker on the
  hall step with a stick (transient `step:stick`), the people from the road at the fire (N6, the glazier, the lead-worker),
  the smith at the forge (transient `forge:first`, posed on whichever lane is cast), the smith carrying the stool
  (transient `yard:stool`).
- **Journal sketches:** the crawler, the keeper (frame, lantern head, slate), the glass pipe in the rock, the pot on the
  gate post.
- **The map:** the lift's stamp on the house (B26), a gallery stamp (B27) and `p_far_steam` (Wayfinding 20). The fire on
  the north road is lines only: the map reveals for good, and the fire is gone at B29.
- **Stages:** 103_clear_two, 104_cage, 105_drum, 106_lift_woken, 107_crawlers, 108_lamps_down, 109_footprints, 110_names,
  111_warm, 112_glass_pipe, 113_keeper, 114_set_down, 115_gallery, 116_tracker_up, 117_road_fire, 118_pot, 119_forge_lit,
  120_stool, 121_night_42.

## The journal (week six)

| Entry | Written by | Notes (ids; text in the brief) | Numbers shown |
|---|---|---|---|
| `e_crawler` | X4 | `n_crawler_1` (pale, the size of a cat; blind; graze the crust; turn toward a lamp all at once) | the walks' odds, fought, lost; the lift head's odds and tallies from X5 |
| `e_warm` (people) | B27 | `n_warm_1` (live by a hot spring; burn their dead; read names off a crack's lip and say them into it; won't trade) | none (not a fight) |
| `e_keeper` | B28 | `n_keeper_1` (a frame of dressed stone, bone joints, a lantern head; stands at a gallery mouth), `n_keeper_2` (one carries a slate) | none (not a fight this week) |
| `e_days_10` | X1 | days notes on B26, B27, B28 and B29, each at its beat's step | |
| `s_sorrel_book` | `book_given` | up to six pages in week six (D-254) | |

No note says what the keepers guard, why they step round the player, what saying a name into the crack does, who the old
man is, or what the word in the soot says. The crawler page's numbers are the week's only figures.

## Proposed canon (tentative until the lead confirms)

- C-promise-42 to C-promise-46: the chapters' near questions, as the table above.
- C-beat-174 (X1) to C-beat-188 (X15), each as its row above; C-beat-189 (B26's shape), C-beat-190 (B27's shape),
  C-beat-191 (B28's shape), C-beat-192 (B29's shape).
- C-cast-38: N7 is cast per save at B29 from the single lane that dug the most ore, labelled the smith; their first iron
  is the town's choice of pins or a gate; they try to level the hall's short-legged stool and it rocks the other way.
- C-cast-39: O-steam's pair, light tier: Sybil, who cut peat in the north and talks about the cold like a neighbour, and
  her husband Ralph, who walks with a hand on her shoulder in the dark.
- C-cast-40: the tracker is hurt at B28, laid up by the hall fire about two days, and afterwards walks the line but will
  not go down the shaft again.
- C-creature-28: crawlers as first met: pale woodlice the size of cats, blind, grazing crust round vents in hundreds,
  turning toward a lamp all at once; they climb the shaft at night toward the lamps at the lift head.
- C-creature-29: keepers as first met: tall frames of dressed stone with bone joints and lantern heads, standing at
  gallery mouths; they set an intruder down outside unhurt, then at B28 go for the player's companions and step round the
  player, one scratching a mark on a slate each time.
- C-region-25: the seams as first reached: an iron cage on chains in the shaft under the house, woken by the player's
  hands on the drum's stone, which leaves the black door dead; red-lit galleries with vents and crust; a long gallery by a
  hot spring where the Warm live; a run of Chequer glass pipe in the rock, warm.
- C-world-47: the Warm as first met: they burn their dead as the town does, read names off the lip of a hot crack where
  generations of names are scratched, and say each into it; they will not trade; asked whose a name was, they give the
  name and nothing else; they take Marian's charcoal and give nothing back.
- C-season-15: the Clear's second time: the cold wind toward the burn, the steam over the hill seen from the yard, rime on
  the post's walls, the herd at the warm ground again, deer taken by starlight, the fiddle wrapped.

## Open (content side)

1. **P6's stages** (6 × 6 charwood, 4 stakes, 1 cord, 2 post stores, 2400 s) are set so P6 is done before A45's morning on
   typical from banked stores. If the simulator shows a route arriving at 840 h without the stores banked, the lever is
   the stage count, never A45's morning.
2. **The seam walks** (7200 s, 2 post stores; won: 2 ore, 1 chitin) and **the crawler's base** (10) are the simulator's to
   set so typical has five walks by `r3_clock` 36 and wins about two in three. Never lengthen a hands bar to move a band.
3. **P7's stages** (10 × 4 stones, 2 ore, 4 charwood, 2 cleared) are set so typical's tenth stage lands in day 40 (before
   A48's morning, 966 h). If it lands early, raise the ore per stage before adding a stage.
4. **The colony** (a group of 8, base 10, one fight an hour, 1 post store a loss) is set so an unheld lift head loses about
   half, a torch-held one about one in five, and the colony's losses cost the post's store less than the post's chip does.
5. **O-steam's meals threshold** (560; the design's 640 left sharp without the offer in the chapter) is an estimate from week five's rates (meals 468-564 at the end of week five,
   measured); the simulator sets it so they come in day 38.
6. **The tracker's mending** (48, 1 an hour, 8 a dressing) is set so the chip shows about two days unaided and about one
   with a dressing a day under a rule, and X11's `mend_clock` 24 lands in day 40 (30 left X12 and X13 too little room before B29's morning).
7. **Week seven must decide:** the Still's turn at 1008 h (no rule retired; `post_rime` and `rime` drained so no Clear chip
   shows in the Still; the howlet in the Still, `regions.md` R2 13+); B30 (`r3_clock` 6 days + Wayfinding 35: Wayfinding
   stood at 19-20, so 35 is the same pre-calibration number B23's and B25's were, and B30's gate must be rebuilt); B31's
   "arcana 40" (Arcana 15-16; the same); arrivals to 45 by B34 with the cap raised past 40; who goes (backup) for the first
   trip into a keel gallery; the forge's cards and N6's lane work; F5 (the watchtower's frost-quake) waits for a watchtower.
