# Week eight: from the Drift's third turn to night 56

Spoilers: this file is under `content/` and never shown to the owner. It picks up where `../week-seven/week-seven.md`
ends (W16, night 49) and runs from the Drift's third turn at save time 1176 h to the end of story day 56, the Drift's last
night, in four chapters and a night list. Numbers are targets unless `week-eight-numbers.md` marks them measured; lines
are written from `week-eight-lines-brief.md`; engineering's side is `docs/design/weeks/week-eight-plan.md`
(spoiler-free). New canon is listed at the end as proposals (tentative until the lead confirms), new decisions as D-282
to D-305.

Binding, carried: nothing is lost *because* the player was away (D-59); every return has something to spend and
something to decide (D-94); a side beat never gates a spine or chapter beat (D-97); watching earns nothing extra (the
2 AM test); D-119 (a staged hands build is run by one order card); no progress gate reads a finite pool (D-169); a
season's chore arrives with its hint dot and no ready-made rule (D-155, row 43 of `docs/design/choice-not-protection.md`);
a rule the player wrote for a chore stays when its season ends (`docs/decisions/clock.md`, D-259); a fight costs what
was put in, never what was banked, and a raided line loses cargo, never collapses (`docs/decisions/combat.md`,
`docs/decisions/people.md`, "The town"); tools and exact information arrive with what they serve, and a lock ships with
a lead-in (`docs/decisions.md`, "Tools early, choices kept").

**Beat ids.** Week eight's letter is **V** (D-282), the alphabet still running backwards. No visit label in `beats.yaml`
starts with V and no decision accepts one, so nothing collides. Beats run V1 to V16; visits are named `50a`, `51b` by the
story day they start in. Side beats continue at SL51.

**How this was written.** One lead, drafting alone, as weeks five to seven. Four lenses were drawn by code
(`python3 content/team/tools/draw_lenses.py week-eight-design --writers 4`: the habit that outlived its reason; what the
hands are doing; the oldest thing in it; what a child would notice), and every beat and side beat was put through each
before it was kept. The lines brief draws its own.

**Grounded in measured state.** Every number a gate or a build reads was set against the newest route ends CI has saved:
day forty-three's, from nightly run 46248173082 (`week-eight-numbers.md`, "What is measured"), with each figure past them
labelled as projected and by how far. Days forty-four to forty-six have shipped or are in review, but no run has saved
their ends yet; plan item 1 makes the week-seven chain's ends a stored CI step before any chapter of this week is
tuned. No gate this week reads a level: the spine's "scavenging 50" is past every skill's phase top (22), and the routes
stand in different phases of Scavenging.

## What week eight is

In the night the wind comes back warm off the far hill, and by morning the roofs are grey again and the fog has gone in an
hour. The near snare runs are torn up and buried. The player re-lays the line, the way only the player ties them, and at
first light finds tracks along it: two feet and a stick, stopping at every snare. At the last snare an old woman is
crouched with her stick across her knees, tying it back where the wind knocked it loose, in the player's knot. She looks at
the knot, then at the player's face, a long time, and says nothing. She asks Lucy for a place by the fire, and from then on
she works near the player.

The forge wants more ore than the town's digging gives, and the best seam is in the Warm's gallery by the spring. The town
builds a camp there, and men with ash on their faces come for it in the dark: the Warm who split from the elder and raid.
The elder will trade, but only with "one of the Hold's", and only with the player, and her price is steep. While the goods
are counted she asks the town's old carrier, as guests are asked, whose he is; he gives his dead wife's name, and she
scratches it on the crack's lip and says it into the crack before anyone thinks to stop her. Days later he can't call up
her face.

The old woman walks the player out to the ruin they woke in, counts paces from the stone, and stamps her stick: the hall
stood here. Under the ash is a floor, and a stool on it short in one leg; under that floor another, older; and under that
another. In every layer a stool, short on the same leg. The bedesman says the words over the layers; Lucy stands at the
edge and doesn't come down. Then the causeway: the camp's stone laid out over the drowned ash flats toward a hill with
towers on it, Lucy running the work; Sorrel won't set foot on it. On the Drift's last night there are lights on the far
hill, and warm air comes over the slurry; at dusk a paper wasp lands on the scribe's table with a scrap of the old letters
in its jaws.

What the player feels, in order: the season back (ash, roofs, the warm wind), the dry joke (the snares were always the
player's job), unease (tracks with a stick), the week's ★ with its turn the player completes (someone knows my knot; I
haven't aged), warmth (she ties snares beside you), purpose (the camp), dread (raiders who are people), the dry joke again
(the elder's terms and price), the grim cost (a name said into a crack), purpose (the dig, her stick on the ash), dread
(a stool short in one leg, then another), the turn the player completes (again, and again), wonder (towers across the
slurry), grim work (the causeway), and a close of strangeness (lights where nobody lives; a wasp with writing).

Week seven was the back half's midpoint; week eight turns it toward the past: B34 and B36 are the two halves of one
reveal (someone remembers the player from before; the player has done all this before), and B35 shows the cost the
world already pays in faces.

## The four chapters

| Chapter (file) | Beat span | Story time | Near question (proposed canon) | Typical span |
|---|---|---|---|---|
| Day fifty (`day_fifty.toml`) | V1 → B34 ★ | day 50 | C-promise-52, *who walks the snare line?* opened V3, paid B34 | 1176-1194 h |
| Day fifty-one (`day_fifty_one.toml`) | B34 → B35 | days 50-51 | C-promise-53, *will the Warm let you dig?* opened V5, advanced V6 and V7, paid B35 | 1188-1220 h |
| Day fifty-two (`day_fifty_two.toml`) | B35 → B36 | days 51-53 | C-promise-54, *what is under the ruin?* opened V9, advanced V10 and V12, paid B36 | 1208-1266 h |
| Day fifty-three (`day_fifty_three.toml`) | B36 → night 56 | days 53-56 | C-promise-55, *will the road reach the hill?* opened V13, advanced V14, paid B37; then C-promise-56, *what lives across the flats?* opened V15, paid V16 (the night's own list, `day_fifty_six_night`, as `day_forty_nine_night`) | 1256-1344 h |

The calendar holds both ends: the Drift's turn is a clock beat at 1176 h (4 233 600 s) and the Clear's (week nine) at
1344 h, so story days 50 to 56 are calendar days 50 to 56. Between, B34 to B37 are play-driven and held on sharp by
morning floors; every sharp floor this week falls before the turn.

**What each chapter teaches, one new system at most per visit:** day fifty, the season's return with its two old chores
firing the player's old rules, and a line built from banked stores; day fifty-one, an outpost (the mining camp), a
standing raid on it by people and the watch that holds it, and an arrival; day fifty-two, the trade only the player may
make, the dig, the camp's own Drift chore, the scribe's cards and an arrival offer; day fifty-three, the causeway, a
side beat on a clock, an ending offer, a region opened, and the week's night.

**What changed from `spine.md` and `beats.yaml`, and why:**

1. **B34's gate is A53 and V1** (D-284, amended by D-307: the arrivals count is not read), not "45 arrivals + B30" alone. Both halves are met before
   the week opens on every route (arrivals reach 45 at O-fog, night 49; B30 landed on day 43), so without a hold B34 would
   fire on night 49. It is held by a morning (A53 ready at 1184 h, first light of day 50) after a line built from banked
   stores, as B30 was.
2. **B35's gate is A54 and B34** (D-288): the player's glowing step to the elder, shown at P9's last stage and ready at
   the morning of day 51. P9 is the gate's play half, as `beats.yaml` has it.
3. **B36's gate is A55 and B34** (D-291), not "B34 + scavenging 50": Scavenging stood in different phases on different
   routes (measured), and level 50 is past every phase's top. A55 shows at the dig's last stage and is ready at the
   morning of day 53. The dig trains Scavenging, as the spine's gate meant.
4. **B37's gate is A56 and B36** (D-295): the step at the causeway's end, shown at P10's last stage and ready at the
   morning of day 55. R4 opens at B37 (its clock starts); R4's roster is week nine's.
5. **The porter is n44** (D-290), a light-tier carrier who joins with the camp at V5, so the player has met him before
   B35; his name and his wife's are drawn by code.
6. **SB-face is on a clock B35 starts** (D-290): 96 hours after B35, as `beats.yaml`'s four days; O-price is offered
   two hours after it (D-292).
7. **The Drift keeps week two's grades** (D-302): one brown dark by day, one story night (night 56, V16).

## Decided here: what week seven left to week eight

**1. The Drift's turn and the Still's leftovers (D-283).** At 1176 h the Still's `still_left` is spent on sharp and
whenever and holds under an hour on typical (W1 fired at 1008.6 h there: estimate), `damp_left` holds under an hour
on every route (B30 landed 1023.5-1025.4 h, measured, and the pool draws 1 an hour from there), and `film`,
`fish_rising` and `damp` stand wherever the player left them. The turn drains `still_left`, `damp_left` and
`fish_rising` each on its own one-item pool (D-221), and starts the drains of `film` and `damp` only once their pools stand
at 0 (`docs/adding-content.md`: a chip store drained while its pool still feeds it is left above 0, measured on day
forty-three). No rule is retired: the player's rules on `ashed` and `foul_air` stay, unfired, until the Still returns.
The post's cold (`post_ice`) is lasting and carries on.

**2. B34 (D-284, D-307).** See the change above. The arrivals count is met before the turn and not read, and the snare line is its
play half.

**3. B35's outpost and the region's human threat (D-286, D-287).** The mining camp, the Warm raiders on it, and the watch
that holds them. See "The mining camp (fit pass)" and "The raiders (fit pass)".

**4. B36 (D-291).** See the change above.

**5. The scriptorium's cards (D-294).** The building B33 finished gains its cards on the scribe's lane, by its cast feature
and the three candidate lanes only (`docs/adding-content.md`: a cast require lists only the role's candidate lanes).

**6. The stores week seven left with no sink** (roots, ashed ground, wraps, scrap, clay, tallow, at their caps on every
route at 1008 h and again at day forty-three's end: measured). This week's sinks: the snare line takes scrap; the trade's
price takes wraps, roots and tallow; the dig takes tallow; the camp's chore cure takes wraps; `j_camp_oven` takes clay;
`j_door_sacking` takes wraps. Ashed ground is left alone (no beat needs it; noted for week nine).

**7. F4, the seam-worm, the keeper patrols on the supply line and the ledger-hound** stay out (D-305): R3's days 15+
roster and its rare are week nine's or later, and the forge is not maxed.

## Finite pools: nothing progress needs can run out

Owner direction, binding: no finite resource can lock a careless player out of content or progress. **Every store a
gate or a required build reads has a maker that never runs out**; the season's pools feed only things the story does not
wait on.

| Finite pool | Filled by | Drawn by | What reads it | Lock possible? |
|---|---|---|---|---|
| `drift_left` (+336) | V1, through a one-hour standing | `ashfall` (2 an hour) | nothing: it times the roofs' chore | no: machinery |
| `track_left` (+168) | V1, the same | `track_drift` (1 an hour) | nothing: it times the track's chore | no: machinery |
| `bloom` (+2000), `bear_sign` (+6) | V1, the same | the fungus cards, `hunt_bear` | nothing: optional gifts | no |
| `camp_ash_left` (130) | B35 | `vent_breath` (1 an hour) | nothing: it times the camp's chore | no: machinery |
| the drains' pools (1 each) | V1, and each drain's start | each drain | nothing | no: machinery |

| Store progress takes this week | Taken by (required) | Its makers | Optional takers |
|---|---|---|---|
| scrap | `snare_line` (8) | the scavenging cards, uncapped | |
| cord | `snare_line` (4) | `n4_cord` and the cord cards, uncapped | `j_dig_ladder` |
| stakes | `mining_camp` (12), `dig_hall` (12), `causeway` (24) | the stakes cards, uncapped | `j_dig_ladder`, `j_flats_poles` |
| stones | `mining_camp` (12), `causeway` (24) | the hill's walks, the everyday cards, uncapped | |
| iron | `mining_camp` (6) | `forge_iron`, `{lane}_forge_iron`, uncapped | |
| tallow | `dig_hall` (6) | the rendering cards, uncapped | the trade |
| seam stone | `causeway` (24) | `quarry`, `{lane}_quarry` (the camp), uncapped | none |
| `deep_trips`, `marks_learned` | nothing this week | | counts, never drawn |
| eel oil, charts, ruddle | nothing required | the trade; the scribe's card; won deep walks and the trade | `light_camp`, `mark_flats`, `bind_heat` |

Shapes that needed care: **the raiders take seam stone**, P10's input, so a lost raid slows the causeway. The raid fights
once an hour and takes one stone a loss; the hands' quarry alone makes six an hour at full and more than the worst
raid takes at any hands share of a tenth or more, so an unwatched camp makes the causeway later, never shut (the
numbers file).
**The trade is the player's only**, hands-only by the elder's terms, and nothing required takes what it gives. **The
camp's chore halves the quarry while it shows**; the chore's pool ends at the Clear's turn, and a halved quarry still out-
makes the raid. **Scrap and tallow have no maker that never runs out** (scrap only from finds, tallow only from the
bear), so nothing required takes either: the snare line takes cord and stakes, the dig charwood and stakes.

## Day fifty (V1 → B34 ★): who walks the snare line?

In the night the wind comes back warm off the far hill. By morning the roofs are grey with ash again and the fog is gone in
an hour. The near snare runs are torn up and buried. Lucy hands the player a coil of cord: the snares were always the
player's job, because nobody else's hold. The player re-lays them, and at first light there are tracks along the line in
the new ash: two feet and a stick, stopping at every snare.

### The pull, visit by visit

| Visit | Gap before | What moves the near question | The question the player carries out | Beat |
|---|---|---|---|---|
| 50a | after night 49 | the wind back, warm; ash on the roofs; the fog gone | (the season again) | V1; side SL51 |
| 50b | 3-9 h | the near runs torn up; Lucy's coil | | V2 |
| 50c | 3-9 h | tracks in the ash: two feet and a stick | who walks the snare line? | V3 (opens) |
| 50d | 0-9 h | an old woman at the last snare, tying your knot | (who is she?) | B34 ★ (pays) |

### Timeline

| Visit | The player does | What appears, and the step that opened it | Scene | Line moments |
|---|---|---|---|---|
| 50a (3-5 min) | reads V1; the roofs' chip comes back and the old rule fires (or the chip shows, with its hint dot, on a route with no rule); the bloom and the bear's sign; reads SL51 | V1 at 1176 h: `drift_three`, the Drift's grade, `drift_back`, the three drains and their follow-ons, `j_door_sacking` on the countdown; SL51 at `drift_clock` ≥ 1010 | the brown dark, ash falling, the roofs thick with it (week two's grade) | l_v1_1 to l_v1_3, l_bloom_again (SL51) |
| 50b (3-5 min) | reads V2; meets `snare_line` and its order card; the bloom against the line | V2 at `drift_clock` ≥ 1011, once V1: `snare_line`, its order card, aim_snares | | l_v2_1, l_v2_2 (V2), l_snare_line_shown |
| 50c (3-5 min) | reads V3; the line's stages against the roofs' cure | V3 at `snare_line` stage 2 | | l_v3 (V3) |
| 50d (3-6 min) | taps or has queued **Walk the line** (A53), shown at the line's last stage with its countdown; reads B34 | A53 ready at `drift_clock` ≥ 1016 (1184 h, first light of day 50); B34 at its finish, once arrivals ≥ 45 | an old woman with a stick at the far end of the snare runs (transient `snares:margaret`) | l_b34_1 to l_b34_5 |

### The Drift, again (fit pass)

**What it is:** the third Drift, the second written. **Instance of:** week five's Drift (Y1: the turn, the roofs' chip and
its cures with no order card, the track's chore, the bloom and the bear's sign refilled) and week seven's turn (the last
season's leftovers drained each on its own pool, no rule retired). **Fits into:** Clock, Triggers, Standing actions,
Cards, Chips. No season state, no new clock: the season reads `drift_clock`, which has run since B8 (1008 at 1176 h,
projected from day forty-three's ends: the clock runs one an hour). **New only in** its third chore, at the mining camp
(day fifty-two).

| Store | Cap | Drawn | Notes |
|---|---|---|---|
| `drift_left` (week two's) | 336 | never | `drift_back` adds 336; `ashfall` draws 2 an hour, so the roofs' ash stops at 1344 h, the Clear's turn |
| `track_left` (week five's) | 144, raised to 168 by V1 (sourced `t_v1`) | never | `drift_back` adds 168; `track_drift` draws 1 an hour, so the track's chore ends at the Clear's turn |
| `bloom`, `bear_sign` (week two's) | as shipped | yes | `drift_back` adds 2000 and 6 |
| `drift_refill_left` | 1 | never | V1 adds 1; `drift_back` draws it in an hour and adds the refills |
| `still_left_end_left`, `damp_left_end_left`, `fish_end_left` | 1 each | never | V1 adds 1 each; each drain empties its store within the hour |
| `film_end_left`, `damp_end_left` | 1 each | never | added by a trigger on `still_left` at 0 and on `damp_left` at 0, after V1; each drain empties its chip store within the hour |

| Card / standing | Opened by | Takes | Makes |
|---|---|---|---|
| `drift_back` (standing) | V1 | 1 `drift_refill_left` an hour | 336 `drift_left`, 168 `track_left`, 2000 `bloom`, 6 `bear_sign` an hour |
| `still_left_ends`, `damp_left_ends`, `fish_ends` (standings) | V1 | 1 of its own pool an hour | drains 168 `still_left`, 150 `damp_left`, 24 `fish_rising` an hour |
| `film_ends`, `damp_ends` (standings) | the pool's trigger | 1 of its own pool an hour | drains 24 `film`, 24 `damp` an hour |

| Chip | Shows while | Cost (words) | Cure |
|---|---|---|---|
| `ash_laden` (week two's) | roof ash ≥ 16 | "rest slower" (as shipped) | `clear_roofs`, `{lane}_clear_roofs`, as shipped; **no order card**: the player's rule from week two or five fires again |
| `drifted` (week five's) | road ash ≥ 12 | "the carts go slower" (as shipped) | `clear_track`, `{lane}_clear_track`, as shipped; **no order card**: the player's rule from week five fires again |

**The roofs and the track come back as they were:** a returning player meets what they learned in weeks two and five, and
a rule saved then fires. The first visit's decision is the bloom against the line's stages, and who climbs the roofs.

### The snare line (fit pass)

**What it is:** the near snare runs, re-laid after the wind tore them up: pegs, cord, and the player's knot. **Instance
of:** a staged hands build run by one order card (`lamp_way`'s shape), finished by the player's glowing step shown at
its last stage with a morning countdown (A49's). **Fits into:** Cards, Standing orders, Triggers, Stores. No engine work.
Rejected: a level row on A53 (D-233; nothing the spine reads is a level); the arrivals count alone (met on night 49, so
B34 would land in week seven's last visit); a snare card that rolls for the knot (a beat never rolls).

| Card | Lane | Opened by | Stages | Bar (s) | Takes (each stage) | Pays |
|---|---|---|---|---|---|---|
| `snare_line` | hands (`only_player = "story"`: the player's knot) | V2 | 4 | 1800 | 2 cord, 1 stakes | stage 2: V3; stage 4: A53 shown |
| `walk_the_line` (A53) | hands | shown at `snare_line` stage 4 | | 600 | nothing (so its face draws the countdown) | B34 (glows; story, no odds) |

`snare_line`'s order card: "when cord reaches 2, work on the snare line". Totals: 8 cord, 4 stakes, 2 h of hands. Cord stood
at 11.1 of 12 and stakes at 36 of 36 at typical's day-forty-three end (measured; sharp's and whenever's in the numbers
file), so the line is bound by hands time and B34 by A53's morning. **Why only the player:** the line is the one the
player's knot holds, which is the beat; the town's own snares stay week one's cards.

### Margaret (fit pass)

**What it is:** N9, a fixed notable, joining at B34 with her own split. **Instance of:** B29's join of N6 (a named lane,
`own_split`, `told = "line"`, the belonging tier's arrivals), with one card of her own. **Fits into:** People (joins,
`own_split`), Cards. No engine work.

- **n43** is N9, Margaret (`cast.md`, fixed: the name is the cast's, not drawn). Late forties, walks with a stick. Lines
  name `{n43}` from B34's last line on; before it, "an old woman", "the woman with the stick".
- Her card: `n43_snares` (town card, n43 only): 2400 s, 1 cord → 2 catch, the near runs worked beside the player's.
  "Works near you" is in the lines and the scene (by day she stands at the snare runs, her card's site, where the
  player's line is), never a rate.

| Card | Lane | Opened by | Bar (s) | Takes | Makes |
|---|---|---|---|---|---|
| `n43_snares` (town card) | n43 only | B34 | 2400 | 1 cord | 2 catch |

### The beats

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| V1 | 50a | 1176 h (`after_time` 4 233 600 s) | In the night the wind comes back, warm, off the far hill. By morning the roofs are grey with ash again and the fog is gone in an hour; the far hill's steam stands up straight and bends with the wind. | down · none · grim · none · PC · none · th-survive middle |
| V2 | 50b | `drift_clock` ≥ 1011, once V1 | The wind has torn up the near snare runs and buried them. Lucy hands the player a coil of cord: the snares were always the player's job, because nobody else's hold. | up · none · wry · none · PC, N1 · none · th-past middle |
| V3 | 50c | `snare_line` stage 2, once V2 | At first light there are tracks in the new ash along the line: two feet and a stick, stopping at every snare, and going on. | down · none · dread · none · PC · opens C-promise-52 · th-past middle |
| B34 ★ | 50d | A53 finished, V1 (D-307) | As `spine.md`. At the last snare an old woman is crouched with her stick across her knees, tying the snare back where the wind knocked it loose, in the player's knot. She looks at the knot, then at the player's face, a long time, and says nothing. At the fire she asks Lucy for a place, and a hall, and people; from then on she works near the player. | as `beats.yaml` (down · no · warm · trust · N9, PC · advances C-promise-2 · th-past middle), and pays C-promise-52 |

**Mechanically:** V1 is a trigger at 4 233 600 s (`season = true`) whose outcome unlocks `drift_three`, `drift_back`, the
three drains, adds their pools, the track's cap entry and `j_door_sacking` on the countdown; two triggers on `still_left`
and `damp_left` at 0 (each requiring `drift_three`) add the follow-on pools and unlock `film_ends` and `damp_ends`. V2
shows `snare_line` and its order card. V3 is a line. B34's outcome: n43 joins (`own_split`, belonging, arrivals +1, the
table +1 an hour), `n43_snares`, feature `knot_known`, and `e_days_12`. Its cost is trust (the player has been
recognised and cannot say by whom or from when). A save rebased past 1176 h when week eight ships gets V1 at the rebase
instant.

**B34's must-nots:** no line says she knows the player, that she has seen the knot before, where she learned it, or how
old she was; "you haven't aged a day" is design intent, never a line: she looks at the face "a long time"; no line names
the town she came from; nobody names what she thinks; she says nothing to the player in B34; her name comes from Lucy,
at the fire, last.

### Side layer (day fifty)

| Id | Kind | Thread | Gate | What happens (facts) | Decision or spend |
|---|---|---|---|---|---|
| SL51 | find | th-survive | `drift_clock` ≥ 1010 | In the scrub the shelf fungus is out again overnight, wet and pale, and the children come in with their arms full. | the bloom against the line's stages in the hands' mix (the cards are week two's) |

## Day fifty-one (B34 → B35): will the Warm let you dig?

The forge eats ore faster than the town's digging gives it, and the smith says the best seam is in the Warm's gallery by
the spring. The town lays out a camp there; an old carrier who came up the road behind the Drift's first carts carries
twice his share and talks the whole way about his wife's bread. Men with ash on their faces come for the half-built camp
in the dark. Then word from the elder: she'll trade, but only with one of "the Hold's".

### The pull, visit by visit

| Visit | Gap before | What moves the near question | The question the player carries out | Beat |
|---|---|---|---|---|
| 50e | 3-9 h | the old woman's snares beside yours | | V4 |
| 50f | 3-9 h | the smith's ask; the camp laid out; the carrier | will the Warm let you dig? | V5 (opens) |
| 51a | 3-9 h | the old carrier's bread | | side SL52 |
| 51b | 3-9 h | ash-faced men round the camp in the dark | | V6 (advances) |
| 51c | 3-9 h | the elder's word: only one of "the Hold's" | (what does she want?) | V7 (advances) |
| 51d | 0-9 h | the trade, and a name said into the crack | | B35 (pays) |

### Timeline

| Visit | The player does | What appears, and the step that opened it | Scene | Line moments |
|---|---|---|---|---|
| 50e (3-5 min) | reads V4; Margaret's card and share | V4 at B34 + 3 h | Margaret at the snare runs (transient `snares:margaret`, held) | l_v4 (V4) |
| 50f (3-5 min) | reads V5; meets the carrier, P9 and its order card | V5 at B34 + 6 h: n44 joins, `mining_camp` (P9), its order card, aim_camp | a figure with a load at the gate (transient `gate:carrier`) | l_v5_1 to l_v5_3 (V5), l_camp_shown |
| 51a (3-5 min) | reads SL52; P9's stages against the forge's iron | SL52 at B34 + 10 h | | l_bread (SL52) |
| 51b (3-5 min) | reads V6; meets the raid, the camp's watch and its odds | V6 at P9 stage 3 and V5 + 8 h: `e_raiders` (the raid and the keep-camp cards came at the third stage) | | l_v6_1, l_v6_2 (V6) |
| 51c (3-5 min) | reads V7; meets **Go down to the elder** (A54), shown with its countdown; the camp's cards | V7 at P9 stage 6: the camp's cards, A54 shown, Camp 25 lifted | the camp at the spring (off the scene: lines) | l_v7_1, l_v7_2 (V7) |
| 51d (3-6 min) | taps or has queued A54; reads B35 | A54 ready at `drift_clock` ≥ 1040 (1208 h, first light of day 51); B35 at its finish | (lines only: the Warm's gallery is not a scene) | l_b35_1 to l_b35_6 |

### The mining camp (P9) (fit pass)

**What it is:** a camp of huts and a hoist on the Warm's gallery by the spring, where the seam runs thick; an outpost.
**Instance of:** the logging post (P4: an outpost is a building far away whose upkeep is a line in the town's ledger,
`docs/decisions/people.md`, "The town"), built as a staged hands build run by one order card (P8's shape), with the
cards that open at its finish on the town's lanes. **Fits into:** Cards, Standing orders, Triggers, Stores, People
(crews' kinds). No engine work. Rejected: a camp state with its own stock (the camp is cards and a store); a cart line to
the camp (the gallery is reached from the lift; the post's carts stay the post's); the camp opening R3's days 15+ roster
(week nine's).

| Card | Lane | Opened by | Stages | Bar (s) | Takes (each stage) | Pays |
|---|---|---|---|---|---|---|
| `mining_camp` (P9) | hands | V5 | 6 | 2400 | 2 stakes, 1 iron, 2 cleared | stage 3: the raid starts (feature `camp_half`); stage 6: V7, the camp's cards, A54 shown, Camp 25 lifted |
| `go_to_elder` (A54) | hands | shown at P9 stage 6 | | 600 | nothing | B35 (glows; story, no odds) |

P9's order card: "when iron reaches 1, work on the camp". Totals: 12 stakes, 6 iron, 12 cleared, 4 h of hands. **What
binds it:** iron (the forge, both shares) and hands time; cleared stood at 72 of 72 at day forty-three's end on every
route (measured) and P8 takes 20.

**The camp's cards** (at P9's finish):

| Card | Lane | Bar (s) | Takes | Makes | Skill / holds |
|---|---|---|---|---|---|
| `quarry` | hands | 1800 | nothing | 3 seam stone | Scavenging |
| `{lane}_quarry` (town card) | the road crew (`kinds = ["road"]`) and n44 | 2400 | 1 smoked (the camp's bread) | 3 seam stone | |
| `{lane}_keep_camp` (town card) | every lane `{lane}_go_down` runs on, and the road and field crews | 2400 | nothing | nothing | holds `camp` +100% while it runs (`stake = "side"`) |

`seam_stone` caps at 12, raised by Camp 26 (below). **Why Scavenging:** the hands' work at the camp is breaking seam
stone out of the gallery wall, the digging Scavenging already trains. **Why smoked:** the camp's upkeep is food out,
stone back (`docs/decisions/people.md`, outposts); the camp's quarrymen eat from the town's table at the camp.

### The raiders (fit pass)

**What it is:** the Warm who split from the elder and raid: people, faces smeared with ash, who come for the camp in the
dark and go with what they can carry. **Instance of:** the line's raids (week five's `raid_line`: a standing fight on a
side, its losses taking cargo, a town card holding the side while it runs, a step on the region's clock). **Fits into:**
Combat (a side, a threat, a standing fight), Cards, Triggers, Knowledge. No engine work. Rejected: a death on a lost raid
(deaths are decided on arrival; the raiders are people and a lost raid is cargo taken, never a killing); raids scaled to
the camp's watch (threats ramp by region and time, never by defences: `docs/decisions/combat.md`); the raiders as
monsters (`creatures.md`: never monsters).

| Store | Cap | Drawn | Notes |
|---|---|---|---|
| `camp_fought` | 20000 | never | the raid's tally |
| `camp_lost` | 20000 | never | the raid's tally |
| `seam_stone` | 12 | yes | the raid's loss pool |

| Standing | Opened by | Fight |
|---|---|---|
| `raid_camp` | P9 stage 3 (`camp_half`) | side `camp`, threat `raider`, one an hour (`fights_per_hour` 1, the engine's least), a loss takes 1 seam stone (nothing when none is there) |

| Side | Base | Notes |
|---|---|---|
| `camp` | 10 (placeholder) | the camp's own; each lane on watch adds its hold while its card runs; `light_camp` adds its own |

| Threat | Base | Step |
|---|---|---|
| `raider` (R3, days 7-14) | 10 (placeholder: unwatched, about one in two lost; one lane on watch, one in three; two, one in four) | V8: +25% (sourced `t_v8`, the split's answer to the trade: a story time step, never the camp's watch) |

**What the player decides:** who keeps watch at the camp, against what each makes at home; whether to light the camp with
eel oil from the trade (day fifty-two); and how much quarry share to give the hands against the raid's take. The raid's
face shows the odds with the lanes on watch now, before anything is set (`docs/decisions/combat.md`, "A card that holds a
side ... is listed with its share in that side's strength").

**The lead-in:** the raid and the keep-camp cards arrive together at P9's third stage, with Lucy's line ("someone sleeps
at the camp from now on": `l_keep_camp_shown`), so the watch is there before the first raid is fought; the cards carry the
hint dot on their first showing; V6 writes `e_raiders` with the odds with the lanes on watch.

### The porter (fit pass)

**What it is:** an old carrier who came up the road behind the Drift's first carts and stays to carry for the camp.
**Instance of:** a light-tier join told by line (`told = "line"`), handed to a crew at the join (`docs/decisions/people.md`,
"The mark": a newcomer the story does not single out is handed to a group). **Fits into:** People. No engine work.

- **n44**, William (drawn: `content/team/tools/draw_names.py`, `LATER`, on after n33 in the same stream). A man of sixty
  or so, carries twice his share, talks about his wife's bread the whole way. Light tier: one fact. His wife is
  Christiana (drawn the same way: no lane, only the name he gives at B35). He joins the road crew (`group`), and the
  camp's quarry lists his lane beside the crew's.

### The beats

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| V4 | 50e | B34 + 3 h | The old woman sets snares beside the player's, the same knot, without looking at her hands. The children watch her hands instead of the snares. | up · none · warm · none · N9 · none · th-past middle |
| V5 | 50f | B34 + 6 h | `{smith}` says the forge eats ore faster than the digging gives it, and the best seam is in the Warm's gallery by the spring. Lucy lays out a camp there. An old carrier who came up the road behind the carts says he'll carry for it. | up · none · wry · none · N7, N1, PC · opens C-promise-53 · th-seams middle |
| V6 | 51b | P9 stage 3, V5 + 8 h | In the dark, men with ash smeared on their faces come round the half-built camp. In the morning their bare footprints are in the ash all round it. They are the Warm, or were. | down · none · dread · none · PC · advances C-promise-53 · th-seams middle |
| V7 | 51c | P9 stage 6, once V6 | A boy from the Warm comes up to the finished camp with word from the elder: she will trade, but only with one of "the Hold's", and he points at the player. | up · none · wry · none · PC · advances C-promise-53 · th-seams middle |
| B35 | 51d | A54 finished, B34 | As `spine.md`. The elder deals only with the player and names a steep price in goods. While the goods are counted she asks the old carrier, as guests are asked, whose he is. He gives his late wife's name. She scratches it on the crack's lip and says it into the crack before anyone thinks to stop her. | as `beats.yaml` (up · yes_but · wry · stores · PC · advances C-promise-13, C-promise-17 · th-seams end), and pays C-promise-53 |

**Mechanically:** V5: n44 joins (`told = "line"`, the road crew, arrivals +1, the table +1 an hour), P9 and its order card,
aim_camp. P9's third stage starts `raid_camp` and shows the keep-camp cards with `l_keep_camp_shown`; V6 writes `e_raiders`. V7: the camp's cards, A54 shown. B35's outcome: the trade
card and `eel_oil`, `light_camp`, the camp's chore (`camp_ash_left` 130 and `vent_breath`; the chip and cures wait for
the chip), the hidden `camp_clock` (V8, V9, O-split, V11, SB-face read it), feature `warm_trade`, and `e_warm`. Its cost
is the price ("stores": the first trade's goods).

**V6 is on time, never on a loss.** Its gate reads the camp's third stage and a clock, so a well-watched camp never
waits longer for the story, and its facts are true whether the night's raid was won or lost (the raid's own lines say
which).

**B35's must-nots:** no line says what the custom does to the one who gives the name; "the Hold's" is the elder's word,
never explained; no line says the player is anything; William says his wife's name and nothing else about her in B35;
nobody in B35 knows yet that anything was taken; the price is goods, named plainly, and nobody argues.

### Side layer (day fifty-one)

| Id | Kind | Thread | Gate | What happens (facts) | Decision or spend |
|---|---|---|---|---|---|
| SL52 | thread | th-town | B34 + 10 h | William carries two sacks up the camp road and talks the whole way about his wife's bread: the crust, how she slapped the loaf to hear it. The carriers walk behind him to listen. | P9's stages against the forge's iron (who works the forge) |

## Day fifty-two (B35 → B36): what is under the ruin?

The split hit the camp harder after the trade. The old woman walks the player out to the ruin they woke in, counts paces
from the stone, and stamps her stick on the ash: the hall stood here. Two of the Warm come up to the gate and ask to stay;
Lucy stands at the edge of the drowned flats with a block of the camp's stone. The dig goes down: a floor under the ash,
and a stool on it, one leg short; under that floor, another floor.

### The pull, visit by visit

| Visit | Gap before | What moves the near question | The question the player carries out | Beat |
|---|---|---|---|---|
| 51e | 3-9 h | the split back, more of them | | V8 |
| 51f | 3-9 h | her stick on the ash: the hall stood here | what is under the ruin? | V9 (opens) |
| 52a | 3-9 h | two of the Warm at the gate | | O-split |
| 52b | 3-9 h | a floor under the ash; a stool, one leg short | | V10 (advances) |
| 52c | 3-9 h | Lucy at the flats with the camp's stone | (a road?) | V11 |
| 52d | 3-9 h | the old woman shows the children the knot | | side SL53 |
| 52e | 3-9 h | another floor under the first; another stool | | V12 (advances) |
| 53a | 0-9 h | down into the dig: a stool in every layer | (again) | B36 (pays) |

### Timeline

| Visit | The player does | What appears, and the step that opened it | Scene | Line moments |
|---|---|---|---|---|
| 51e (3-5 min) | reads V8; the camp's watch against the raid's new odds; the first trade by hand | V8 at `camp_clock` ≥ 6: the raider's step | | l_v8 (V8) |
| 51f (3-5 min) | reads V9; meets `dig_hall` and its order card; the dig against the camp's quarry | V9 at `camp_clock` ≥ 10, once V8: `dig_hall`, its order card, aim_dig, `j_dig_ladder` waiting on the countdown | Margaret at the ruin, her stick on the ash (transient `ruin:stick`) | l_v9_1, l_v9_2 (V9), l_dig_shown |
| 52a (3-5 min) | answers **O-split**, or the kind's rule has; meets the camp's chip with its hint dot | O-split at `camp_clock` ≥ 14; `camp_choked` at camp ash ≥ 12 (about B35 + 24 h) | two figures at the gate with their faces washed (transient `gate:warm`) | l_split_1, l_split_2 |
| 52b (3-5 min) | reads V10; the dig's stages | V10 at `dig_hall` stage 2 | | l_v10 (V10) |
| 52c (3-5 min) | reads V11; meets `causeway` (P10) and its order card; the scribe's cards | V11 at `camp_clock` ≥ 20, once V10: `causeway`, its order card, aim_road, `{lane}_read_pages` on the scribe's lane, `charts`, `mark_flats` | Lucy at the flats' edge (off the scene: lines) | l_v11_1, l_v11_2 (V11), l_causeway_shown |
| 52d (3-5 min) | reads SL53; the causeway's stone against the dig's stakes; a job | SL53 at `camp_clock` ≥ 26 | | l_knot_children (SL53) |
| 52e (3-5 min) | reads V12; meets **Go down into the dig** (A55) at the dig's last stage | V12 at `dig_hall` stage 5; A55 shown at stage 6 | | l_v12 (V12) |
| 53a (3-6 min) | taps or has queued A55; reads B36 | A55 ready at `drift_clock` ≥ 1088 (1256 h, first light of day 53); B36 at its finish | the dig by the ruin, its layers (the scene's new piece: a pit by the stone, stepped) | l_b36_1 to l_b36_6 |

### The trade (fit pass)

**What it is:** the Warm's trade, at last: the elder's goods for the town's, at her steep price, made only by the player.
**Instance of:** a hands card turning stores into stores (the latch's shape), held to the player's lane by its story
(`only_player = "story"`: the elder deals only with the player), and a card that holds a side while it runs (the torch's
`while_running`). **Fits into:** Cards, Stores, Combat (a side's hold). No engine work. Rejected: an exchange screen with
prices (a store-shaped mechanic, `docs/decisions/principles.md`, "Never"); a town twin (the elder's terms are the beat);
the trade feeding anything required (the player alone can run it).

| Card | Lane | Opened by | Bar (s) | Takes | Makes | Skill / holds |
|---|---|---|---|---|---|---|
| `trade_warm` | hands (`only_player = "story"`) | B35 | 1800 | 3 wraps, 6 roots, 1 clay (the steep price) | 4 eel oil, 1 ruddle | Cooking (the Warm's salt and eel, tasted and weighed) |
| `light_camp` | hands | B35 | 2400 | 1 eel oil | nothing | holds `camp` +100% while it runs (clean-burning lamps round the camp at night) |
| `{lane}_light_camp` (town card) | every lane `{lane}_keep_camp` runs on | B35 | 2400 | 1 eel oil | nothing | holds `camp` +100% while it runs |

`eel_oil` caps at 12. **What the player decides:** the trade's goods (wraps, roots and clay, stores that sat at their caps
for two weeks: measured) for oil that lights the camp against the raid, and ruddle that feeds held heat (`bind_heat`)
for the post; against keeping the hands on the quarry and the dig. **Why Cooking:** the elder's goods are salt, eel and
oil, and weighing them is the cook's eye, the one skill whose work is judging food.

### The dig (fit pass)

**What it is:** a pit by the ruin the player woke in, where Margaret says the old hall stood, shored with stakes and lit
with torches. **Instance of:** a staged hands build run by one order card, finished by the player's glowing step shown at
its last stage with a morning countdown (`lamp_way` and A49). **Fits into:** Cards, Standing orders, Triggers, Stores.
No engine work. Rejected: finds in each layer that roll (a beat never rolls, and the stools are the beat); a level row on
A55 (the routes stand in different phases of Scavenging: measured); a town twin (Margaret's directions are for the
player, and the dig is the player's hands on the walls).

| Card | Lane | Opened by | Stages | Bar (s) | Takes (each stage) | Pays |
|---|---|---|---|---|---|---|
| `dig_hall` | hands (`only_player = "story"`) | V9 | 6 | 2400 | 2 stakes, 1 charwood | stage 2: V10; stage 5: V12; stage 6: A55 shown |
| `into_the_dig` (A55) | hands | shown at `dig_hall` stage 6 | | 600 | nothing | B36 (glows; story, no odds) |

`dig_hall` trains Scavenging, as the spine's gate meant. Its order card: "when stakes reach 2, work on the dig". Totals:
12 stakes, 6 charwood, 4 h of hands. Done well before A55's morning on typical (estimate), so B36 is held by the morning.

### The camp's ash: the Drift's third chore (fit pass)

**What it is:** on the Drift's exhale the galleries breathe out; at the camp the warm wind blows up the gallery from the
deep vents, full of fine ash, and the quarrymen can't see the face. **Instance of:** week five's track chore and week
seven's seams' chore (a chip whose store a standing on a finite pool makes, a hands cure and its town twin taking a store
that sat at its cap, the hint dot, no order card). **Fits into:** Chips, Standing actions, Cards. No engine work. Wet
cloth hung across a gallery's mouth catches drifting dust; that is the cure.

| Store | Cap | Drawn | Notes |
|---|---|---|---|
| `camp_ash_left` | 130 | never | B35 adds 130; `vent_breath` draws 1 an hour, so it ends at about the Clear's turn |
| `camp_ash` | 24 | never (the chip is its face) | `vent_breath` makes 0.5 an hour |

| Card / standing | Lane | Opened by | Bar (s) | Takes | Drains | Skill |
|---|---|---|---|---|---|---|
| `vent_breath` (standing) | | B35 | | 1 `camp_ash_left` an hour | makes 0.5 camp ash an hour | |
| `hang_cloths` | hands | the chip's first showing | 600 | 2 wraps | up to 12 camp ash | Foraging (wetting cloth at the spring) |
| `{lane}_hang_cloths` (town card) | every lane | the chip's first showing | 2400 | 2 wraps | up to 12 camp ash | |

| Chip | Shows while | Cost (words) | Cure |
|---|---|---|---|
| `camp_choked` | camp ash ≥ 12 | "ash in the camp's gallery": the quarry's seam stone −50% (`quarry` and its twins) | `hang_cloths`, `{lane}_hang_cloths`; **no order card**; the hint dot on its first showing |

Left alone the chip shows from about a day after B35 to the Clear's turn and the quarry makes half its stone: the causeway
comes later, never stopped (a halved hands quarry still out-makes the worst raid at a fifth of the hands: the numbers
file). One cloth a day under a rule. Wraps sat at 130 of 130 for two weeks (measured).

### O-split (fit pass)

**What it is:** two of the Warm who would not raid with the split, at the gate with their faces washed, asking to stay.
**Instance of:** week seven's O-hammer and O-fog (the `work` kind: roles food and build, lasting halves, the table +1 an
hour). **Fits into:** Offers (the kind's rule answers it), Triggers, Stores, People (a crew join, told by line). No
engine work. `cast.md`, the Warm: "a few join the town".

| Offer | Shown | Answers | Each answer |
|---|---|---|---|
| O-split (kind `work`) | `camp_clock` ≥ 14 | **To the food** / **To the building** | two join in a crew (arrivals +2; the field crew's or the road crew's lanes, told by line, no names); keeps for good the stew ×1.10 (the Warm's salt in the pot) or the quarry's seam stone ×1.10 (they know the gallery); the table +1 an hour |

### The scribe's cards (fit pass)

**What it is:** the scriptorium's first work: the scribe reads the deep pages for the old roads and marks across the flats.
**Instance of:** a cast role's town card gated on its feature (`api/contract/town/casting.txt`, "CASTING", text rule (c);
the smith's forge cards), with a one-off card keeping a lasting modifier (`iron_tyres`). **Fits into:** Cards, People
(casts), Modifiers. No engine work. The cast require lists only n31, n32 and n33 (`docs/adding-content.md`).

| Card | Lane | Opened by | Bar (s) | Takes | Makes / keeps | Skill |
|---|---|---|---|---|---|---|
| `{lane}_read_pages` (town card) | the scribe's lane only (`requires` `scribe_{lane}` at least 1; lanes n31, n32, n33) | V11 | 3600 | 1 page | 1 chart | |
| `read_pages` | hands | V11 | 1800 | 1 page | 1 chart | Arcana (the old letters) |
| `mark_flats` (one-off, cap 1) | hands | V11 | 1800 | 3 charts | for good: the causeway's stages −25% work (sourced `mark_flats`) | Wayfinding |

`charts` caps at 12. Pages come only from won deep walks, so the chain is optional end to end: walks, pages, charts, a
quicker causeway. Its face says what it is for ("the old way across, off the pages"). **Why both:** the scribe's lane
reads slowly and never tires; the player at the table reads twice as fast and trains Arcana, which R4 wants next week.

### Lucy's jobs (fit pass)

As weeks four to seven (D-133, D-144): offers of no kind whose yes queues a hands one-off; a no costs nothing and has its
own line; on `ask_wait`'s countdown after the last answer. From V1.

| Id | Lucy: somebody has to... (facts) | Yes: the job (hands, bar) and its one-off | Shown |
|---|---|---|---|
| `j_door_sacking` | hang wet sacking over the hall door so the ash stays out | `door_sacking` (900 s): 2 wraps | from V1, on the countdown |
| `j_camp_oven` | daub an oven at the camp so the quarrymen eat hot | `camp_oven` (1200 s): 3 clay | after `j_door_sacking`; waits for V7 |
| `j_dig_ladder` | lash a ladder for the dig | `dig_ladder` (900 s): 2 stakes, 1 cord | after `j_camp_oven`; waits for V9 |
| `j_flats_poles` | pole the flats' edge so nobody walks into the slurry in the dark | `flats_poles` (1200 s): 3 stakes | after `j_dig_ladder`, the last; waits for V11 |

No job is dangerous in the numbers.

### The beats

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| V8 | 51e | `camp_clock` ≥ 6 | The split comes back to the camp in the night, more of them. One of them shouts something at the carriers, and the only word anybody catches is "Hold". | down · none · dread · none · PC · none · th-survive middle |
| V9 | 51f | `camp_clock` ≥ 10, once V8 | The old woman walks the player out to the ruin they woke in, counts paces from the stone out loud, and stamps her stick on the ash: the hall stood here. | up · none · wry · none · N9, PC · opens C-promise-54 · th-past middle |
| V10 | 52b | `dig_hall` stage 2, once V9 | A forearm under the ash, the spade rings on boards: a floor, charred. On it a stool lies on its side, one leg short. | down · none · dread · none · PC · advances C-promise-54 · th-past middle |
| V11 | 52c | `camp_clock` ≥ 20, once V10 | Lucy stands at the edge of the drowned flats with a block of the camp's stone at her feet. On a clear noon there's a hill out across the grey slurry with towers on it. She says the stone will take a road. | up · none · wonder · none · N1 · none · th-town middle |
| V12 | 52e | `dig_hall` stage 5, once V10 | Under the charred floor, another floor, older, the boards gone to black dust. Another stool. The old woman stops coming to the dig. | down · none · grim · none · N9, PC · advances C-promise-54 · th-past middle |
| B36 | 53a | A55 finished, B34 | As `spine.md`. The player goes down into the dig with a torch, hands on the walls: floor under floor, layers of towns, and a stool in every layer, short on the same leg. The bedesman says the words over the layers. Lucy stands at the edge and doesn't come down. | as `beats.yaml` (down · yes_but · dread · time · PC, N9, N1, N4 · advances C-promise-5 · pays C-promise-2 · th-past end), and pays C-promise-54 |

**Mechanically:** V8 is the raider's step (+25%, sourced). V9 shows `dig_hall`, its order card and aim_dig. V10 and V12
are lines. V11 shows P10, its order card, aim_road and the scribe's cards. B36's outcome: feature `layers_seen`, `e_layers`
(a page: floors under floors, a stool in each, no count, no word for what it means), the dig's scene state, and the B36
day note. Its cost is time.

**B36's must-nots:** no line counts the layers or the stools; "again" is the player's to complete, never a word in a
line; no line says who built the towns, that the player lived in them, or that the stools are the player's; the stools
are "short on the same leg", never "wobbling" (the motif is shown, not named); B16's stranger is never mentioned; the
bedesman says the words, no names; Lucy says nothing; Margaret is not at the dig.

### Side layer (day fifty-two)

| Id | Kind | Thread | Gate | What happens (facts) | Decision or spend |
|---|---|---|---|---|---|
| SL53 | comfort | th-past | `camp_clock` ≥ 26 | The old woman sits at the fire with the children and a length of cord, and shows them the knot, slowly, over and over, until the smallest can tie it. | the causeway's stone against the dig's stakes; a job |

## Day fifty-three (B36 → night 56): will the road reach the hill?

The camp's stone goes out over the slurry a block at a time, Lucy running the work. The first ten paces hold; one morning
the last stones laid have sunk to their tops and have to be laid again. William sits at the fire trying to tell Lucy what
his wife looked like and stops. The causeway reaches the far side; Sorrel walks to the start of it and won't set foot on
it. On the Drift's last night there are lights on the far hill, and warm air over the flats; at dusk a paper wasp lands on
the scribe's table.

### The pull, visit by visit

| Visit | Gap before | What moves the near question | The question the player carries out | Beat |
|---|---|---|---|---|
| 53b | 3-9 h | the first ten paces hold | will the road reach the hill? | V13 (opens) |
| 53c-54a | 3-9 h each | the causeway's stages; the camp's watch; the chores | | side SL54 |
| 54b | 3-9 h | the last stones sunk to their tops | | V14 (advances) |
| 55a | 3-9 h | William can't call up her face | | SB-face; O-price two hours later |
| 55b | 0-9 h | the far side; Sorrel won't set foot on it | | B37 (pays) |
| 55c | 3-9 h | lights on the far hill; warm air over the slurry | what lives across the flats? | V15 (opens, the night's list) |
| 55d-56c | 3-9 h each | O-price; the raids; levels | | |
| 56d | 0-6 h | night 56; a wasp with writing | (week nine) | V16 (pays) |

### Timeline

| Visit | The player does | What appears, and the step that opened it | Scene | Line moments |
|---|---|---|---|---|
| 53b (3-5 min) | reads V13; the causeway's stages against the camp's watch | V13 at `causeway` stage 3 and B36 + 4 h | | l_v13_1, l_v13_2 (V13) |
| 53c-54a (3-5 min each) | P10's stages; the raids and the watch; the camp's chore; the trade; `mark_flats` if charts allow; reads SL54 | SL54 at `causeway` stage 6 | | l_bedesman_stone (SL54); fight lines |
| 54b (3-5 min) | reads V14 | V14 at `causeway` stage 9, once V13 | | l_v14 (V14) |
| 55a (3-5 min) | reads SB-face; then answers **O-price** (no kind's rule: an ending offer is answered by hand) | SB-face at `camp_clock` ≥ 96; O-price at `camp_clock` ≥ 98, once SB-face | William at the fire (transient `fire:william`) | l_face_1, l_face_2 (SB-face); l_price_ask |
| 55b (3-6 min) | taps or has queued **Walk to the far end** (A56), shown at P10's last stage; reads B37 | A56 ready at `drift_clock` ≥ 1136 (1304 h, first light of day 55); B37 at its finish: `r4_clock`, Camp 26 lifted | the causeway's start at the flats' edge (the scene's new piece, at the map's edge) | l_b37_1 to l_b37_5 |
| 55c (3-5 min) | reads V15 | V15 at B37 + 6 h | night grade (the Drift's), a glow on the far hill | l_v15 (V15) |
| 55d-56c (3-5 min each) | O-price if not yet answered; the raids; the chores; levels | | | |
| 56d (3-5 min) | reads V16; the week's end card | dusk 56 at save time ≥ 1338 h; V16 at dusk, once V15 | night grade, the Drift's: ash falling, the far hill's glow; a wasp on the scribe's table in the lit window | l_night_56, l_v16_1, l_v16_2 |

### The causeway (P10) (fit pass)

**What it is:** a road of the camp's seam stone laid over rubble across the drowned ash flats toward the hill with the
towers, Lucy running the work. **Instance of:** a staged hands build run by one order card (P8's shape), finished by the
player's glowing step with a morning countdown (A52's), opening a region (P6 opened R3: a region's clock store its
opening beat starts). **Fits into:** Cards, Standing orders, Triggers, Stores, Regions. No engine work. Rejected: a joint
build whose town half is a second card (Lucy's running the work is in the lines and the scene, never a share the player
must find); stages taking stones (stones' makers wait on the post's store, which sat empty most of week six: measured,
#27); anything of R4 past its clock this week.

| Card | Lane | Opened by | Stages | Bar (s) | Takes (each stage) | Pays |
|---|---|---|---|---|---|---|
| `causeway` (P10) | hands | V11 | 12 | 2400 | 2 seam stone, 1 stakes, 3 cleared | stage 3: V13 (with B36 + 4 h); stage 6: SL54; stage 9: V14; stage 12: A56 shown |
| `far_end` (A56) | hands | shown at P10 stage 12 | | 600 | nothing | B37 (glows; story, no odds) |

P10's order card: "when seam stone reaches 2, work on the causeway". Totals: 24 seam stone, 12 stakes, 36 cleared, 8 h of
hands. **What binds it:** seam stone (the quarry against the raids and the camp's chore), then hands time shared with the
dig until B36. A56 waits on the morning of day 55 (`drift_clock` ≥ 1136, 1304 h). `mark_flats` takes a quarter off each
stage's work for a player who reads the pages.

**N3 won't cross it.** B37's line; mechanically, nothing this week sends anyone across. Week nine's R4 cards leave n13's
lane out by an authored require (a feature B37 unlocks, `n13_stays`), never a name matched.

### SB-face and O-price (fit pass)

**What it is:** days after the trade, William can't call up his wife's face; then Lucy asks the player whether to ask the
Warm not to do it to the town's people again. **Instance of:** a line on a hidden clock a beat starts (W11's shape, on
`camp_clock`), and an offer whose answers each keep a lasting consequence (`tests/held/answers.json`), here one the ending
reads (`beats.yaml`, `ending_offers`, S-seam). **Fits into:** Triggers, Offers, Modifiers, Unlocks. No engine work.
Rejected: the kind's rule answering it (an ending offer is never a kind's: its answer is the player's, by hand, and
nothing waits on it); a cost to progress for either answer (`beats.yaml`: "Neither moves progress").

| Offer | Shown | Answers | Each answer |
|---|---|---|---|
| O-price | `camp_clock` ≥ 98, once SB-face | **Ask them not to** / **Let the custom stand** | ask: the trade's price +50% for good (sourced `o_price_ask`: the elder takes it as an insult), feature `price_asked`; stand: feature `price_stood`, an echo line at the next trade; neither changes anything progress reads |

The ask's cost is shown before the tap (the trade card's price, with its source), so the choice is never blind
(`docs/decisions/principles.md`, "No blind permanent choices"). The ending's S-seam reads which feature the save holds.

### The beats

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| V13 | 53b | `causeway` stage 3, B36 + 4 h | The first ten paces of stone hold on the slurry. Lucy walks out to the end of them and stamps, twice, and walks back without a word. | up · none · wry · none · N1 · opens C-promise-55 · th-town middle |
| V14 | 54b | `causeway` stage 9, once V13 | In the morning the last stones laid have sunk to their tops in the grey, and the slurry has closed over the rubble under them. They lay them again, on more rubble. | down · none · grim · none · PC, N1 · advances C-promise-55 · th-town middle |
| B37 | 55b | A56 finished, B36 | As `spine.md`. The causeway reaches the far side, Lucy running the last of the work. Everybody walks out on it to look. Sorrel walks to where it starts and won't set foot on it, and goes back to the fire. The hill with the towers is close enough to see windows. | as `beats.yaml` (up · yes_but · grim · time · N3, N1 · advances C-promise-7, C-promise-10 · th-stranger middle), and pays C-promise-55 |

**Mechanically:** V13 and V14 are lines. B37's outcome: `r4_clock` (the standing that starts R4's days), feature
`n13_stays`, the causeway's stamp on the map at the flats' edge, Camp 26 lifted, the B37 day note. Its cost is time.

**Must-nots for day fifty-three.** SB-face: no line says why he can't; no line says "the crack", "the custom" or "the
Warm" beside his loss; he tries and stops, and that is all; nobody tells him; Lucy doesn't answer. O-price: Lucy asks
plainly; neither answer is called right; no line says the custom will take anyone else. B37: no line says why Sorrel
won't cross; Sorrel says nothing; nobody asks; the towers are towers, no "city", no "Chequer", no name; nothing moves over
there in B37.

### The night (night 56)

| Id | Visit | Gate | What happens (the facts) | Turn · outcome · register · cost · moves · promise · thread |
|---|---|---|---|---|
| V15 | 55c | B37 + 6 h | At night there are lights on the far hill, a few, low and steady, where nobody lives. Warm air comes over the slurry, and the ash on the causeway's far end melts as it lands. | down · none · dread · none · PC · opens C-promise-56 · th-chequer middle |
| V16 | 56d | dusk 56 (save time ≥ 1338 h), once V15 | At dusk a paper wasp the length of a thumb flies in at the scriptorium's window and lands on the scribe's table with a scrap of grey paper in its jaws. On the scrap, a line of the old letters. | up · none · wonder · none · PC, N8 · pays C-promise-56 · th-chequer middle |

**Mechanically:** V15 is a line on `r4_clock`. V16 is week eight's last beat; its feature `week_eight_end` takes the
content's one end card when it ships. No threat changes: R4's roster starts with week nine.

**Must-nots for the night.** V15: no line says who keeps the lights or what draws the heat; never "ghost", "dead city",
"undead". V16: the scribe does not read the scrap aloud; no word of what it says; the wasp is a wasp, never "a
messenger"; the scribe is `{scribe}`.

### Side layer (day fifty-three)

| Id | Kind | Thread | Gate | What happens (facts) | Decision or spend |
|---|---|---|---|---|---|
| SL54 | thread | th-faith | `causeway` stage 6 | The bedesman lays his hands flat on a block of the camp's stone at the causeway's start, the way he lays them on warm stones, and keeps them there a long time. It is warm. | the causeway's stages against the trade (who goes to the camp) |

SL54 answers SL49 without saying so: at the forge he took his hands off quick; this stone he keeps them on.

## Levels and finds (week eight)

Measured at day forty-three's ends (`week-eight-numbers.md`): every route stands in phase 1 of Arcana (16, 14, 16 on
sharp, typical, whenever), Cooking (20, 20, 20), Foraging (16, 16, 17), Spellcraft (18, 17, 17) and Wayfinding (22, 21,
21), and in phase 2 of Scavenging (21, 21, 21) and Woodcutting (19, 18, 20); Melee stands in phase 3 on sharp and
whenever and phase 2 on typical. A find sits only on a skill where every route stands in the same phase (D-276's rule), on
the next speed-only level past typical's, and also requires a fact of a week-eight chapter, so it lands inside that
chapter and never shifts an earlier chapter's play. A route already past the level gets it at the fact.

| Skill | Level | Requires | Pays |
|---|---|---|---|
| Arcana | 15 | `road_shown` (V11) | "Read the deep pages: 25% less time" (`read_pages`) |
| Cooking | 22 | `warm_trade` (B35), `camp_clock` ≥ 6 | "Trade with the Warm: 25% less time" (`trade_warm`) |
| Scavenging | 22 | `camp_built` (P9's sixth stage) | "Break seam stone: 25% less time" (`quarry`) |

Left without a find: Foraging (its next speed-only level, 19, is three past typical's), Spellcraft (no level past 18 is
written), Wayfinding (at its phase's top on sharp), Woodcutting (nothing this week trains it), Melee (the phases differ).
No find names Margaret, the camp's people, the custom, the dig or anything of week nine.

## The Camp

| Level | At (camp items) | Pays |
|---|---|---|
| 25 | 12 000 000, held ("?") since week seven; lifted by P9's sixth stage | "Stakes hold 48, was 36" (the snare line, the camp, the dig and the causeway all take them) |
| 26 | 13 200 000, held ("?") from day fifty; lifted by P10's finish (B37) | "Seam stone holds 24, was 12" (week nine's road takes it) |
| 27 | 14 400 000, held ("?") past week eight's content | (week nine) |

The camp is never what binds a level: on typical it rose from Camp 23's marker to 10 612 726 in the 4.1 hours between
B30 and the chapter's end (measured), so each marker is reached within hours of the last lift and the build lifts it.

## Stated aims

| Aim | Starts at | Intent |
|---|---|---|
| aim_snares | V2 | re-lay the near snares |
| aim_camp | V5 | build a camp at the spring |
| aim_dig | V9 | dig where the hall stood |
| aim_road | V11 | lay a road across the flats |

Aims are lines: no season name, no beat. aim_post (week seven's) stays.

## The flat check, authored order

Spine and chapter beats from V1, in landing order on typical: V1 down, V2 up, V3 down, B34 down, V4 up, V5 up, V6 down,
V7 up, B35 up, V8 down, V9 up, V10 down, V11 up, V12 down, B36 down, V13 up, V14 down, B37 up, V15 down, V16 up. Across
the week's edge: W15 down, W16 up, V1 down, V2 up. Never three turns the same. V3 is down on purpose: the tracks are the
unease B34 answers, and an up V3 ran V2, V3 and V4 three up around a down B34. V7 is up on purpose: the elder's word is a
yes with terms, and a down V7 ran V6, V7 and V8 three down. V11 sits between the dig's two layers so the dig's downs never
run three with B36: V11 waits on V10, so a route slow at the dig never lands V9, V11, V10, V12 and B36 as up, up, down,
down, down. V7 waits on V6 the same way. Outcomes: B34 no, B35 yes_but, B36 yes_but, B37 yes_but (never two clean yes in a row; the week before
ended on B33 yes). Registers, in that order: grim, wry, dread, warm, warm, wry, dread, wry, wry, dread, wry, dread,
wonder, grim, dread, wry, grim, grim, dread, wonder (never three the same in a row). Costs: none, none, none, trust, none,
none, none, none, stores, none, none, none, none, none, time, none, none, time, none, none.

**Net:** chapter beats V1 −, V2 +, V3 −, V4 +, V5 +, V6 −, V7 +, V8 −, V9 +, V10 −, V11 +, V12 −, V13 +, V14 −, V15 −, V16 +
= 0; spine B34 −, B35 +, B36 −, B37 + = 0. The week nets 0, so `week_net_up` raises nothing. Its weight is in two
reveals the player completes (the knot, the stools) and one cost paid by someone else (a face); its texture keeps it
walkable: the coil handed over, the stick on the ash, the bread, the children's knots, Lucy's two stamps, the wasp.

The near promises: C-promise-52 opened 50c, paid 50d; C-promise-53 opened 50f, advanced 51b and 51c, paid 51d;
C-promise-54 opened 51f, advanced 52b and 52e, paid 53a; C-promise-55 opened 53b, advanced 54b, paid 55b; C-promise-56
opened 55c, paid 56d. The scratch run's flags and the exceptions D-301 accepts are in `week-eight-numbers.md`,
"Verified".

## Away from the screen

- **Every planned moment plays in full on return:** V1, the chips' first showings, SL51, V2, V3, V4, V5, SL52, V6, V7, V8,
  V9, O-split, V10, V11, SL53, V12, V13, SL54, V14, SB-face, O-price, V15, V16, most of the four builds' stages and the
  raids' fights land while away on typical; each is revealed in order, one at a time.
- **Per absence:** night 49 → 50a brings V1 and SL51 (the refills, drains and the track's cap are one moment with V1);
  B34 is A53's finish; V4 and V5 can share an absence (two); SL52 and V6 can share one; B35 is A54's; V8 and V9 can
  share one; O-split and the camp's chip can share one (two); V10 and V11 can share one; B36 is A55's; SB-face and O-price
  share one (two, O-price waiting for its answer); B37 is A56's; V15 six hours past B37; V16 the dusk. The design never
  caps an absence (owner, 2026-11-24).
- **The 2 AM test:** the chips are answered by rules every tool-using route has written before (a chip condition), never
  offered; the quarry, the watch, the lights, the deep walks and the forge are flows in the mix; the four builds by their
  order cards; O-split by the kind's rule; the jobs in the visit they show, one-offs queued When ready; A53 to A56 are
  glowing steps shown unready with their countdowns and queueable; the raids are flows; the cures are cards a rule can run.
  O-price waits, unanswered, as long as the player likes: nothing reads it until the ending.
- **Rebased saves:** a save past 1176 h when week eight ships gets V1 at the rebase instant; nothing else can be past.

## Sharp's floor-bound stretches

Every sharp floor this week falls before the turn. Sharp is held by mornings: B34 by A53's (1184 h), B35 by A54's (1208
h), B36 by A55's (1256 h), B37 by A56's (1304 h). Between them sharp has two far goals sharing the town: the dig and the
causeway (stakes and hands), and the camp's watch against the quarry's share.

## Art

All picked from the packs by `sprite-catalog` first; drawn only where the kit lacks it.

- **Grades:** the Drift (week two's: brown dark, ash falling) from V1 to week nine's turn; night 56 (the Drift's night:
  ash, a glow on the far hill, the scriptorium's window the warm light).
- **World layers:** the dig by the ruin's stone from V9, deepening at V10 and V12 and stepped at B36 (player-made, a
  ground layer); the causeway's start at the flats' edge from V11, at the map's edge of the scene (player-made).
- **Figures:** Margaret at the snare runs (transient `snares:margaret`), Margaret at the ruin with her stick (transient
  `ruin:stick`), William with a load at the gate (transient `gate:carrier`), two of the Warm at the gate (transient
  `gate:warm`), William at the fire (transient `fire:william`), the wasp on the scribe's table (V16, inside the lit
  window: transient `window:wasp`). The raiders are never drawn (they come in the dark, off the scene).
- **Journal sketches:** a raider's ash-smeared face, the stool short in one leg, the causeway on the slurry, the wasp.
- **The map:** the mining camp's stamp in R3 at P9's finish (an outpost stamp, #698's kind); the causeway at B37 (a road
  stamp across the flats). No stamp for the dig (it is the camp's own ground).
- **Stages:** 141_drift_three, 142_snares_torn, 143_stick_tracks, 144_the_knot, 145_camp_laid, 146_raid_dark,
  147_elder_word, 148_the_trade, 149_hall_stood_here, 150_first_floor, 151_flats, 152_second_floor, 153_layers,
  154_first_paces, 155_sunk, 156_no_face, 157_far_side, 158_far_lights, 159_wasp.

## The journal (week eight)

| Entry | Written by | Notes (ids; text in the brief) | Numbers shown |
|---|---|---|---|
| `e_raiders` | V6 | `n_raiders_1` (faces smeared with ash; come in the dark; take what they can carry; the Warm, or were) | the raids' odds with the lanes on watch, fought, lost |
| `e_warm` | B35 | `n_warm_1` (the elder deals only with one of "the Hold's"; her price in goods), `n_warm_2` (a guest is asked whose he is; the name is scratched on the crack's lip and said into it) | none |
| `e_layers` | B36 | `n_layers_1` (floors under floors by the ruin's stone; a stool in each, short on the same leg) | none |
| `e_days_12` | B34 | days notes on B34, B35, B36 and B37, each at its beat's step | |
| `s_sorrel_book` | `book_given` | up to six pages in week eight (D-303) | |

No note says who Margaret is, what the custom takes, how many layers there are, or what the stools mean. The raiders'
page's numbers are the week's only figures.

## Proposed canon (tentative until the lead confirms)

- C-promise-52 to C-promise-56: the chapters' near questions, as the table above.
- C-beat-213 (V1) to C-beat-228 (V16), each as its row above; C-beat-229 (B34's shape), C-beat-230 (B35's shape),
  C-beat-231 (B36's shape), C-beat-232 (B37's shape).
- C-cast-44: Margaret as first met: an old woman with a stick, re-tying the player's snare in the player's knot at first
  light; she looks at the player's face a long time and says nothing; she asks Lucy for a place, a hall and people, and
  works near the player from then on; she shows the children the knot.
- C-cast-45: William, an old carrier, light tier, who carries twice his share and talks about his wife Christiana's bread;
  he gives her name to the Warm's elder at B35 and days later can't call up her face.
- C-cast-46: two of the Warm who would not raid join the town at O-split, light tier, unnamed, faces washed.
- C-creature-32: the Warm raiders as first met: the Warm who split from the elder, faces smeared with ash, who come for the
  camp in the dark and take what they can carry; never monsters, never killed in a line.
- C-region-27: the mining camp on the Warm's gallery by the spring: huts and a hoist, the seam thick; the elder trades
  there only with the player, salt, eel and oil for the town's goods.
- C-region-28: the drowned ash flats as first crossed: grey slurry that swallows rubble; the causeway of the camp's stone
  over them to a hill with towers; at night lights on the hill and warm air over the slurry.
- C-season-17: the Drift's third time: the wind back warm off the far hill, the roofs grey again, the fog gone in an hour,
  the shelf fungus out overnight, the snare runs torn up, ash blown up the camp's gallery.
- C-world-49: under the ruin the player woke in, where the old hall stood, floors under floors, and a stool in every
  layer short on the same leg; the bedesman said the words over them.

## Open (content side)

1. **The snare line's stages** (4 × 2 cord, 1 stakes, 1800 s) are set so it is done before A53's morning on typical from
   banked stores. If a route arrives at 1176 h short of cord, the lever is the stage count, never A53's morning.
2. **P9's stages** (6 × 2 stakes, 1 iron, 2 cleared, 2400 s) are set so typical's sixth stage lands before A54's morning
   (1208 h). If iron binds, the smith's share is the routes' to set; the lever is the stage count.
3. **The raid** (`camp` base 10, `raider` base 10, the watch +100%, the lights +100%, V8's step +25%) is the simulator's
   to set so that on typical an unwatched camp loses about one raid in two and a camp with two lanes on watch about one
   in four. Never lengthen the quarry's bar to move a band.
4. **The dig** (6 × 2 stakes, 1 charwood, 2400 s) is set to finish before A55's morning (1256 h) on typical.
5. **P10's stages** (12 × 2 seam stone, 1 stakes, 3 cleared, 2400 s) are set so typical's twelfth stage lands before
   A56's morning (1304 h). If seam stone binds, the quarry's make is the first look, then the raid's base; never the
   stage's stone, never A56's morning.
6. **The camp's chore** (camp ash 0.5 an hour, chip at 12, the quarry −50%) is set so it shows about a day unaided and an
   hour or so under a rule.
7. **The trade's price** (3 wraps, 6 roots, 1 clay) is set against the stores that sat at their caps (measured); O-price's
   ask raises it by half.
8. **Week nine must decide:** the Clear's turn at 1344 h (no rule retired; `roof_ash`, `road_ash`, `camp_ash` and their
   pools drained so no Drift chip shows in the Clear); R4's first days (paper wasps, feral cats, hollowed clerks) on
   `r4_clock`, with n13 left out by `n13_stays`; B38's "R4 1 day + B37" (met at about 1328 h on typical); B39's "B36 + R4
   3 days"; B40's "arcana 55" (Arcana stood at 14-16 in phase 1 at day forty-three's end: rebuild from measured state);
   R3's days 15+ (the seam-worm, keeper patrols on the supply line) and F4; the ledger-hound.

