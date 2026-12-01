# Week seven: landing bands, targets and the arithmetic behind them

Spoilers: under `content/`, never shown to the owner. Ids and numbers only, no lines. The spec is `week-seven.md`. A figure
marked **measured** is; everything else is a target or an estimate, labelled, for the week-seven simulator
(`docs/design/weeks/week-seven-plan.md`, item 12) to replace.

## What is measured, and what is not

**Where the end of week six comes from.** The brief was to read CI's saved day-thirty-nine ends. None exist: the
nightly's cache predates week six's chapters (its newest run is from before day thirty-six shipped), main's pushes
upload no saves, and the only full run since then that uploaded chapter saves was a pull request whose merge base lacked
day thirty-nine. So the read is of the day-thirty-nine writer's saved route ends: each route's day-thirty-
eight end played on through day thirty-nine and night 42 on #715's branch by the route players (one chapter per route,
the writer rules' single-probe allowance), the same saves #27's week-six readouts were read from. They were loaded under
main's rules at `e9d93c73` (`tests.weektwo.ends.load_from`, which loads a save on today's rules), advanced to 1008 h where
the save ended before it, and read with the engine's `value`, `store_cap` and `level`. One local read, no route play.
Item 12 makes this a stored, repeatable CI step.

Read at: sharp 1008.0 h (save ended 1005.1 h), typical 1008.6 h (save ended there), whenever 1008.0 h (save ended 1007.0
h). Stores in items.

**Landings, measured (the same saves):**

| Beat | Sharp (h) | Typical (h) | Whenever (h) | Band (typical) |
|---|---|---|---|---|
| B26 | 857.3 | 859.4 | 863.4 | 840-864 |
| B27 | 893.3 | 899.8 | 905.6 | 888-912 |
| B28 | 921.6 | 923.7 | 927.7 | 912-936 |
| B29 | 966.1 | 966.2 | 966.1 | 960-984 |
| X15 (dusk 42) | 1002.0 | 1002.0 | 1002.0 | on the calendar |

**Levels and phases, measured** (level shown, phase in brackets; every phase's top is 22):

| Skill | Sharp | Typical | Whenever |
|---|---|---|---|
| Scavenging | 15 (3) | 21 (2) | 21 (2) |
| Woodcutting | 19 (2) | 19 (2) | 20 (2) |
| Foraging | 16 (1) | 16 (1) | 17 (1) |
| Cooking | 20 (1) | 20 (1) | 20 (1) |
| Arcana | 15 (1) | 15 (1) | 16 (1) |
| Melee | 15 (3) | 21 (2) | 15 (3) |
| Spellcraft | 18 (1) | 17 (1) | 17 (1) |
| Wayfinding | 21 (1) | 20 (1) | 21 (1) |

The spine's B30 "Wayfinding 35" and B31 "Arcana 40" cannot be reached in any phase. A level gate would also read
differently on routes that pushed a skill and routes that did not (sharp's Scavenging and Melee stand at 15 in phase 3).

**Stores, measured:**

| Store (cap) | Sharp | Typical | Whenever |
|---|---|---|---|
| charwood (36) | 36.0 | 36.0 | 36.0 |
| stakes (36) | 36.0 | 36.0 | 36.0 |
| cleared (72) | 72.0 | 72.0 | 71.8 |
| ore (24) | 24.0 | 24.0 | 24.0 |
| stones | 17.7 of 30 | 22.9 of 24 | 18.8 of 24 |
| cord (12) | 10.0 | 12.0 | 12.0 |
| post stores (36) | 0.03 | 0.0 | 0.02 |
| smoked | 16.6 of 108 | 22.3 of 72 | 22.8 of 72 |
| stew (36) | 13.0 | 13.0 | 13.0 |
| chitin (12) | 0.01 | 0.0 | 0.01 |
| pelt (12) | 7.0 | 6.9 | 6.9 |
| hair (12) | 3.9 | 0.2 | 2.6 |
| tallow (6) | 6.0 | 6.0 | 6.0 |
| scrap (12), clay (12) | 12.0, 12.0 | 12.0, 12.0 | 12.0, 12.0 |
| roots (101.25) | 101.25 | 101.25 | 101.25 |
| ashed ground (24) | 24.0 | 24.0 | 24.0 |
| wraps sewn (130) | 130 | 130 | 130 |
| barley (36) | 29.7 | 14.2 | 0.1 |
| deer down (12) | 10.7 | 9.4 | 8.4 |
| dry wood (178.2) | 12.1 | 8.3 | 7.6 |
| arrivals (cap 40) | 33 | 33 | 33 |
| meals | 641.2 | 771.6 | 764.9 |
| camp | 9 599 996.22 (the held marker) on every route | | |
| rime | 12.0 | 10.0 | 12.0 |
| frost left | 0.01 | 1.99 | 0.01 |
| post rime | 3.0 | 2.6 | 0.3 |
| post frost left | 0.0 | 0.75 | 5.4 |
| film, fish rising, still left | 0 | 0 | 0 |

| Clock | Sharp | Typical | Whenever |
|---|---|---|---|
| `still_clock` | 504.0 | 504.6 | 504.0 |
| `clear_clock` | 672.0 | 672.6 | 672.0 |
| `r3_clock` | 150.7 | 149.3 | 144.6 |
| `pipe_clock` | 114.7 | 108.9 | 102.4 |
| `forge_clock` | 41.9 | 42.5 | 41.9 |
| `mend_clock` | 80.5 | 83.0 | 78.5 |

| Tally or count | Sharp | Typical | Whenever |
|---|---|---|---|
| `seam_trips` | 14.1 | 10.0 | 11.1 |
| `walk_seams` done | 14 | 9 | 11 |
| `dig_ore` done; `n3_dig_ore` done | 44; 17 | 33; 17 | 38; 18 |
| `hang_torch` done; `jump_colony` done | 94; 10 | 48; 7 | 58; 8 |
| `lift_lost` / `lift_fought` | 39.4 / 115.2 | 32.8 / 78.9 | 47.4 / 114.1 |
| `line_lost` / `line_fought` | 71.7 / 293.8 | 93.5 / 279.2 | 94.8 / 281.6 |
| `colony_chained`; `pack_chained` | 30; 76 | 9; 50 | 20; 48 |
| `hill_trips` | 15.5 | 9.0 | 13.3 |
| casts | tracker n13, smith n3 on every route | | |

**From #27's week-six readouts** (the day writers' ends, read locally; CI's replace them once #719 lands): R3's entrance,
share of `colony_lift` rounds lost on day 38, held 43% / 40% / 43% against unheld 48% / 50% / 50% (typical, sharp,
whenever); `post_stores` under one item for 76.7 of 83.0 h (typical), 67.9 of 77.6 h (sharp) and 71.9 of 77.5 h
(whenever) of day 39; walks per chapter on day 39: 3.3, 3.8, 3.7; `raid_line` lost on day 39 with `laid_up` shown 47% /
40% / 39%, without 32% / 25% / 31%.

PR #719 (item 11's readouts) is open, not merged; its figures are not on main and are not used beyond #27's comment.

**Not measured:** anything inside week seven. Nothing is played past 1008.6 h.

## Measured: day forty-three

One local probe per route (the writer rules' allowance): the day-thirty-nine writer's saved night-42 ends, rebased onto
day forty-three's branch, played through the chapter by the route players. Hours from the save's start.

| Beat | Sharp | Typical | Whenever | Band (typical) |
|---|---|---|---|---|
| W1 | 1008.0 | 1008.6 (the save ended past the turn: W1 at load) | 1008.0 | 1008 |
| SL47 | 1010.0 | 1010.0 | 1010.0 | |
| W2 | 1011.0 | 1011.0 | 1011.0 | |
| W3 (`lamp_way` stage 3) | 1015.3 | 1016.1 | 1014.2 | |
| `lamp_way` stage 6 seen | 1024.5 | 1025.2 | 1023.3 | |
| A49 → B30 | 1024.6 | 1025.4 | 1023.5 | 1008-1032 |

The build, not A49's morning, binds B30 on every route: the hands share their time, so six stages take 12-14 h from W2
against the estimate's four. Inside the band, so nothing is moved. The four leftovers stand at 0 by each chapter's end.
On typical and sharp the film's chip (`ashed`) shows from 1020 h to the chapter's end unanswered: their week-four rule taps
`n3_wash_meat`, and n3 now holds a share of the running town mix (week six's routes put n3 on the digging), so the
rule is passed over. Whenever's rule runs and its chip never shows.

## Landing bands

D-93 (`pace_scale` 1.0), hours from the save's start. Week seven opens on the calendar (the Still's turn at 1008 h). Sharp
floors are 0.83 × (day − 0.5) × 24; every one falls before the turn (B30's is 846.6 h).

| Beat | Target day | Typical band | Sharp floor | What holds it | Estimate, typical | Estimate, sharp |
|---|---|---|---|---|---|---|
| W1 (clock) | 43 | 1008 | 1008 | `after_time` 3 628 800 s | 1008 | 1008 |
| B30 ★ | 43 | 1008-1032 | 846.6 | A49 ready at 1016 h (`still_clock` 512); `lamp_way` from banked stores | 1018-1026 | 1016-1018 |
| B31 | 45 | 1056-1080 | 886.4 | A50 ready at 1064 h; `try_hold` 3 | 1064-1072 | 1064 |
| B32 | 46 | 1080-1104 | 906.4 | A51 ready at 1088 h; W10 at B31 + 20 h | 1088-1096 | 1088 |
| B33 | 48 | 1128-1152 | 946.2 | A52 ready at 1136 h; P8's tenth stage; W14 at B32 + 44 h | 1136-1146 | 1136 |
| dusk 49 | 49 | 1170 | 1170 | `after_time` 4 212 000 s | 1170 | 1170 |
| the Drift's turn (week eight) | 50 | 1176 | 1176 | | 1176 | 1176 |

B33's risk is P8: iron binds it. If typical's tenth stage lands after 1136 h, B33 follows P8, not the morning; the lever is
the smith's card's make, then stones (the post's chip's cost), never A52's morning.

## The chain that holds each beat

| Clock or gate | Condition | Sharp | Typical |
|---|---|---|---|
| W1 | `after_time` 3 628 800 s | 1008 | 1008 |
| SL47 | `still_clock` ≥ 506 | 1010 | 1010-1012 |
| W2, `lamp_way` shown | `still_clock` ≥ 507, W1 | 1011 | 1011-1014 (the visit after) |
| `lamp_way` stage 3 → W3 | 3 × 2400 s from banked stores | 1013 | 1013-1018 |
| `lamp_way` stage 6 → A49 shown, Camp 23 | 6 × 2400 s | 1015 | 1015-1022 |
| A49 → B30 | ready at 1016 h, 600 s | 1016-1018 | 1018-1026 |
| the film's chip (`ashed`) | film ≥ 12 (1 an hour from the turn) | 1020 | 1020 (a route's old rule cures it) |
| W5, the forge's cards, `try_hold` | B30 + 6 h | 1022-1024 | 1024-1032 |
| W4 | `deep_trips` ≥ 1 (3600 s at the walk's share) | 1022-1026 | 1026-1036 |
| W6 | `try_hold` 1 | 1023-1026 | 1026-1036 |
| W7, A50 shown | `try_hold` 3 | 1026-1030 | 1030-1044 |
| SL48 | B30 + 20 h | 1036-1038 | 1038-1046 |
| `foul_air` | damp ≥ 12 (0.5 an hour from B30) | 1040-1042 | 1042-1050 |
| O-hammer | `meals` ≥ 680, `forge_clock` ≥ 72 | about 1049 (sharp's meals reach 680 about 1048 h: measured, D-307) | 1038 |
| A50 → B31 | ready at 1064 h, 600 s | 1064 | 1064-1072 |
| W8, the scribes, P8 shown | B31 + 4 h | 1068 | 1068-1076 |
| W9 | B31 + 12 h | 1076 | 1076-1084 |
| SL49 | B31 + 14 h | 1078 | 1078-1086 |
| W10, A51 shown | B31 + 20 h | 1084 | 1084-1092 |
| A51 → B32 | ready at 1088 h, 600 s | 1088 | 1088-1096 |
| W11 | B32 + 12 h | 1100 | 1100-1108 |
| `post_frozen` | post ice ≥ 12 (0.5 an hour from B32) | 1112 | 1112-1120 |
| W12 | P8 stage 5, B32 + 18 h | 1106-1110 | 1106-1118 |
| SL50 | `still_clock` ≥ 616 | 1120 | 1120 |
| W13 | B32 + 30 h | 1118 | 1118-1126 |
| W14 | B32 + 44 h | 1132 | 1132-1140 |
| Camp 24 | P8's finish (stage 10) | 1120-1130 | 1124-1136 |
| A52 → B33 | P8 stage 10; ready at 1136 h, once W14 | 1136 | 1136-1146 |
| O-fog | B33 + 3 h | 1139 | 1139-1149 |
| W15 | B33 + 6 h | 1142 | 1142-1152 |
| dusk 49, W16 | `after_time` 4 212 000 s, W15 | 1170 | 1170 |

**The levers, in order:** `lamp_way`'s stage count (never A49's morning); the deep walk's party base and the go-down hold
(odds), never the hands bar; P8's iron (the smith's make), then stones; A50 to A52's mornings never move.

## The arithmetic (estimates)

**`lamp_way` from the bank.** 24 charwood, 24 stakes, 6 cord against 36, 36 and 10-12 banked (measured): every route has
every stage's inputs at 1008 h. Six stages × 2400 s = 4 h of hands at full; under its order card the hands run it at full
whenever charwood ≥ 8, so typical finishes inside its next two visits and B30 waits on A49's 1016 h.

**The deep walks and who goes.** loss_bp = T / (T + P). Party base 20, salamander base 20 (placeholders). No lane sent:
P 20, one in two lost. One lane sent at a share that keeps its card running: P 40, one in three. Two: P 60, one in four.
Three: P 80, one in five. A lane's hold counts only while its card runs, so a lane at a 25% share holds a quarter of the
time: the walk's face shows the odds the running cards give now. At 15% hands share, `walk_deep` (3600 s) makes 0.15 walks
an hour: about 3.5 a day, half to three quarters won with two lanes sent. Ruddle and pages about 2 a day each on typical.

**Who goes costs.** A lane on `{lane}_go_down` is off its own work for its share. The measured candidates for the
digging (`n3_dig_ore` 17-18 completions over day thirty-nine) and the carts are the lanes a player is likeliest to send,
which is the decision: ore and the post's store against the walk's odds.

**Iron and ore.** `{lane}_forge_iron` 3600 s: at a 50% smith share, 0.5 iron an hour (1 ore an hour); `forge_iron` on the
hands 1800 s. P8 takes 10 iron (20 ore); `iron_tyres` 4 iron (8 ore); `try_hold` 3 ore. Ore 24 banked (measured), 36 from
Camp 23, the digging about 0.4-0.6 an hour (week six's rate: estimate) and a quarter less while `foul_air` shows. Iron is
P8's bind only if the smith's share stays under about 20% from W5.

**Stones.** 17.7-22.9 banked (measured) against P8's 20; the hill's walks (post stores in, stones out) and the everyday
cards make more. The hill's walks need post stores, which stood empty (measured): stones for P8 come mostly from the bank.
From about 1112 h `post_frozen` halves the hill's stones while it shows.

**Charwood.** Required: `lamp_way` 24 (banked) and P8's iron 10. Optional: the deep walks 2 each, `fire_shaft` and
`warm_post` 4 a cure, `bind_heat` 1, the torch 1, `j_post_wall` 4. Banked 36 (measured), 48 from Camp 24. Makers: the post's
upkeep (paused while the post's store is empty) and the Ashwood walks; week six's estimate was about 1.7 an hour. Charwood
leaves its cap this week for the first time since week five; if it runs dry, the walks and cures wait, never a beat.

**The post's store.** Nothing required takes it. O-hammer's food half (smoked ×1.10) and `iron_tyres` (the carts' work
−25%) each raise the carts' rate by about a tenth to a third; with both, the post's store is still drawn by the upkeep,
the hill's walks, the colony and the line, and the expectation is that it stays near empty most of the week. A readout,
never a target (the hours under one item, per chapter).

**Arrivals.** 33 at 1008 h (measured); cap 60 from W1. O-hammer +4 (about 1038 h typical), the scribes +3 (W8), B33 +3,
O-fog +2: 45 by about 1150 h on every route. The table's cost +1 an hour each for O-hammer, the scribes and O-fog.

**The table.** Smoked stood at 16.6-22.8 (measured). The table +3 an hour over the week. The table running dry pauses
eating and slows arrivals, never more; with every arrival this week authored, no beat waits on the table.

**Camp.** The camp stands at the held 9 600 000 on every route (measured): Camp 23 lifts the moment `lamp_way`'s sixth
stage lands. Camp 24's marker (10 800 000) is reached only if the camp bar fills 1 200 000 between B30 and P8's tenth
stage; the simulator sets the marker so typical stands at it before P8's finish, never after.

**The finite pools against what progress takes** (the owner's direction; issue #438's check reads it the same way):

| Store | Required this week | Its makers | Supply over the week |
|---|---|---|---|
| charwood | 34 (`lamp_way` 24, P8's iron 10) | the post's upkeep, the Ashwood walks, uncapped | 36 banked; about 1.7 an hour (estimate) |
| stakes | 44 (`lamp_way` 24, P8 20) | the stakes cards, uncapped | 36 banked |
| cord | 6 (`lamp_way`) | `n4_cord`, the cord cards, uncapped | 10-12 banked |
| ore | 23 (P8's iron 20, `try_hold` 3) | `dig_ore` and its twins, uncapped | 24 banked; about 0.4-0.6 an hour |
| iron | 10 (P8) | `forge_iron`, `{lane}_forge_iron`, uncapped | 0 banked; 0.5 an hour at a half smith share |
| stones | 20 (P8) | the hill's walks, everyday cards, uncapped | 17.7-22.9 banked |
| cleared | 20 (P8) | the clearing cards, uncapped | 72 banked |
| `still_left`, `fish_rising`, `damp_left`, `post_cold_left`, the drains' pools | nothing | the turn, B30, B32 | optional or machinery |

Stakes: 44 required against 36 banked; the stakes cards make the other 8 over the four days between W2 and P8's last
stages (estimate).

## Per visit (density)

The same targets as weeks one to six, held on typical from W1's visit to W16's.

| Check | Target |
|---|---|
| New things per visit | mean ≥ 6 over each chapter's visits; none under 3 |
| Bigger things | ≥ 1 per visit |
| First new thing | within 60 s of opening |
| Something to spend | ≥ 1 per return: an affordable card taking a store at ≥ 80% of its cap |
| Something to decide | ≥ 1 per visit from content (an answer, a choice of two, a share or rule change that moves which of two goals lands first); queuing a build's stage never counts. Week six's target was every visit; this week's shares are who goes against home work, the walk against the forge, iron for P8 against the tyres, the two chores' fuel against the walks, held heat against charwood for the post |
| Idle | no stretch over 90 s inside the activity window |
| Runs | no run of one card over 3 |
| Effort between bigger things | at most 10 |
| Visits, typical | day forty-three 4; day forty-four 7-8; day forty-five 4-5; day forty-six 12-14 |
| Visits, sharp | about 60 over the week; every one with a decision |

**The bigger thing in each typical visit, and its decision** (the design's expectation; the simulator replaces it):

| Visit | Bigger thing | Spend (store near cap) | Decide |
|---|---|---|---|
| 43a | W1, the Still | the fog fish (`fish_rising` full) | the fish against the hands' other work; the film's rule (or the chip and its hint dot) |
| 43b | W2, `lamp_way` | the way's stages (charwood, stakes at cap) | the way against the fish |
| 43c | W3 | the way's stages | the film's cure: by hand, by rule or left |
| 43d | B30 ★ | the deep walk (charwood) | who goes, and at what share |
| 43e | W5, the forge | `forge_iron` (ore at cap) | the smith's share on the forge against the digging |
| 44a | W4 | `walk_deep` | who goes against the digging and the carts |
| 44b | W6 | `try_hold` (ore) | iron now against the tries |
| 44c | O-hammer, SL48, `foul_air` | `fire_shaft` (charwood) | the answer; the seams' rule |
| 44d | W7 | | the walk against the forge (ruddle for later against iron now) |
| 44e-45a | finds, the jobs | `iron_tyres` (iron), a job's one-off | the tyres against holding iron for later; the job |
| 45b | B31 | | |
| 45c | W8, P8, the scribes | P8's stages (stakes, cleared at cap) | `bind_heat` against charwood for the walks; the scribes' share |
| 45d | W9, SL49 | a P8 stage | iron for P8 against the tyres |
| 46a | W10 | | A51 now or queued; who goes |
| 46b | B32 | | |
| 46c | W11, `j_post_wall` | | the job; P8 against the walks |
| 46d-47a | `post_frozen`, SL50 | `warm_post` (charwood) | the post by hand, by rule, with warm stones, or left; who warms |
| 47b | W12 | a P8 stage | the hill's walks against the post's fuel |
| 47c | W13 | | the carts' share now the post's store froze |
| 47d-48a | P8, finds | P8's stages | the smith's iron against the walk's lanes |
| 48b | W14 | | |
| 48c | B33 | | |
| 48d | O-fog | | the answer |
| 49a | W15 | | the walks' share for week eight |
| 49b-49c | levels, the chores | | the post's rule against the walks |
| 49d | W16 | | (the edge of week seven's content: the exception stands) |

## Per absence

Overnight returns bringing four or five things are welcome (owner, 2026-11-24): the design never caps them. Expected at
most three moments in a 3-9 h absence: night 42 → 43a: W1 and SL47 (two). 43d → 43e: W5 and W4 on some routes (two). 44b →
44c: O-hammer, SL48 and the seams' chip (three). 45b → 45c, 45c → 45d: W8; W9 and SL49 (two). 48c → 48d: O-fog. Every
other absence brings one. The jobs share absences with at most one moment.

## Cap loss, per chapter end

A readout, never failed (owner, 2026-11-20: the threshold is ours). Expected, by arithmetic only:

| Store | Day forty-three | Day forty-four | Day forty-five | Day forty-six |
|---|---|---|---|---|
| charwood | `lamp_way` takes 24 | the walks, the forge, the seams' cure | the same, `bind_heat` | the post's cure: below cap |
| stakes | `lamp_way` takes 24 | (no taker until P8: refills) | P8 | P8 done: refills, the expected loss at the edge |
| ore | (no taker until W5: at cap) | the forge, `try_hold` | the forge | the forge |
| cleared | (no taker) | (no taker) | P8 | P8 done: at cap again |
| stones | | | P8 | P8 done |
| ruddle, pages, warm stones | | the walks fill them | `bind_heat`, the scribes | `carry_irons` |
| roots, ashed ground, wraps, scrap, clay, tallow | (no sink this week; week eight's) | | | |

## Odds targets (combat)

loss_bp = T / (T + P) (`engine/design/combat/fights.txt`, "FIGHTS").

| Fight | Prepared | Loss share | Notes |
|---|---|---|---|
| `walk_deep` | nobody sent | about 1 in 2 | a lost walk spends its 2 charwood and brings nothing, never a hurt |
| `walk_deep` | one lane sent, its card running | about 1 in 3 | |
| `walk_deep` | two lanes sent | about 1 in 4 | |
| `colony_lift` | as week six | held 40-43%, unheld 48-50% (measured, #27) | D-280: unchanged |
| `raid_line` | as week six, `laid_up` gone | 25-32% (measured on day 39 without the chip) | |

The preparation check: a route that sends two lanes on the deep walks wins measurably more walks than one that sends none.

## The 2 AM test

Level across night 42 to night 49: the chips by rules the route writes at each chip's first showing (the film's already
written in week four; the seams' and the post's new); the deep walks with the lanes sent held in the mix; `lamp_way` and P8
by their order cards; O-hammer and O-fog by the kind's rule; the jobs answered in the visit they show, one-offs queued When
ready; A49 to A52 queued When ready from the visit they show; the walks' fights, the raids and the colony as flows; the
cures by a rule or in the mix. The babysitter and the whenever player end week seven with the same stores and tallies, or
the report names the visit.

## Placeholders the simulator sets

| Placeholder | Set to |
|---|---|
| `lamp_way` (6 × 4 charwood, 4 stakes, 1 cord, 2400 s) | done before 1016 h on typical from the bank |
| `walk_deep` (3600 s, 2 charwood; won 1 ruddle, 1 page), `party` base 20, `salamander` base 20, go-down +100% | the odds above on typical |
| `try_hold` (3 × 1200 s, 1 ore) | the third done before 1064 h on every route |
| P8 (10 × 2 stones, 1 iron, 2 stakes, 2 cleared, 3600 s), `{lane}_forge_iron` (3600 s) | typical's tenth stage before 1136 h |
| `damp` 0.5 an hour, `foul_air` at 12, the digging −25% | unruled, the chip shows from about day 44 to the turn |
| `post_ice` 0.5 an hour, `post_frozen` at 12, the hill's stones −50% | unruled, the chip shows from about day 47 for good |
| `bind_heat` (900 s, 1 ruddle, 1 charwood → 3 warm stones), `carry_irons` (2 warm stones, 24 ice) | a stone carried every other day keeps the chip off |
| O-hammer's meals (680) | sharp sees it before B31 |
| Camp 24 at 10 800 000, lifted at P8's finish | typical stands at the marker before the stage |
| Lucy's jobs' countdown (`ask_wait`) | each typical and sharp return with no other decision finds one |

## Verified

- **The flat check over the designed order.** A scratch copy of `content/beats.yaml` with this week's five lists as
  `week-seven.md` designs them, the four spine entries' gates and `pays`, and SL47 to SL50, run through
  `content/team/tools/flatcheck.py`: without D-277 it raised exactly the seven flags D-277 lists (near_untouched on 43a, 44a, 45c,
  46c, 47c and 48b; thread_no_end for th-town at O-fog); with D-277 it reports 0 flags. Main's own run is unchanged (0 flags,
  24 accepted).
- Nothing is played through week seven: the bands are targets for the simulator to measure.
