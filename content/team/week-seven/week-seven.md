# Week seven: from the Still's third turn to night 49

Spoilers: this file is under `content/` and never shown to the owner. It picks up where `../week-six/week-six.md` ends
(X15, night 42) and runs from the Still's third turn at save time 1008 h to the end of story day 49, the Still's last
night, in four chapters and a night list. Numbers are targets unless `week-seven-numbers.md` marks them measured; lines
are written from `week-seven-lines-brief.md`; engineering's side is `docs/design/weeks/week-seven-plan.md`
(spoiler-free). New canon is listed at the end as proposals (tentative until the lead confirms), new decisions as D-260
to D-281.

Binding, carried: nothing is lost *because* the player was away (D-59); every return has something to spend and
something to decide (D-94); a side beat never gates a spine or chapter beat (D-97); watching earns nothing extra (the
2 AM test); D-119 (a staged hands build is run by one order card); no progress gate reads a finite pool (D-169); a
season's chore arrives with its hint dot and no ready-made rule (D-155, row 43 of `docs/design/choice-not-protection.md`);
a rule the player wrote for a chore stays when its season ends (`docs/decisions/clock.md`, D-259); workings are made
from parts (`docs/decisions/combat.md`); tools and exact information arrive with what they serve, and a lock ships with a
lead-in (`docs/decisions.md`, "Tools early, choices kept").

**Beat ids.** Week seven's letter is **W** (D-260): Y, X, W, the alphabet run backwards from week five. W collides with
the visit labels W1 to W4 in the days-four-to-seven list of `beats.yaml` and with D-103's accepted visit `W2`, a field no
beat id is read from; it is the same collision week six accepted for X (day five's visit labels). The flat check's own
week labels carry parentheses (`W3(B13-T13)`), so they never read as a beat. Beats run W1 to W16; visits are named `43a`,
`44b` by the story day they start in. Side beats continue at SL47.

**How this was written.** One lead, drafting alone, as weeks five and six. Four lenses were drawn by code
(`python3 content/team/tools/draw_lenses.py week-seven-design --writers 4`: the joke nobody laughs at; what gets written down,
and what doesn't; what the animals already know; what it costs the people), and every beat and side beat was put through
each before it was kept. The lines brief draws its own.

**Grounded in measured state.** Every number a gate or a build reads was set against the end of week six as played
(`week-seven-numbers.md`, "What is measured"): levels and phases, every store, B26 to B29's landings, and #27's day-38
and day-39 readouts. No CI run has saved day thirty-nine's ends (the nightly cache predates week six's chapters and
main's runs upload no saves), so the read is of the day-thirty-nine writer's saved ends, played on that chapter's branch;
the numbers file says so and labels it. No gate this week reads a level: the spine's "Wayfinding 35" and
"Arcana 40" are past every skill's phase top (22), and three routes already stand in different phases of the same skill.

## What week seven is

In the night the wind drops and does not come back. In the morning the steam over the far hill spreads flat under the
fog like a lid, and the town can hear the drum in the shaft from the yard. Everyone saw it at B28: the stone things go
for anyone but the player. Lucy has the walkers run a line of lamps and a rope down to the gallery's mouth so the player
can find the way back in the dark, and the player walks in alone. The stone things step round. At the gallery's end, a
door with a mark over it, the same as the one on the player's wrist; inside, a cot, a cup, and by the cot marks
scratched in groups, the last group unfinished.

Past the Warm's spring the galleries go deeper and hotter, and the walks down there need company: salamanders glowing at
the gills eat the heat out of a lamp and bite cold. The smith wants iron that stays hot off the fire, and asks the player
to hold the heat in it; three times it holds a breath, goes black, and the third time the cold runs up the player's arm.
The old man watches, says "not like that", and in the morning teaches: a held thing needs something to hold it; stone
holds small things; only a mind holds big ones; and the dearest coin there is, is what you remember. Three scribes walk in
from the north road with a box of books they won't put down. The forge floor grows hot, and one night a steaming crack
opens from the forge to the wall; the old man says it can be held, and looks at the player. The player holds it shut.
Over three days the post on the same seam goes cold: the burners' fire won't draw, the stores freeze in their sacks, and
the burner's son sleeps at the post's fire and doesn't wake. The scriptorium is roofed, the scribes read the old letters,
and one of them reads the player's wrist: "the Hollow", and a word nobody knows. Sorrel asks to be taught the old letters,
and copies the only ones they have, off their own wrist: another place nobody knows, and the same word. On the Still's
last night an owl the height of a man sits on the hall's ridge and looks down into the yard, and goes without a sound.

What the player feels, in order: hush (the Still), the dry joke (a lamp moved inside, set down neatly), the week's ★ with
its turn the player completes (a cot, a cup, my mark over the door), dread underground (cold bites), purpose (an iron that
holds heat), wonder and pain (it holds; it snaps back), the grim lesson (B31), warmth (the scribes), dread (the floor), the
grim yes (B32), grief at a distance (the post goes cold; a burning), wonder (the letters), and a close of strangeness (the
owl).

Week six began the back half; week seven is its midpoint: B30 is the turn the whole game's front half pointed at, and
B31 to B33 make its cost a mechanism (the forgetting), a deed (the hold), and a word on a wrist.

## The four chapters

| Chapter (file) | Beat span | Story time | Near question (proposed canon) | Typical span |
|---|---|---|---|---|
| Day forty-three (`day_forty_three.toml`) | W1 → B30 ★ | day 43 | C-promise-47, *will they let you in?* opened W2, advanced W3, paid B30 | 1008-1026 h |
| Day forty-four (`day_forty_four.toml`) | B30 → B31 | days 43-45 | C-promise-48, *can heat be held?* opened W5, advanced W6 and W7, paid B31 | 1020-1072 h |
| Day forty-five (`day_forty_five.toml`) | B31 → B32 | days 45-46 | C-promise-49, *what is under the forge?* opened W9, advanced W10, paid B32 | 1066-1096 h |
| Day forty-six (`day_forty_six.toml`) | B32 → night 49 | days 46-49 | C-promise-50, *what does the mark say?* opened W12, paid B33; then C-promise-51, *what calls in the fog?* opened W15, paid W16 (the night's own list, `day_forty_nine_night`, as `day_forty_two_night`) | 1090-1176 h |

The calendar holds both ends: the Still's turn is a clock beat at 1008 h (3 628 800 s) and the Drift's (week eight) at
1176 h, so story days 43 to 49 are calendar days 43 to 49. Between, B30 to B33 are play-driven and held on sharp by
morning floors; every sharp floor this week falls before the turn.

**What each chapter teaches, one new system at most per visit:** day forty-three, the season's return with its first
chore firing the player's old rule, and a build from banked stores; day forty-four, who goes (the first trip whose side
is made of the people the player sends), the smith's forge cards, the season's second chore in the seams, and an arrival
offer; day forty-five, held heat (rule 4 in play), three named arrivals and the town's long goal (the scriptorium); day
forty-six, the post's cold as a lasting chore, a death on the light tier, the self-actualization tier, a cast scribe, an
arrival offer and the week's night.

**What changed from `spine.md` and `beats.yaml`, and why:**

1. **B30's gate is A49 and W1** (D-263), not "R3 6 days + Wayfinding 35". `r3_clock` stood at 145-151 at 1008 h on every
   route (measured), so the region's six days are met before the week opens, and Wayfinding stood at 20-21 in its first
   phase, whose top is 22: no route can reach 35. The beat is held by a morning (A49 ready at 1016 h, first light of day
   43) after a build from banked stores, as B26 was.
2. **B31's gate is A50 and B30** (D-266), not "B29 + arcana 40": Arcana stood at 15-16 (measured). A50 shows at the third
   failed hold and is ready at the morning of day 45.
3. **B32's gate is A51 and B31** (D-268): the player's glowing step at the crack, shown at W10 and ready at the morning of
   day 46. The post's cold, the freeze and the death come after it, over three days, on a clock B32 starts.
4. **B33's gate is A52 and B32** (D-272): the reading, shown at P8's last stage, ready at the morning of day 48, and only
   once W14 has landed (the reading comes after the burning).
5. **N8 is cast, not authored, and only from the three scribes** (D-271): casting gains an authored list of candidate
   lanes, because the shipped pick would otherwise cast Lucy or the old man on a save where no scribe sorted a page
   (#27's note on day thirty-nine: "an authored field on the `casts` part that leaves a lane out").
6. **The light-tier death at B32 is n25** (D-269), the burners' son, a death decided when he walked in (week five) and
   told now. It lands on a clock, never on the post's chip: no care in play averts it (`docs/decisions/people.md`, "The
   town": deaths on the light tier are decided on arrival, never the player's fault).
7. **Who goes is built** (D-265): the deep walks fight on a side made of the lanes the player sends. Week four's KNOWN GAP
   closes for walks; wide expeditions and stance stay open.
8. **The Still keeps week four's grades** (D-278): one flat grey by day, one story night (night 49, W16).

## Decided here: what week six left to week seven

**1. The Still's turn and the Clear's leftovers (D-261).** At 1008 h the Clear's `frost_left` and `post_frost_left` are
nearly spent (typical 1.99 and 0.75, measured), and `rime` stood at 10-12 against the frost chip's 12: on typical the
last two hours of frost would carry it over. The turn drains four stores, each on its own one-item pool (D-221's lesson):
`rime`, `frost_left`, `post_rime`, `post_frost_left`. No rule is retired: the player's rules on `frosted` and
`rimed_post` stay, unfired, until the Clear returns.

**2. The arrivals cap (D-261).** Arrivals stood at 33 of a cap of 40 on every route (measured); B34 needs 45. The turn
raises the cap by half (×1.5, sourced `t_w1`, D-164's shape), and the week brings twelve (D-273).

**3. B30 (D-263, D-264).** The way into the gallery is this week's first day. `lamp_way` is built from stores that sat
at their caps on every route at the end of week six (charwood 36, stakes 36; cord 10-12 of 12: measured).

**4. Who goes (D-265).** The first trip whose side is made of who goes. See "The deep walks (fit pass)".

**5. The forge's cards and the smith (D-270).** The forge B29 lit gains its cards, on the smith's lane by its cast
feature. On a save where nobody dug, the smith is n1 (#27's note): every forge card and line reads the same on any lane,
because no card or line names one; nothing to change.

**6. N6's teaching (D-266, D-267).** B31 as the spine has it, and his lane gains its first card: he holds heat for the
town after B31 (`n26_bind_heat`).

**7. Arrivals toward B34 (D-273).** Twelve this week: O-hammer's four, the scribes' three, B33's three, O-fog's two:
45 by night 49 on every route, so B34's count is met before week eight opens.

**8. The post's store (D-274).** `post_stores` sat under one item for 68-77 of day thirty-nine's 78-83 hours on every
route (#27, from the day writers' ends), and stood at 0.0-0.03 at 1008 h (measured). Nothing this week requires it.
Two additions give the carts room: O-hammer's food answer keeps smoked ×1.10 for good, and the forge's `iron_tyres`
cuts the carts' time by a quarter. Both are game elements the player chooses, never a number moved to turn a readout
green (owner, 2026-11-21: "adding sinks is fine and not 'tuning'").

**9. R3's entrance (D-280).** The hold at the lift head moves the colony's loss share by 5 to 10 points (#27: held
40-43%, unheld 48-50%), against week six's target of one in four. That target was the design's own; a hold that
measurably lowers losses is preparation deciding. Nothing changes this week; the readout stays.

**10. Sorrel's book (D-279).** While `book_given` holds, a page a story day on `still_clock` 536, 560, 584, 608, 632
and 656 (the mornings of days 44 to 49). No page mentions letters, a wrist, the scribes, the post or the old man.

**11. Stores with no sink at the end of week six** (measured at 1008 h): charwood, stakes, cleared, ore, roots, ashed
ground, wraps, scrap, clay and tallow at their caps on every route. This week's sinks: `lamp_way` takes charwood, stakes
and cord; the deep walks and both chores' cures take charwood; the forge takes ore and charwood; P8 takes stakes,
cleared, stones and iron; `j_*` take cord, stakes and charwood. Roots, ashed ground, wraps, scrap, clay and tallow are
left alone (no beat needs them; noted for week eight).

## Finite pools: nothing progress needs can run out

Owner direction, binding: no finite resource can lock a careless player out of content or progress. **Every store a
gate or a required build reads has a maker that never runs out**; the season's pools feed only things the story does not
wait on.

| Finite pool | Filled by | Drawn by | What reads it | Lock possible? |
|---|---|---|---|---|
| `still_left` (+168) | W1, through a one-hour standing | `settle` (1 an hour) | nothing: it times the film | no: machinery |
| `fish_rising` (+24) | W1, the same | the fog fish | nothing: optional food | no |
| `damp_left` (150) | B30 | `seam_damp` | nothing: it times the seams' chore | no: machinery |
| the four drains' pools (1 each) | W1 | each drain | nothing | no: machinery |
| `post_cold_left` (8760) | B32 | `post_freeze` | nothing: it times the post's chore | no: machinery |

| Store progress takes this week | Taken by (required) | Its makers | Optional takers |
|---|---|---|---|
| charwood | `lamp_way` (24), the forge's iron (1 each, 10 for P8) | the post's upkeep, the Ashwood walks, uncapped | the deep walks, `fire_shaft`, `warm_post`, `bind_heat`, the torch |
| stakes | `lamp_way` (24), P8 (20) | the stakes cards, uncapped | `j_forge_hood`, `j_page_shelf` |
| cord | `lamp_way` (6) | `n4_cord` and the cord cards, uncapped | `j_deep_rope` |
| ore | the forge's iron (2 each: 20 for P8), `try_hold` (3) | `dig_ore` and its twins, uncapped | `iron_tyres` (through iron) |
| iron | P8 (10) | `forge_iron` (hands) and `{lane}_forge_iron` (the smith), uncapped | `iron_tyres` |
| stones | P8 (20) | the hill's walks, everyday cards, uncapped | |
| cleared | P8 (20) | the clearing cards, uncapped | |
| `deep_trips` | W4, the Wayfinding find | every deep walk, won or lost | none: a count, never drawn |
| ruddle, pages, warm stones | nothing required | won deep walks; `bind_heat` | `bind_heat`, `{lane}_sort_pages`, `carry_irons` |

Shapes that needed care: **the deep walks fight**, and a lost walk spends its charwood and brings nothing back; the only
beat that reads the walks reads the count (W4, one walk, won or lost). **The cast reads pages**, which only won walks
bring; a save with none still casts (the first-declared scribe). **The post's chore is lasting** and takes charwood, whose
makers never run out; its chip slows the hill's walks, one of stones' makers, so a neglected post makes P8 slower, never
shut (stones stood at 17.7-22.9 banked against P8's 20, and the everyday cards make them too).

## Day forty-three (W1 → B30 ★): will they let you in?

In the night the wind drops and does not come back. In the morning the fog lies in the low ground, and the steam from the
shaft spreads flat under it over the far hill like a lid. From the yard the town can hear the drum in the shaft turn. Lucy
says out loud what everyone saw: the stone things go for anyone but the player. She has the walkers run lamps and a rope
down to the gallery's mouth so the player can find the way back, and the player goes in alone.

### The pull, visit by visit

| Visit | Gap before | What moves the near question | The question the player carries out | Beat |
|---|---|---|---|---|
| 43a | after night 42 | the wind gone; the steam flat under the fog; the drum heard from the yard | (what will the town do now?) | W1; side SL47 |
| 43b | 3-9 h | Lucy says it out loud; the lamp line | will they let you in? | W2 (opens) |
| 43c | 3-9 h | a lamp moved inside, set down neatly | | W3 (advances) |
| 43d | 0-9 h | the stone things step round; a door, a mark, a cot | (what is this place?) | B30 ★ (pays) |

### Timeline

| Visit | The player does | What appears, and the step that opened it | Scene | Line moments |
|---|---|---|---|---|
| 43a (3-5 min) | reads W1; the film comes back and the old rule fires (or the chip shows, with its hint dot, on a route with no rule); reads SL47 | W1 at 1008 h: `still_three`, the Still's grade, `still_back`, the four drains, the arrivals cap; SL47 at `still_clock` ≥ 506 | flat grey light, fog in the low ground, ash hanging; the steam column flattened over the far hill (transient `horizon:lid`) | l_w1_1 to l_w1_3, l_fish_again (SL47) |
| 43b (3-5 min) | reads W2; meets `lamp_way` and its order card; the fog fish against the way | W2 at `still_clock` ≥ 507, once W1: `lamp_way`, its order card, aim_way | | l_w2_1, l_w2_2 (W2), l_way_shown |
| 43c (3-5 min) | reads W3; the way's stages against the film's cure | W3 at `lamp_way` stage 3 | | l_w3 (W3) |
| 43d (3-6 min) | taps or has queued **Go in alone** (A49), shown at the way's last stage with its countdown; reads B30 | A49 ready at `still_clock` ≥ 512 (1016 h, first light of day 43); B30 at its finish | (lines only: the chamber is not a scene) | l_b30_1 to l_b30_5 |

### The Still, again (fit pass)

**What it is:** the third Still, the second written. **Instance of:** week four's Still (the turn, the film and its chip,
the fog fish on a pool the turn fills) and week six's second Clear (a season come round: its pools refilled by a standing
on a one-item pool, the last season's leftovers drained each on its own pool, no rule retired). **Fits into:** Clock,
Triggers, Standing actions, Cards, Chips, Modifiers (the arrivals cap). No season state, no new clock: the season reads
`still_clock`, which has run since I1 (504 at 1008 h, measured). **New only in** its second chore, in the seams (day
forty-four), and the cap.

| Store | Cap | Drawn | Notes |
|---|---|---|---|
| `still_left` (week four's) | 168 | never | W1's standing adds 168; `settle` draws 1 an hour, so the film stops at 1176 h, the Drift's turn |
| `film` (week four's) | 24 | never (the chip is its face) | `settle` makes 1 an hour |
| `fish_rising` (week four's) | 24 | yes | W1's standing adds 24 |
| `still_refill_left` | 1 | never | W1 adds 1; `still_back` draws it in an hour and adds the two refills |
| `rime_end_left`, `frost_end_left`, `post_rime_end_left`, `post_frost_end_left` | 1 each | never | W1 adds 1 each; each drain empties its store within the hour |

| Card / standing | Opened by | Takes | Makes |
|---|---|---|---|
| `still_back` (standing) | W1 | 1 `still_refill_left` an hour | 168 `still_left`, 24 `fish_rising` an hour |
| `rime_ends`, `frost_ends`, `post_rime_ends`, `post_frost_ends` (standings) | W1 | 1 of its own pool an hour | drains 24 of its store an hour |

| Chip | Shows while | Cost (words) | Cure |
|---|---|---|---|
| `ashed` (week four's) | film ≥ 12 | "the table feeds fewer" (as shipped) | `wash_meat`, `{lane}_wash_meat`, `stir_air`, as shipped; **no order card** (it never had one): the player's rule from week four fires again |

**The film and the fish come back as they were:** a returning player meets what they learned in week four, and a rule
saved then fires. The first visit's decision is the fish against the way's stages.

**The cap.** W1's outcome: `arrivals` cap ×1.5 (40 to 60), sourced `t_w1`. No line tells it; the arrivals row shows it.

### The way in (fit pass)

**What it is:** a line of lamps and a rope rail run from the lift's floor through the galleries to the keel gallery's
mouth. **Instance of:** a staged hands build run by one order card (P6's shape), finished by the player's glowing step
shown at its last stage with a morning countdown (A45's). **Fits into:** Cards, Standing orders, Triggers, Stores, the
Camp. No engine work. Rejected: a level row on A49 (D-233; no route can reach the spine's level); a fighting trip into the
keel gallery (the keepers go for anyone but the player, so the player goes alone and nothing rolls: a beat never rolls).

| Card | Lane | Opened by | Stages | Bar (s) | Takes (each stage) | Pays |
|---|---|---|---|---|---|---|
| `lamp_way` | hands | W2 | 6 | 2400 | 4 charwood, 4 stakes, 1 cord | stage 3: W3; stage 6: A49 shown and Camp 23 lifted |
| `go_in_alone` (A49) | hands | shown at `lamp_way` stage 6 | | 600 | nothing (so its face draws the countdown) | B30 (glows; story, no odds) |

`lamp_way`'s order card: "when charwood reaches 8, work on the way in". Totals: 24 charwood, 24 stakes, 6 cord, 4 h of
hands. Every route holds them banked at 1008 h (measured), so the build is bound by hands time and B30 by A49's morning.

### The beats

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| W1 | 43a | 1008 h (`after_time` 3 628 800 s) | In the night the wind drops and does not come back. In the morning the fog lies in the low ground; the steam from the shaft spreads flat under it over the far hill, a lid on the hill. From the yard, in the quiet, the town can hear the drum in the shaft turn. | down · none · dread · none · PC · none · th-burn middle |
| W2 | 43b | `still_clock` ≥ 507, once W1 | Lucy says it at the fire, out loud, so it's said: the stone things went for everyone but the player. She sends the walkers down with lamps and a coil of rope to run a line to the gallery's mouth, "so you can find your way back". | up · none · wry · none · PC, N1 · opens C-promise-47 · th-self middle |
| W3 | 43c | `lamp_way` stage 3 | The walkers leave the last lamp lit at the gallery's mouth. In the morning it is just inside the mouth, set down square on the floor, still lit, and the stone things are standing where they stood. | up · none · wry · none · PC · advances C-promise-47 · th-self middle |
| B30 ★ | 43d | A49 finished, B29, W1 | As `spine.md`. The player walks in alone past the lamps. The stone things step round. At the gallery's end, a low door, and over it a mark cut in the stone: the same as the one on the player's wrist. Inside, a small room: a cot, a cup on the floor by it, and by the cot, scratched in the wall, marks in groups, the last group unfinished. | as `beats.yaml` (down · yes_but · dread · time · PC · advances C-promise-1, C-promise-5, C-promise-11 · th-self middle), and pays C-promise-47 |

**Mechanically:** W1 is a trigger at 3 628 800 s (`season = true`) whose outcome unlocks `still_three`, `still_back`, the
four drains, adds their pools, and the cap entry. W2 shows `lamp_way` and its order card. W3 is a line. B30's outcome:
`walk_deep`, the `{lane}_go_down` cards, `deep_trips`, `ruddle`, `pages`, the `salamander` threat and the `party` side,
`damp_left` 150 and `seam_damp` (the seams' chip and cures wait for the chip), `e_chamber`, `e_days_11`, aim_deep, Lucy's
jobs' countdown, and feature `chamber_seen`. B30 takes nothing: its cost is the walk ("time"). A save rebased past 1008 h
when week seven ships gets W1 at the rebase instant.

**B30's must-nots:** no line says what the room is, who slept there, or that the player did; no "holder", "keel",
"bound", "chamber" in a line; the mark is "the same as the one on your wrist", shown, never explained; the marks by the
cot are marks in groups, the last unfinished, never counted, never matched to the cellar's board in words (the player
completes it); the stone things step round, nothing more (B28 said the simile; no clerk, crate or docket again); no line
says the player remembers anything.

### Side layer (day forty-three)

| Id | Kind | Thread | Gate | What happens (facts) | Decision or spend |
|---|---|---|---|---|---|
| SL47 | find | th-survive | `still_clock` ≥ 506 | On the warm stream the fog lies flat on the water again, and the pale fish rise under it and hang there, as before. | the fog fish against the way's stages in the hands' mix (the card is week four's) |

## Day forty-four (B30 → B31): can heat be held?

Past the Warm's spring the galleries go down, hotter, and the walks down there need more than one: salamanders glowing at
the gills sit in the hot vents, eat the heat out of a lamp and bite cold. The smith wants iron that stays hot off the
fire, so the forge can run on less charcoal, and asks the player to put heat in it the way they woke the forge. It holds a
breath, then goes black and cold all at once. The third time, the cold runs up the player's arm. The old man is watching.

### The pull, visit by visit

| Visit | Gap before | What moves the near question | The question the player carries out | Beat |
|---|---|---|---|---|
| 43e | 3-9 h | the smith's ask | can heat be held? | W5 (opens) |
| 44a | 3-9 h | the first deep walk; salamanders; the cold bite | (what else is down there?) | W4 |
| 44b | 3-9 h | an iron red off the fire for a breath | | W6 (advances) |
| 44c | 3-9 h | four people who heard the hammer | | O-hammer; side SL48 |
| 44d | 3-9 h | the third iron snaps back; "not like that" | | W7 (advances) |
| 44e-45a | 3-9 h each | the deep walks and who goes; the seams' chore; the forge's iron | | |
| 45b | 0-9 h | the old man teaches | (what does it cost?) | B31 (pays) |

### Timeline

| Visit | The player does | What appears, and the step that opened it | Scene | Line moments |
|---|---|---|---|---|
| 43e (3-5 min) | reads W5; meets **Try to hold the heat**; who goes, first look | W5 at B30 + 6 h: `try_hold` | the smith at the forge (week six's transient `forge:first`) | l_w5_1, l_w5_2 (W5) |
| 44a (3-5 min) | reads W4; the deep walk's odds with and without company; who goes against their work | W4 at `deep_trips` ≥ 1: `e_salamander` | | l_w4_1, l_w4_2 (W4) |
| 44b (3-5 min) | reads W6; the second try | W6 at `try_hold` 1 | | l_w6 (W6) |
| 44c (3-5 min) | answers **O-hammer**, or the kind's rule has; reads SL48; meets the seams' chip with its hint dot | O-hammer at `meals` ≥ 680 and `forge_clock` ≥ 72; SL48 at B30 + 20 h; `foul_air` at damp ≥ 12 (about B30 + 24 h) | four figures at the gate in the fog | l_hammer_1, l_hammer_2, l_stew_salt (SL48) |
| 44d (3-5 min) | reads W7; meets **Ask the old man** (A50), shown unready with its countdown, and the forge's cards (the smith's lane and the hands') | W7 at `try_hold` 3, once W6: A50 shown; `forge_iron`, `{lane}_forge_iron` (the smith's), `iron`, `iron_tyres` (D-306) | | l_w7_1, l_w7_2 (W7) |
| 44e-45a (3-5 min each) | the deep walks' share and who goes; the shaft's fire by hand, by rule or left; the forge's iron for the tyres or for later; a job | finds; `j_deep_rope`, `j_forge_hood` on the countdown | | find lines; l_j_deep_rope, l_j_forge_hood |
| 45b (3-6 min) | taps or has queued A50; reads B31 | A50 ready at `still_clock` ≥ 560 (1064 h, first light of day 45); B31 at its finish: `bind_heat`, `n26_bind_heat`, `warm_stones`, `e_holding` | the old man and the player at the forge's fire (transient `forge:lesson`) | l_b31_1 to l_b31_6 |

### The deep walks (fit pass): who goes

**What it is:** walks into the deep galleries past the Warm's spring, where the rock is hot and kiln-salamanders sit in
the vents, made with whoever the player sends along. **Instance of:** week six's fighting trip (`walk_seams`: an uncapped
hands card with inputs, a FightDef, finds on a count store), fought on a side of its own; and the cards that hold a side
while they run (the torch's `while_running`, week five's ward). **Fits into:** Cards (trips, `design/cards/banked-time.txt`,
"BANKED TIME"), Combat (a side; a threat), Triggers, Knowledge. **No engine work planned:** "who goes" is a town card on
each lane the player may send, holding the walk's side while it runs, so the side is made of the lanes running it, each
lane's share their own. This is the banked-time plan's "support card on each member's ruled lane while the trip runs,
adding to the trip's side strength", without the conditional stack entry: a lane sent while the player walks nowhere
holds an empty side, which costs the lane's time and nothing else, and its face says so. Rejected: a roster or party state
(a second copy of Cards); a stack entry conditional on another card running (engine work for a waste the player sees and
can stop); a deep walk the town runs without the player (no town card fights yet, and this walk is the player's); a light-
tier death on a lost walk (`docs/decisions/people.md`: deaths are decided on arrival; a lost walk is never a hurt and
never a death, week six's rule).

| Store | Cap | Drawn | Notes |
|---|---|---|---|
| `deep_trips` | 8760 | never | every deep walk adds 1, won or lost |
| `ruddle` | 12 | yes | heat-holding red ore, from a won walk |
| `pages` | 12 | yes | Chequer pages from the deep galleries, from a won walk |

| Card | Lane | Opened by | Bar (s) | Takes | Makes | Skill / fight |
|---|---|---|---|---|---|---|
| `walk_deep` | hands | B30 | 3600 | 2 charwood | won: 1 ruddle, 1 page; `deep_trips` +1 either way | Wayfinding (360 XP an hour); fights `salamander` on side `party`; lost: nothing back |
| `{lane}_go_down` (town card) | every lane the torch's twin runs on, and the field and road crews; never the tracker's (below) | B30 | 3600 | nothing | nothing | holds `party` +100% while it runs (`while_running`, `stake = "side"`) |

| Side | Base | Notes |
|---|---|---|
| `party` | 20 (placeholder) | the walker who leads and the player; each lane sent adds its hold while it runs |

| Threat | Base | Step |
|---|---|---|
| `salamander` (R3, days 7-14) | 20 (placeholder: alone about one in two lost; one sent, one in three; two sent, one in four) | none this week |

**Who goes, and who will not.** The tracker said at X11 they will not go down the shaft again (C-cast-40). The tracker is
cast per save, so the card leaves the tracker's lane out by an authored require: `{lane}_go_down` requires the tracker's
cast feature for that lane **at most** 0 (`unlocked` `tracker_{lane}`). That is an explicit field where the text is
authored, never a name matched. Plan item 4 checks first that a town card's `requires` takes `at_most` on a cast feature
with `{lane}` expanded; if not, item 4b is the loader change, interface first.

**What the player decides:** which lanes go and at what share, against what each makes at home (a lane on the walk is a
lane off the digging, the carts or the forge); the walk's share against the way's stages, the forge and the fish; and
whether to walk at all (ruddle and pages feed only optional things). The walk's face shows the odds with the lanes running
now, before the tap, from the side's listed holds (`docs/decisions/combat.md`, "A card that holds a side ... is listed
with its share in that side's strength").

**Why Wayfinding walks, and why charwood:** the deep galleries are the network's, as the hill's and the seams' were; the
walkers carry torches into galleries where the salamanders eat a lamp's heat, and charwood sat at its cap all week six.

**The lead-in:** B30's outcome shows `walk_deep` and the go-down cards together, with Lucy's line ("take someone, it's no
place to walk alone": `l_go_down_shown`); the go-down cards carry the hint dot on their first showing.

### The forge's cards and the smith (fit pass)

**What it is:** the forge's first work: iron from the seam's ore, on the smith's lane, and the player at the bellows.
**Instance of:** a cast role's town card gated on its feature (`api/contract/town/casting.txt`, "CASTING", text rule
(c)); the hands card and its town twin; a one-off card with a lasting modifier (week five's latch). **Fits into:** Cards,
People (casts), Modifiers. No engine work. Rejected: a forge building with its own queue (the forge is cards); a smith's
card on every lane (the smith is one person); a choice offer (O-first-iron was week six's).

| Card | Lane | Opened by | Bar (s) | Takes | Makes | Skill |
|---|---|---|---|---|---|---|
| `forge_iron` | hands | W7 | 1800 | 2 ore, 1 charwood | 1 iron | Melee (the hammer) |
| `{lane}_forge_iron` (town card) | the smith's lane only (`requires` `smith_{lane}` at least 1) | W7 | 3600 | 2 ore, 1 charwood | 1 iron | |
| `iron_tyres` (one-off, cap 1) | hands | W7 | 1800 | 4 iron | for good: every cart card's work −25% (`run_cart` and its twins, sourced `iron_tyres`) | Melee |
| `try_hold` (one-off, cap 3) | hands | W5 | 1200 | 1 ore | 2 ash (the tithe) | Spellcraft |

`iron` caps at 12. **Why Melee:** the player swings the hammer while the smith turns the iron; no skill smiths, and
Melee is the one that hits. **The tyres:** iron into the carts' wheels against iron into P8 is the forge's decision; the
carts carry the post's store, which sat empty most of day thirty-nine (D-274).

**`try_hold`** is the smith's ask made a card: three tries, each a line, each turning ore into ash and nothing else. Its
face says so before the tap ("the heat won't stay"), so the player never spends ore blind; the third opens A50. After
B31 it is gone (cap reached) and `bind_heat` replaces it.

| Card | Lane | Opened by | Bar (s) | Takes | Pays |
|---|---|---|---|---|---|
| `ask_old_man` (A50) | hands | shown at W7, ready at `still_clock` ≥ 560 | 600 | nothing (so its face draws the countdown) | B31 (glows; story, no odds) |

### The seams' foul air: the Still's second chore (fit pass)

**What it is:** with no wind on the surface, nothing draws the air through the galleries; bad air pools in the low
workings, and the diggers come up sick. **Instance of:** week six's second chore at the post (a chip whose store a
standing on a finite pool makes, a hands cure and its town twin taking a store that sat at its cap, the hint dot, no
order card). **Fits into:** Chips, Standing actions, Cards. No engine work. A furnace at a shaft's foot draws air through
a mine; that is the cure.

| Store | Cap | Drawn | Notes |
|---|---|---|---|
| `damp_left` | 150 | never | B30 adds 150; `seam_damp` draws 1 an hour, so it ends near the Drift's turn |
| `damp` | 24 | never (the chip is its face) | `seam_damp` makes 0.5 an hour |

| Card / standing | Lane | Opened by | Bar (s) | Takes | Makes / drains | Skill |
|---|---|---|---|---|---|---|
| `seam_damp` (standing) | | B30 | | 1 `damp_left` an hour | 0.5 damp an hour | |
| `fire_shaft` | hands | the chip's first showing | 600 | 4 charwood | drains up to 12 damp | Scavenging |
| `{lane}_fire_shaft` (town card) | every lane | the chip's first showing | 2400 | 4 charwood | drains up to 12 damp | |

| Chip | Shows while | Cost (words) | Cure |
|---|---|---|---|
| `foul_air` | damp ≥ 12 | "bad air below": the digging's ore −25% (`dig_ore` and its twins) | `fire_shaft`, `{lane}_fire_shaft`; **no order card**; the hint dot on its first showing |

Left alone the chip shows from about a day after B30 to the Drift's turn and the digging makes three quarters of its ore:
the forge's iron and P8 come later, never stopped. One fire a day under a rule.

### O-hammer (fit pass)

**What it is:** four people from the next valley who heard the forge's hammer through the still air and walked toward it.
**Instance of:** week four's arrivals (the `work` kind: roles food and build, lasting halves, the table +1 an hour), and
week six's O-steam. **Fits into:** Offers (the kind's rule answers it), Triggers, Stores, People (a crew join, told by
line). No engine work.

| Offer | Shown | Answers | Each answer |
|---|---|---|---|
| O-hammer (kind `work`) | `meals` ≥ 680, `forge_clock` ≥ 72 | **To the food** / **To the building** | four join in a crew (arrivals +4; the field crew's or the road crew's lanes, told by line, no names); keeps for good smoked ×1.10 (the smoke lane: the carts' store) or stones ×1.10 (the hill's walks and the everyday cards); the table +1 an hour |

Light tier, told by line: "four from the next valley". No names (a crew join, as week six's skilled).

### Lucy's jobs (fit pass)

As weeks four to six (D-133, D-144): offers of no kind whose yes queues a hands one-off; a no costs nothing and has its
own line; on `ask_wait`'s countdown after the last answer. From B30.

| Id | Lucy: somebody has to... (facts) | Yes: the job (hands, bar) and its one-off | Shown |
|---|---|---|---|
| `j_deep_rope` | rope the ladder down past the spring | `deep_rope` (900 s): 2 cord | from B30, on the countdown |
| `j_forge_hood` | put a hood over the forge so the smoke goes up the yard, not into the hall | `forge_hood` (1200 s): 3 stakes | after `j_deep_rope` |
| `j_page_shelf` | put up a shelf so the scribes' box isn't on the floor | `page_shelf` (900 s): 2 stakes | after `j_forge_hood`; waits for W8 |
| `j_post_wall` | daub the post's walls against the cold | `post_wall` (1200 s): 4 charwood, drains 6 `post_ice` | after `j_page_shelf`, the last; waits for B32 |

No job is dangerous in the numbers.

### The beats

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| W5 | 43e | B30 + 6 h | `{smith}` holds up a bar of iron with the tongs and says the forge eats charcoal like a horse eats hay. If the player can put heat into a forge's stone, why not into iron, so it stays hot off the fire? | up · none · wry · none · N7, PC · opens C-promise-48 · th-mentor middle |
| W4 | 44a | `deep_trips` ≥ 1 | Past the Warm's spring the galleries go down and the rock gets hot to lean on. In the vents sit salamanders glowing at the gills. A walker's lamp dims and goes out, cold, though the oil's still in it; one bites the walker's arm, and the skin round the bite goes white with frost. | down · none · dread · none · PC · none · th-seams middle |
| W6 | 44b | `try_hold` 1, once W5 | The player puts heat into the bar. Off the fire it stays red for a breath, longer than iron should, and `{smith}` whistles; then it goes black all at once, and frost grows on the anvil under it. | up · none · wonder · none · PC, N7 · advances C-promise-48 · th-mentor middle |
| W7 | 44d | `try_hold` 3, once W6 | The third bar snaps back: the cold runs out of it up the player's arm, and the palm comes up white. The old man, at the forge's door, takes the hand and turns it over, says "not like that", and goes back to the fire. Asked how, he says nothing. | down · none · grim · none · PC, N6 · advances C-promise-48 · th-mentor middle |
| B31 | 45b | A50 finished, B30 | As `spine.md`. In the morning the old man sits the player down by the forge and teaches, without wanting to: a thing that has to keep going needs something to hold it, and what holds it carries its weight; stone holds small things, fed; only a mind holds big ones. And the dearest coin there is, is what you remember: it buys more than a forge-load of coal and leaves almost no ash. The player asks what happens to what's spent. He says he doesn't know, and that nobody does. | as `beats.yaml` (up · yes_but · grim · trust · N6, PC · advances C-promise-12 · pays C-promise-1 · th-self end), and pays C-promise-48 |

**Mechanically:** W5 opens the forge's cards and `try_hold`. W4 writes `e_salamander`. W6 and W7 are lines; W7 shows
A50. B31's outcome: `bind_heat` and `n26_bind_heat`, `warm_stones`, `e_holding` (a page of the rules of holding as notes,
no numbers), the old man's lane label named (as `later_labels` after O-first-iron already does), and feature
`holding_told`. Its cost is trust ("trust": the player knows now what the forgetting is).

**B31's must-nots:** no line says "anchor", "holder", "keel", "Chequer", "rule", "tithe" or "memory" as a word of the
craft; the old man says "what you remember", once; nothing connects it to the player's own forgetting in words (the
player completes it); he is reluctant, never warm; he never says where he learned it; "nobody knows" is his last word.

### Rule 4 in play: held heat (fit pass)

**What it is:** what B31 makes possible: heat held in ruddle (the heat-holding red ore the deep walks bring), the stone
the anchor, fed by charcoal. **Instance of:** a hands card and its twin turning stores into a store (the latch's shape);
the twin on one named lane (N6, a fixed person, so his lane is authored). **Fits into:** Cards, Stores. No engine work.
Rejected: a memory meter for the player's held workings (forgetting is never a mechanic, `content/world.md`, rule 5, and
the journal is never a mechanic); a hands share the player must keep running to hold B32's crack (a held working anchored
in a mind costs what the spine says it costs, which is never a number on screen, and a hands card whose stopping
reopened the crack would be a lose state).

| Card | Lane | Opened by | Bar (s) | Takes | Makes | Skill |
|---|---|---|---|---|---|---|
| `bind_heat` | hands | B31 | 900 | 1 ruddle, 1 charwood | 3 warm stones | Spellcraft |
| `n26_bind_heat` (town card) | n26 only | B31 | 2400 | 1 ruddle, 1 charwood | 3 warm stones | |

`warm_stones` caps at 12; they keep their heat (no decay: a held working on stone is fed once). Their one use is the
post's cure after B32 (`carry_irons`, day forty-six); before B32 they bank. **N6's first card:** he holds heat for the
town, slower than the player at the bar's length and never running out of patience; lines name `{n26}`.

### Side layer (day forty-four)

| Id | Kind | Thread | Gate | What happens (facts) | Decision or spend |
|---|---|---|---|---|---|
| SL48 | thread | th-town | B30 + 20 h | The old man eats Lucy's stew at the fire and says it's too salty. Lucy says nobody asked him. He has a second bowl. | (none of its own: it shares 44c with O-hammer) |

## Day forty-five (B31 → B32): what is under the forge?

Three people walk in from the north road with a box wrapped in oilcloth that they won't put down: books, a few, the last
of a town. They came for food and a roof; they've heard the town brings up written pages from under the hill, and they
look at the pages and can't read them. The forge floor gets hot. In the night the fire goes white, and a steaming crack
opens across the yard from the forge to the wall, the ground along it too hot to stand on. The old man says it can be
held, and looks at the player.

### The pull, visit by visit

| Visit | Gap before | What moves the near question | The question the player carries out | Beat |
|---|---|---|---|---|
| 45c | 3-9 h | three people and a box of books | (can they read them?) | W8; P8 shown |
| 45d | 3-9 h | water hisses on the forge floor | what is under the forge? | W9 (opens); side SL49 |
| 46a | 3-9 h | a crack from the forge to the wall; "it can be held" | | W10 (advances); A51 shown |
| 46b | 0-9 h | the player holds it shut | (and the post?) | B32 (pays) |

### Timeline

| Visit | The player does | What appears, and the step that opened it | Scene | Line moments |
|---|---|---|---|---|
| 45c (3-5 min) | reads W8; meets the scribes (named), their card, P8 and its order card; held heat (`bind_heat`) first used | W8 at B31 + 4 h: n31-n33 join, `{lane}_sort_pages` on their lanes, `scriptorium` (P8), its order card, aim_books | three figures with a box at the hall door (transient `door:box`) | l_w8_1 to l_w8_3 (W8), l_p8_shown |
| 45d (3-5 min) | reads W9; reads SL49; the forge's iron for P8 against the tyres | W9 at B31 + 12 h; SL49 at B31 + 14 h | | l_w9_1, l_w9_2 (W9), l_bedesman_floor (SL49) |
| 46a (3-5 min) | reads W10; meets **Hold it shut** (A51), its countdown | W10 at B31 + 20 h, once W9: A51 shown | night grade (the crack's steam the only light but the forge) | l_w10_1, l_w10_2 (W10) |
| 46b (3-6 min) | taps or has queued A51; reads B32 | A51 ready at `still_clock` ≥ 584 (1088 h, first light of day 46); B32 at its finish: the post's chill begins | the yard at first light, the crack closed, a seam of dry ash across the wet ground | l_b32_1 to l_b32_5 |

### The scribes (fit pass)

**What it is:** three people who kept a few books through the end of their town, come for food and shelter. **Instance
of:** a beat's outcome that joins named lanes with their own split (B29's N6), whose own card feeds a later cast (the
diggers' cards fed the smith's). **Fits into:** People (joins, `own_split`, CASTING), Cards. No engine work for the join;
the cast is item 8's (below, B33).

- **n31**, a woman of thirty with ink in the cracks of her fingers who reads everything twice. **n32**, a man of sixty who
  carried the box and won't say what was in the ones he left. **n33**, a girl of fifteen who asks what every mark means.
  Names by code (`content/team/tools/draw_names.py`, `LATER`, drawn on after n28 in the same stream): n31 Agnes, n32 Simon, n33
  Jane. Light tier: one fact each, no backstory past the box. One of them is cast as N8 at B33 (`cast.md`: "a light-tier
  person who came for food and shelter and is sharp and curious"); which one is the save's.

| Card | Lane | Opened by | Bar (s) | Takes | Makes |
|---|---|---|---|---|---|
| `{lane}_sort_pages` (town card) | n31, n32, n33 only | W8 | 2400 | 1 page | nothing (the scribes learn the marks; the cast reads the counts) |

Its face says what it is for in plain words ("they puzzle at the marks"); the cast it feeds is never shown before B33.

### The scriptorium (P8) (fit pass)

**What it is:** a dry room with good light at the hall's end, shelves and a table, for the scribes and their books: the
town's long goal for the week. **Instance of:** a staged hands build run by one order card (P7's shape), finished by the
player's glowing step with a morning countdown (A48's), opening a tier (P7 opened esteem). **Fits into:** Cards, Standing
orders, Triggers, Stores, People (tiers, casts). No engine work. Rejected: a scriptorium system with copy queues (its
cards are week eight's, if any); P8's stages taking pages (pages come only from won walks).

| Card | Lane | Opened by | Stages | Bar (s) | Takes (each stage) | Pays |
|---|---|---|---|---|---|---|
| `scriptorium` (P8) | hands | W8 | 10 | 3600 | 2 stones, 1 iron, 2 stakes, 2 cleared | stage 5: W12 (with B32 + 18 h); stage 10: Camp 24 lifted, A52 shown |
| `read_the_mark` (A52) | hands | shown at P8 stage 10 | | 600 | nothing | B33 (glows; story, no odds) |

P8's order card: "when iron reaches 1, work on the scriptorium". Totals: 20 stones, 10 iron, 20 stakes, 20 cleared, 10 h
of hands. **What binds it:** iron, made only at the forge (the smith's share and the player's hammer), against the tyres;
then stones (17.7-22.9 banked at 1008 h, measured; refilled by the hill's walks, which the post's chip slows from day
forty-seven). A52 waits on the morning of day 48 (`still_clock` ≥ 632, 1136 h) and on W14.

### The surge and the hold (fit pass)

**What it is:** the seam under the forge line surges; the player holds it shut, a great held working on a mind. **Instance
of:** a glowing story step whose finish is the beat (A47's), led in by two lines. **Fits into:** Cards, Triggers. No
engine work. Rejected: a standing hold the player keeps running (see "Rule 4 in play"); a chip on the crack (nothing in
play lets the player un-hold it, and nothing should).

| Card | Lane | Opened by | Bar (s) | Takes | Pays |
|---|---|---|---|---|---|
| `hold_shut` (A51) | hands | shown at W10, ready at `still_clock` ≥ 584 | 600 | nothing (so its face draws the countdown) | B32 (glows; story, no odds) |

### The beats

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| W8 | 45c | B31 + 4 h | Three people walk in from the north road with a box wrapped in oilcloth and won't put it down: a woman with ink in her fingers, an older man who carried the box, a girl who asks what everything is. Books, a few. They came for food and a roof. Shown the pages from under the hill, they turn them over and can't read them, and the girl asks if they can keep looking. Lucy says the hall's end is dry. | up · none · warm · none · N1 · none · th-town middle |
| W9 | 45d | B31 + 12 h | The forge floor is hot through the soles of a boot. Water thrown on it hisses. The anvil stands in a ring of dry ash on wet ground, and `{smith}` won't stand in one place for long. | down · none · dread · none · N7 · opens C-promise-49 · th-burn middle |
| W10 | 46a | B31 + 20 h, once W9 | In the night the forge fire goes white. A crack opens across the yard from the forge to the wall, steaming, and the ground along it is too hot to stand on; past the wall, the post's road runs over the same line. The old man stands at the crack, says it can be held, and looks at the player. | up · none · dread · none · PC, N6 · advances C-promise-49 · th-burn middle |
| B32 | 46b | A51 finished, B31 | As `spine.md`. The player kneels at the crack's lip, hands on the hot stone, and holds it, the way the old man said: the crack closes along its length, the steam stops, and it stays closed. In the morning there is a seam of dry ash across the wet yard where it was. | as `beats.yaml` (down · no_and · grim · people · PC, N1, N4 · opens C-promise-13 · advances C-promise-3, C-promise-4, C-promise-7 · pays C-promise-11 · th-burn end), and pays C-promise-49 |

**Mechanically:** W8: the joins (n31-n33, `own_split`, arrivals +3, the table +1 an hour), their card, P8 and its order
card, aim_books. W9 is a line. W10 shows A51. B32's outcome: `cold_clock` (hidden), `post_cold_left` 8760 and
`post_freeze`, the post's chip and cures (they wait for the chip), and feature `seam_held`. B32's "people" cost lands at
W14, on B32's clock; its "but, and" is the post (spine).

**B32's must-nots:** nothing says the post will go cold, or why it does, in B32's lines; no line says the player is the
anchor, that the hold costs anything, or that the player could have let it go; "you said yes" is design intent, never a
line; no line names the seam, the burn or the warmth as a power.

### Side layer (day forty-five)

| Id | Kind | Thread | Gate | What happens (facts) | Decision or spend |
|---|---|---|---|---|---|
| SL49 | thread | th-faith | B31 + 14 h | The bedesman lays his hands flat on the forge floor, the way he lays them on warm stones, and takes them off quick. He says nothing, and doesn't come to supper. | (none of its own: it shares 45d with W9) |

SL49 answers SL44 without saying so: he stopped at the names; now the warm stone is a thing he takes his hands off.

## Day forty-six (B32 → night 49): what does the mark say?

The post on the same seam goes cold over three days. The burners' fire at the post won't draw; the smoke lies along the
ground in the still air. The scribes, in the half-roofed room, lay a page beside the player's wrist: three of its marks
are the same. The post's stores freeze in their sacks. Nicholas, the burner's son, sleeps at the post's fire and doesn't
wake. The town sits up with him and burns him at first light, and the player tells Lucy and the bedesman what they did
at the crack. The scriptorium is finished; the scribe reads the wrist. Sorrel asks for the old letters. On the last night
of the Still an owl the height of a man sits on the hall's ridge.

### The pull, visit by visit

| Visit | Gap before | What moves the near question | The question the player carries out | Beat |
|---|---|---|---|---|
| 46c | 3-9 h | the burners' fire won't draw | | W11 |
| 46d-47a | 3-9 h each | P8's stages; the post's chip; who goes | | side SL50 |
| 47b | 3-9 h | a page beside the wrist: three marks the same | what does the mark say? | W12 (opens) |
| 47c | 3-9 h | the stores frozen in the sacks | | W13 |
| 47d-48a | 3-9 h each | P8's stages; the post | | |
| 48b | 3-9 h | Nicholas at the post's fire | | W14 |
| 48c | 0-9 h | the scribe reads the wrist; Sorrel copies theirs | (another place, the same word) | B33 (pays) |
| 48d | 3-9 h | two out of the fog | | O-fog |
| 49a | 3-9 h | a call from the low ground | what calls in the fog? | W15 (opens, the night's list) |
| 49b-49c | 3-9 h each | levels, the post, P8's cards for week eight | | |
| 49d | 0-6 h | night 49; the owl on the ridge | (week eight) | W16 (pays) |

### Timeline

| Visit | The player does | What appears, and the step that opened it | Scene | Line moments |
|---|---|---|---|---|
| 46c (3-5 min) | reads W11; P8 against the iron for the tyres; a job | W11 at B32 + 12 h; `j_post_wall` on the countdown | (the post is off the scene: lines) | l_w11 (W11), l_j_post_wall |
| 46d-47a (3-5 min each) | meets the post's chip with its hint dot; warms it by hand, by rule, with held heat, or leaves it; reads SL50 | `post_frozen` at post ice ≥ 12 (about B32 + 24 h); `warm_post`, `{lane}_warm_post`, `carry_irons`; SL50 at `still_clock` ≥ 616 | | (chip line); l_cloths (SL50) |
| 47b (3-5 min) | reads W12; a P8 stage | W12 at P8 stage 5 and B32 + 18 h | the scribes at the table in the half-roofed room | l_w12_1, l_w12_2 (W12) |
| 47c (3-5 min) | reads W13 | W13 at B32 + 30 h: the post's stores drained | | l_w13 (W13) |
| 47d-48a (3-5 min each) | P8's stages; the post's chip; finds | | | find lines |
| 48b (3-5 min) | reads W14 | W14 at B32 + 44 h: n25 leaves; the post's map stamp turns cold | the cart at the gate, covered (transient `gate:cart`); the burning at first light | l_w14_1 to l_w14_4 |
| 48c (3-6 min) | taps or has queued **Read the mark** (A52), shown at P8's last stage; reads B33 | A52 ready at `still_clock` ≥ 632 (1136 h) and W14; B33 at its finish | the scriptorium's window lit at the hall's end (the scene's new piece) | l_b33_1 to l_b33_6 |
| 48d (3-5 min) | answers **O-fog**, or the kind's rule has | O-fog at B33 + 3 h | two figures at the gate in the fog | l_fog_1, l_fog_2 |
| 49a (3-5 min) | reads W15 | W15 at B33 + 6 h | | l_w15 (W15) |
| 49b-49c (3-5 min each) | the post's chore; the deep walks; levels | | | |
| 49d (3-5 min) | reads W16; the week's end card | dusk 49 at save time ≥ 1170 h; W16 at dusk, once W15 | night grade, the Still's: fog, no stars, the hall's ridge against the forge's glow; the owl on the ridge | l_night_49, l_w16_1, l_w16_2 |

### The post's cold (fit pass)

**What it is:** B32's "but, and" made a thing the player can see and keep up: the post on the held seam goes cold, and
from now on keeping it habitable costs fuel. "The goal changes from fix the world to keep this part of it" (`spine.md`).
**Instance of:** a chip with cures in reach (the season's chores' shape), its store made by a standing on a pool that a
beat's outcome fills; lasting because its pool is long (8760 hours), not seasonal. **Fits into:** Chips, Standing actions,
Cards. No engine work. Rejected: a death that care could avert (deaths on the light tier are decided on arrival); the
post abandoned (its lanes and walks stay; it costs more); the post's store frozen for good (the carts refill it).

| Store | Cap | Drawn | Notes |
|---|---|---|---|
| `cold_clock` | 8760 | never | hidden, +1 an hour from B32; W11, W13, W14 read it |
| `post_cold_left` | 8760 | never | B32 adds 8760; `post_freeze` draws 1 an hour |
| `post_ice` | 24 | never (the chip is its face) | `post_freeze` makes 0.5 an hour |

| Card / standing | Lane | Opened by | Bar (s) | Takes | Drains | Skill |
|---|---|---|---|---|---|---|
| `post_freeze` (standing) | | B32 | | 1 `post_cold_left` an hour | makes 0.5 post ice an hour | |
| `warm_post` | hands | the chip's first showing | 600 | 4 charwood | up to 12 post ice | Woodcutting |
| `{lane}_warm_post` (town card) | every lane | the chip's first showing | 2400 | 4 charwood | up to 12 post ice | |
| `carry_irons` | hands | the chip's first showing, once `holding_told` | 600 | 2 warm stones | up to 24 post ice | Spellcraft |

| Chip | Shows while | Cost (words) | Cure |
|---|---|---|---|
| `post_frozen` | post ice ≥ 12 | "the post is half frozen": the hill's walks make half their stones | `warm_post`, `{lane}_warm_post`, `carry_irons`; **no order card**; the hint dot on its first showing |

One warming a day under a rule, or a stone carried every other day. **Why charwood and warm stones:** charwood's makers
never run out, so keeping the post is uncapped; warm stones are B31's lesson used, the town's cheaper way, which needs
ruddle from a won walk. **Woodcutting warms:** stacking and lighting the post's fires is the woodcutter's.

### The beats

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| W11 | 46c | B32 + 12 h | At the post the burners' fire won't draw. The smoke lies along the ground in the still air instead of going up, and Marian banks it twice and it sulks. | down · none · grim · none · PC · none · th-town middle |
| W12 | 47b | P8 stage 5, B32 + 18 h | In the half-roofed room the scribes lay one of the deep pages flat on the table beside the player's wrist. Three of the marks on the page are the same as three on the wrist. The girl puts her finger on each. | up · none · wonder · none · PC · opens C-promise-50 · th-self middle |
| W13 | 47c | B32 + 30 h, once W11 | The carts come back from the post with its stores in the sacks frozen solid, the sacks themselves stiff as boards. | down · none · grim · stores · PC · none · th-town middle |
| W14 | 48b | B32 + 44 h, once W13 | Nicholas, the burner's son, slept at the post's fire, and didn't wake. Marian brings him in on the cart. The town sits up with him by the fire and burns him at first light, and the bedesman says the words and Nicholas's name. Afterwards the player tells Lucy and the bedesman what they did at the crack. Neither says anything. | down · none · grim · people · PC, N1, N4 · none · th-town middle |
| B33 | 48c | A52 finished, B32 | As `spine.md`. The scriptorium is roofed and lit, and the scribes can read the old letters off the deep pages now, slowly. The one who sorted the most pages reads the player's wrist: "the Hollow", and a word they sound out and nobody knows. Sorrel watches, and asks to be taught the old letters, and copies the only ones they have, off their own wrist: another place, a name nobody in town knows, and the same word. | as `beats.yaml` (up · yes · warm · stores · N8, N3 · advances C-promise-3, C-promise-10 · th-chequer start), and pays C-promise-50 |

**Mechanically:** W11 is a line. W12 is a line. W13's outcome drains up to 12 post stores (`stores`: whatever is there;
measured at 0.0-0.03 at 1008 h, so on most saves the loss is the line). W14's outcome: n25's leave (the `leaves` part,
with its eating standing stopped), the board's mark with his name (week four's tally board shape), the post's map stamp
turns cold (a place's stamp changing at an unlock, #698). B33's outcome: `tier` self-actualization, the cast `scribe`
(below), arrivals +3 (the scribes' kin, a crew join told by line), feature `script_read`, `e_seal` (a page: the two words,
no meaning), the scriptorium's stamp on the town's place, Camp 24 already lifted at P8's finish. Its cost is P8's stores
("stores").

**N8 is cast** at B33 (D-271): role `scribe`, label "the scribe", candidates n31, n32 and n33 only (item 8's authored
list), the most `{lane}_sort_pages` completions; a tie or none, the earliest declared of the three. Lines from B33's last
on name `{scribe}`; before it, "the woman with ink in her fingers", "the girl", "the older man" (the voice pass picks).

**Must-nots for day forty-six.** W14: no line says the cold killed him because of the crack, or that the player did it;
no "froze to death"; "slept and didn't wake", once; Marian says nothing in any line; the bedesman says the words and the
name, nothing more; "neither says anything" is the last fact; no line asks the player to feel anything. B33: the second
word is sounded out, never translated, never "keel" explained; the player's word and Sorrel's word are the same word,
shown side by side, never said to match; Sorrel's place name is a name nobody knows, written as the scribe reads it (the
lines brief gives it as unwritten letters, never a known place); no line says Sorrel was anything, or that the two marks
mean the same thing about two people; "the Hollow" is the valley's name as the town says it.

### O-fog (fit pass)

**What it is:** two people out of the fog road who walked toward the forge's glow and the lamps. **Instance of:** O-hammer's
shape. **Fits into:** Offers, Triggers, Stores, People (a crew join, told by line).

| Offer | Shown | Answers | Each answer |
|---|---|---|---|
| O-fog (kind `work`) | B33 + 3 h | **To the food** / **To the building** | two join in a crew (arrivals +2, told by line); keeps for good the fog fish ×1.10 or the post's warming cards −25% time (`warm_post` and its twins); the table +1 an hour |

### The night (night 49)

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| W15 | 49a | B33 + 6 h | At night, from the low ground under the fog, a call: low, two notes, and then again, nearer. The hunters, who went out by starlight in the cold, won't go out. | down · none · dread · none · PC · opens C-promise-51 · th-survive middle |
| W16 | 49d | dusk 49 (save time ≥ 1170 h), once W15 | At dusk an owl the height of a man is sitting on the hall's ridge, its face like a dish, looking down into the yard. Nobody moves. It lifts off without a sound. In the morning there are bones on the line, a mourner's, picked clean. | up · none · wonder · none · PC · pays C-promise-51 · th-survive middle |

**Mechanically:** W15 is a line on B33's clock. W16 is week seven's last beat; its feature `week_seven_end` takes the
content's one end card when it ships. No threat changes: the owl hunts the mourners in the creatures' web, and this week
that is a line.

### Side layer (day forty-six)

| Id | Kind | Thread | Gate | What happens (facts) | Decision or spend |
|---|---|---|---|---|---|
| SL50 | comfort | th-survive | `still_clock` ≥ 616 | The children hang cloths on the racks overnight in the fog, and in the morning wring them out into a pot: clean water, a cupful a cloth. | (none of its own: it shares 46d with the post's chip and P8) |

SL50 is `world.md`'s "mist-catching water", told; no rate changes.

## Levels and finds (week seven)

Measured at 1008 h (`week-seven-numbers.md`): every route stands in phase 1 of Wayfinding (21, 20, 21), Spellcraft (18, 17,
17), Arcana (15, 15, 16), Foraging (16, 16, 17) and Cooking (20, 20, 20); Scavenging, Melee and Woodcutting stand in
different phases on different routes (sharp has pushed Scavenging and Melee twice). A find sits only on a skill where every
route stands in the same phase (D-276), on the next speed-only level past typical's, and also requires a fact of a week-
seven chapter clock, so it lands inside that chapter and never shifts an earlier chapter's play (D-234's shape). A route
already past the level gets it at the fact.

| Skill | Level | Requires | Pays |
|---|---|---|---|
| Foraging | 17 | `still_three`, `still_clock` ≥ 512 | "Fog-fish: 25% less time" |
| Wayfinding | 21 | `deep_trips` ≥ 2 | "Walk the deep galleries: 25% less time" |
| Cooking | 21 | `still_three`, `still_clock` ≥ 540 | "Wash the meat: 25% less time" |
| Spellcraft | 18 | `holding_told`, `cold_clock` ≥ 6 | "Bind heat: a third more warm stones" |
| Arcana | 16 | `seam_held`, `cold_clock` ≥ 24 | "The jump on the colony: one more" (the colony's reach +1) |

No find names the chamber, the scribes, the old man's lesson, the post's cold or anything of week eight.

## The Camp

| Level | At (camp items) | Pays |
|---|---|---|
| 23 | 9 600 000, held ("?") since week six (camp measured at 9 599 996.22 on every route at 1008 h); lifted by `lamp_way` stage 6 | "Ore holds 36, was 24" (the forge takes it two at a time) |
| 24 | 10 800 000, held ("?") from day forty-three; lifted by P8's finish (stage 10) | "Charwood holds 48, was 36" (the post's warming takes it) |
| 25 | 12 000 000, held ("?") past week seven's content | (week eight) |

## Stated aims

| Aim | Starts at | Intent |
|---|---|---|
| aim_way | W2 | find a way in |
| aim_deep | B30 | see what's past the spring |
| aim_books | W8 | give the books a dry room |
| aim_post | W11 | keep the post going |

Aims are lines: no season name, no beat. aim_post stays (the post is kept for good).

## The flat check, authored order

Spine and chapter beats from W1, in landing order on typical: W1 down, W2 up, W3 up, B30 down, W5 up, W4 down, W6 up,
W7 down, B31 up, W8 up, W9 down, W10 up, B32 down, W11 down, W12 up, W13 down, W14 down, B33 up, W15 down, W16 up. Across
the week's edge: X14 up, X15 down, W1 down, W2 up. Never three turns the same. W3 is up on purpose: a down W3 ran W3, B30
and W4 three down. W6 is up on purpose: the iron holding red for a breath is the hope W7 takes back, and a down W6 ran W4,
W6 and W7 three down. W10 is up on purpose: "it can be held" is a way, and a down W10 ran W9, W10 and B32 three down. If a
route lands W4 before W5, the order is B30 down, W4 down, W5 up: still two. Outcomes: B30 yes_but, B31 yes_but, B32
no_and, B33 yes (never two clean yes in a row; the week before ended on B29 yes_but). Registers, in that order: dread,
wry, wry, dread, wry, dread, wonder, grim, grim, warm, dread, dread, grim, grim, wonder, grim, grim, warm, dread, wonder
(never three the same in a row). Costs: none, none, none, time, none, none, none, none, trust, none, none, none, people,
none, none, stores, people, stores, none, none.

**Net:** chapter beats W1 −, W2 +, W3 +, W4 −, W5 +, W6 +, W7 −, W8 +, W9 −, W10 +, W11 −, W12 +, W13 −, W14 −, W15 −,
W16 + = 0; spine B30 −, B31 +, B32 −, B33 + = 0. The week nets 0, so `week_net_up` raises nothing. The week is the
heaviest yet (a death, a held crack, the midpoint), and its texture keeps it walkable: the lamp set down neatly, the
whistle, the salty stew, the girl's finger on the marks, the owl.

The near promises: C-promise-47 opened 43b, advanced 43c, paid 43d; C-promise-48 opened 43e, advanced 44b and 44d, paid
45b; C-promise-49 opened 45d, advanced 46a, paid 46b; C-promise-50 opened 47b, paid 48c; C-promise-51 opened 49a, paid
49d. Expected flags to accept (D-277): near_untouched on the visits whose beat is about something else (43a, the turn;
44a, the first deep walk, the near question being the forge's; 45c, the scribes, before the forge floor; 46c, 47c and 48b,
the post's three days, the near question being the mark's), and thread_no_end for th-town moving from X15 to O-fog (the
acceptance week six carried, moved to the thread's new last entry). The scratch run is in `week-seven-numbers.md`,
"Verified".

## Away from the screen

- **Every planned moment plays in full on return:** W1, the chips' first showings, SL47, W2, W3, W4, W5, W6, W7, SL48,
  O-hammer, W8, W9, SL49, W10, W11, SL50, W12, W13, W14, O-fog, W15, W16, most of the two builds' stages and the walks'
  fights land while away on typical; each is revealed in order, one at a time.
- **Per absence:** night 42 → 43a brings W1 and SL47 (the refills, drains and cap are one moment with W1); B30 is A49's
  finish; W5 and W4 can share an absence (two); O-hammer, SL48 and the seams' chip can share one (three, on an overnight
  return: welcome, owner 2026-11-24); B31 is A50's; W8, W9 and SL49 can share one; B32 is A51's; W11 and the post's chip;
  W12, W13 and W14 each their own; B33 is A52's, O-fog three hours later (two on an overnight return); W15 6 h past B33;
  W16 the dusk. The design never caps an absence.
- **The 2 AM test:** the chips are answered by rules every tool-using route has written before (a chip condition), never
  offered; the deep walks, who goes, the digging and the forge's iron are flows in the mix; `lamp_way` and P8 by their
  order cards; O-hammer and O-fog by the kind's rule; the jobs in the visit they show, one-offs queued When ready; A49 to
  A52 are glowing steps shown unready with their countdowns and queueable; the walks' fights are flows; the cures are cards
  a rule can run.
- **Rebased saves:** a save past 1008 h when week seven ships gets W1 at the rebase instant; nothing else can be past.

## Sharp's floor-bound stretches

Every sharp floor this week falls before the turn. Sharp is held by mornings: B30 by A49's (1016 h), B31 by A50's (1064
h), B32 by A51's (1088 h), B33 by A52's (1136 h). Between them sharp has two far goals sharing the town: the deep walks
(who goes against the digging and the carts) and from W8 the scriptorium's iron against the tyres and the post's fuel.

## Art

All picked from the packs by `sprite-catalog` first; drawn only where the kit lacks it.

- **Grades:** the Still (week four's: flat grey, fog in the low ground, ash hanging) from W1 to week eight's turn; night 49
  (the Still's night: fog, no stars, the forge's glow the only warm light); W10's night is the crack's (the scene's night
  grade for its hours, a hidden clock as X5's).
- **World layers:** the steam flattened over the far hill (transient `horizon:lid`, from W1 to the Drift's turn); a seam of
  dry ash across the yard from B32 (a ground layer, cold-grey); the scriptorium's lit window at the hall's end from B33
  (player-made, warm).
- **Figures:** the scribes at the hall door with the box (transient `door:box`), the old man and the player at the forge
  (transient `forge:lesson`), the cart at the gate, covered (transient `gate:cart`), the owl on the hall's ridge (W16,
  transient `ridge:owl`). Four from the next valley and two from the fog: crew figures, told by line until the art adds them.
- **Journal sketches:** the salamander, the room (cot, cup, the mark over a door: no wall of marks drawn closer than the
  cellar's), the page beside a wrist, the owl.
- **The map:** the post's stamp turns cold at W14 (#698's stamp change); the town's place gains the scriptorium at B33. No
  stamp kind fits the chamber (underground), as B27's gallery.
- **Stages:** 122_still_three, 123_lamp_line, 124_lamp_moved, 125_chamber, 126_salamanders, 127_iron_red, 128_snap_back,
  129_lesson, 130_scribes, 131_floor_hot, 132_crack, 133_held, 134_post_smoke, 135_page_wrist, 136_frozen_sacks,
  137_burning, 138_seal, 139_fog_call, 140_owl.

## The journal (week seven)

| Entry | Written by | Notes (ids; text in the brief) | Numbers shown |
|---|---|---|---|
| `e_salamander` | W4 | `n_salamander_1` (glows at the gills; sits in hot vents; a lamp goes out cold near one; the bite goes white with frost) | the deep walks' odds with the lanes sent, fought, lost |
| `e_chamber` | B30 | `n_chamber_1` (a low door, a mark over it; a cot, a cup; marks in groups by the cot, the last unfinished) | none |
| `e_holding` | B31 | `n_holding_1` (a thing that keeps going needs something to hold it; stone holds small things, fed; a mind holds big ones), `n_holding_2` (what you remember is the dearest coin; nobody knows where it goes) | none |
| `e_seal` | B33 | `n_seal_1` (the wrist's marks read: the valley's name and a word nobody knows; Sorrel's: another place, the same word) | none |
| `e_days_11` | W1 | days notes on B30, B31, B32 and B33, each at its beat's step | |
| `s_sorrel_book` | `book_given` | up to six pages in week seven (D-279) | |

No note says what the room is, who the player was, what the word means, what the hold cost, or why the post went cold.
The salamander page's numbers are the week's only figures.

## Proposed canon (tentative until the lead confirms)

- C-promise-47 to C-promise-51: the chapters' near questions, as the table above.
- C-beat-193 (W1) to C-beat-208 (W16), each as its row above; C-beat-209 (B30's shape), C-beat-210 (B31's shape), C-beat-211
  (B32's shape), C-beat-212 (B33's shape).
- C-cast-41: the scribes, light tier, who came for food and shelter with a box of books: Agnes, ink in her fingers, reads
  everything twice; Simon, older, carried the box; Jane, a girl, asks what every mark means. N8 is cast per save at B33
  from the three, the one who sorted the most deep pages, labelled the scribe.
- C-cast-42: Nicholas, the burners' son, dies at the post's fire as the post goes cold after B32 (decided when he walked
  in, week five); the town sits up with him and burns him at first light; his mark goes on the board with his name.
- C-cast-43: the old man teaches the player the rules of holding at B31 without wanting to, says he doesn't know where
  spent memory goes, and holds heat in ruddle for the town afterwards; he says Lucy's stew is too salty and has a second
  bowl.
- C-creature-30: kiln-salamanders as first met: glowing at the gills in hot vents past the Warm's spring; a lamp goes out
  cold near one; their bite frosts the skin white.
- C-creature-31: the howlet as first seen in town: an owl the height of a man with a face like a dish, calling low in two
  notes from the fogged low ground, sitting on the hall's ridge at dusk on the Still's last night and leaving without a
  sound; mourner bones on the line next morning.
- C-region-26: the keel gallery's end as first entered: a low door with the player's wrist mark cut over it, a small room
  with a cot, a cup, and marks in groups scratched by the cot, the last group unfinished; the stone things step round the
  player on the way in.
- C-magic-20: rules 4 and 5 as the old man teaches them (B31): a thing that keeps going needs something to hold it and
  what holds it carries the weight; stone holds small things, fed; only a mind holds big ones; what you remember is the
  dearest coin, and nobody knows where it goes. In play: heat held in ruddle as warm stones; the player's first tries in
  iron snap back cold.
- C-season-16: the Still's third time: the wind gone, the steam flat under the fog like a lid, the drum heard from the
  yard, the fog fish again, cloths wrung out for water, bad air in the low galleries, the owl.
- C-world-48: the seam under the forge line surged and the player held it shut; the post on the same seam went cold and
  has cost fuel to keep since; the town calls it keeping the post.

## Open (content side)

1. **`lamp_way`'s stages** (6 × 4 charwood, 4 stakes, 1 cord, 2400 s) are set so it is done before A49's morning on
   typical from banked stores. If a route arrives at 1008 h without them, the lever is the stage count, never A49's morning.
2. **The deep walks** (3600 s, 2 charwood; won: 1 ruddle, 1 page), **the party side** (base 20), **the salamander**
   (base 20) and **the go-down hold** (+100%) are the simulator's to set so that on typical a walk alone loses about one in
   two and a walk with two lanes sent about one in four. Never lengthen a hands bar to move a band.
3. **P8's stages** (10 × 2 stones, 1 iron, 2 stakes, 2 cleared) are set so typical's tenth stage lands before A52's
   morning (1136 h). If iron binds, raise the smith's card's make before adding a stage; if stones bind, the post's chip's
   cost (halving the hill's stones) is the first look, never the stage's stones.
4. **The seams' chore** (damp 0.5 an hour, chip at 12, the digging −25%) and **the post's cold** (post ice 0.5 an hour,
   chip at 12, the hill's stones −50%) are set so each shows about a day unaided and an hour or so under a rule.
5. **O-hammer's meals threshold** (680) is set from sharp's play of day forty-four (meals 695.7 at B31's visit, about
   one an hour, measured: D-307), so sharp sees the offer at a visit before B31.
6. **Week eight must decide:** the Drift's turn at 1176 h (no rule retired; `damp`, `film` and `fish_rising` drained so no
   Still chip shows in the Drift); B34 (45 arrivals, met by night 49 on every route by this design, and B30); B35's P9 (the
   mining camp) and the Warm's trade, with the Warm raiders (R3 days 7-14) as the camp's threat; B36's "scavenging 50"
   (Scavenging stood at 21 in phase 2 on typical and 15 in phase 3 on sharp: rebuild from measured state); the scriptorium's
   cards on the scribe's lane; the ledger-hound (R3's rare); F4 (the forge's fall) waits for a maxed forge.
