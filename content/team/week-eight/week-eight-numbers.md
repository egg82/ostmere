# Week eight: landing bands, targets and the arithmetic behind them

Spoilers: under `content/`, never shown to the owner. Ids and numbers only, no lines. The spec is `week-eight.md`. A figure
marked **measured** is; a figure marked **projected** is the engine's advance of a measured save with nobody deciding;
everything else is a target or an estimate, labelled, for the week-eight simulator (`docs/design/weeks/week-eight-plan.md`,
item 14) to replace.

## What is measured, and what is not

**Where the figures come from.** The newest route ends CI has saved are day forty-three's: nightly run 46248173082 (main
at `6d84a533`), artifacts `chapter-saves-sharp-13`, `chapter-saves-typical-8` and `chapter-saves-whenever-6`, chapter key
`8ea8a653`, files `fortythree-<route>.pickle.xz`. The nightly saves only the ends a later chapter plays on from, so no run
has saved day forty-four's, forty-five's or forty-six's (#770 and #772 are in review; their pull requests' runs play the
chapters but upload no saves). Each save was loaded under this branch's rules (main at `c6b75631`,
`tests.weektwo.ends.load_from`) and read with the engine's `value`, `store_cap` and `level`: one local read, no route
play. The same save was then advanced by the engine to 1176 h with nobody deciding (the save's own rules and orders run;
no tap, no answer, no step): that is the **projected** column, a floor for what a played route holds, 143 to 150 hours past
the ends read. Plan item 1 makes the week-seven chain's ends a stored CI step, so the chapters of this week are tuned
against played figures, not these.

Read at: sharp 1026.2 h, typical 1029.5 h, whenever 1033.6 h (each save's end). Stores in items.

**Landings, measured (the same saves):**

| Beat | Sharp (h) | Typical (h) | Whenever (h) | Band (typical) |
|---|---|---|---|---|
| W1 | 1008.0 | 1008.6 | 1008.0 | 1008 |
| W3 | 1015.3 | 1016.1 | 1014.2 | |
| B30 (A49) | 1024.6 | 1025.4 | 1023.4 | 1008-1032 |

**Levels and phases** (level shown, phase in brackets; every phase's top is 22):

| Skill | Sharp end | Typical end | Whenever end | Sharp 1176 h (projected) | Typical 1176 h (projected) | Whenever 1176 h (projected) |
|---|---|---|---|---|---|---|
| Arcana | 16 (1) | 14 (1) | 16 (1) | 16 (1) | 15 (1) | 16 (1) |
| Cooking | 20 (1) | 20 (1) | 20 (1) | 20 (1) | 20 (1) | 20 (1) |
| Foraging | 16 (1) | 16 (1) | 17 (1) | 16 (1) | 16 (1) | 17 (1) |
| Melee | 14 (3) | 21 (2) | 16 (3) | 18 (3) | 22 (2) | 19 (3) |
| Scavenging | 21 (2) | 21 (2) | 21 (2) | 22 (2) | 21 (2) | 22 (2) |
| Spellcraft | 18 (1) | 17 (1) | 17 (1) | 18 (1) | 17 (1) | 17 (1) |
| Wayfinding | 22 (1) | 21 (1) | 21 (1) | 22 (1) | 22 (1) | 22 (1) |
| Woodcutting | 19 (2) | 18 (2) | 20 (2) | 20 (2) | 19 (2) | 20 (2) |

The spine's B36 "scavenging 50" cannot be reached in any phase. Melee stands in different phases on different routes.

**Stores** (measured at each end; projected at 1176 h):

| Store (cap) | Sharp end | Typical end | Whenever end | Sharp 1176 h | Typical 1176 h | Whenever 1176 h |
|---|---|---|---|---|---|---|
| charwood (36) | 25.78 | 27.28 | 34.63 | 36 | 36 | 36 |
| stakes (36) | 36 | 36 | 36 | 36 | 36 | 36 |
| cleared (72) | 72 | 72 | 72 | 72 | 72 | 72 |
| ore (36) | 29.76 | 30.11 | 36 | 36 | 36 | 36 |
| stones (24) | 14.8 | 12.9 | 16.78 | 17.71 | 17.94 | 23.27 |
| cord (12) | 10.88 | 11.13 | 11.29 | 11.87 | 12 | 12 |
| iron (12) | 0 | 0 | 0 | 0 | 0 | 0 |
| post stores (36) | 0.02 | 0 | 0.16 | 0.01 | 0.01 | 0.01 |
| smoked (72.01) | 18.98 | 27.55 | 16.66 | 17.32 | 18.24 | 22.11 |
| stew (36) | 12.33 | 12.33 | 12.33 | 12.33 | 12.33 | 12.33 |
| tallow (6), scrap (12), clay (12) | 6, 12, 12 | 6, 12, 12 | 6, 12, 12 | the same | the same | the same |
| roots (101.25), ashed ground (24), wraps sewn (130) | at cap | at cap | at cap | at cap | at cap | at cap |
| arrivals (cap 60) | 33 | 33 | 33 | 33 | 33 | 37 |
| meals | 657.69 | 790.3 | 804.5 | 806.74 | 972.87 | 982.44 |
| camp | 10 385 926.5 | 10 612 726.36 | 10 799 999.8 (Camp 24's held marker) | 10 799 999.8 | 10 799 999.8 | 10 799 999.8 |
| `still_left` (168) | 149.81 | 146.54 | 142.36 | 0.01 | 0.01 | 0.01 |
| film (24) | 18.19 | 21.46 | 7.45 | 5.57 | 5.8 | 5.81 |
| `damp_left` (150) | 148.45 | 145.89 | 139.8 | 0 | 0 | 0 |
| damp (24) | 0.78 | 2.05 | 5.1 | 24 | 24 | 24 |
| fish rising (24) | 0 | 0 | 0 | 0 | 0 | 0 |
| ruddle, pages (12) | 0 | 0 | 0 | 0 | 0 | 0 |

| Clock | Sharp end | Typical end | Whenever end | At 1176 h (projected, every route) |
|---|---|---|---|---|
| `drift_clock` | 858.2 | 861.47 | 865.64 | 1008 |
| `still_clock` | 522.2 | 525.47 | 529.64 | 672 |
| `r3_clock` | 168.82 | 170.11 | 170.25 | 312.6-318.6 |
| `forge_clock` | 60.05 | 63.3 | 67.51 | 209.8 |

| Tally or count (end) | Sharp | Typical | Whenever |
|---|---|---|---|
| `dig_ore` done | 47 | 37 | 47 |
| `hang_torch` done; `jump_colony` done | 103; 10 | 55; 7 | 72; 9 |
| `run_cart` done; `walk_hill` done | 84; 16 | 71; 9 | 91; 14 |
| `walk_seams` done | 14 | 10 | 13 |
| casts | tracker n13, smith n3 on every route | | |

**What the projection does not show.** With nobody deciding, nothing of days forty-four to forty-six is tapped or
answered, so `iron`, `ruddle`, `pages` and the deep walks stay at 0, the arrivals stay at 33 (37 on whenever, whose saved
rule answers O-hammer), the seams' chore runs unanswered (damp at its cap), and P8's stakes, stones and cleared are never
taken. A played route at 1176 h holds less stakes, stones and cleared than the projection by P8's 20 each (week seven's
design), and more iron. The projection is used only where those differences cannot matter: the clocks, the Still's pools
at the turn, and the stores no week-seven card takes.

**From other sources:**
- Arrivals reach 45 by O-fog (night 49) on every push route: #772's route test asserts O-fog lands on each, and every week
  seven arrival is authored (O-hammer 4, the scribes 3, B33's kin 3, O-fog 2, on 33 measured).
- Sharp casts the scribe on n32, typical on n31, whenever on n33 (#772's routes, `SORTER`).

**Not measured:** anything inside weeks seven's later chapters or week eight. Nothing is played past day forty-three's ends.

## Landing bands

D-93 (`pace_scale` 1.0), hours from the save's start. Week eight opens on the calendar (the Drift's turn at 1176 h). Sharp
floors are 0.83 × (day − 0.5) × 24; every one falls before the turn (B34's is 986.0 h).

| Beat | Target day | Typical band | Sharp floor | What holds it | Estimate, typical | Estimate, sharp |
|---|---|---|---|---|---|---|
| V1 (clock) | 50 | 1176 | 1176 | `after_time` 4 233 600 s | 1176 | 1176 |
| B34 ★ | 50 | 1176-1200 | 986.0 | A53 ready at 1184 h (`drift_clock` 1016); the snare line from banked cord and stakes | 1186-1192 | 1184-1186 |
| B35 | 51 | 1200-1224 | 1006.0 | A54 ready at 1208 h; P9's sixth stage | 1208-1216 | 1208 |
| B36 | 53 | 1248-1272 | 1045.8 | A55 ready at 1256 h; the dig's sixth stage | 1256-1262 | 1256 |
| B37 | 55 | 1296-1320 | 1085.6 | A56 ready at 1304 h; P10's twelfth stage | 1304-1312 | 1304 |
| dusk 56 | 56 | 1338 | 1338 | `after_time` 4 816 800 s | 1338 | 1338 |
| the Clear's turn (week nine) | 57 | 1344 | 1344 | | 1344 | 1344 |

B37's risk is P10: seam stone binds it. If typical's twelfth stage lands after 1304 h, B37 follows P10, not the morning;
the lever is the quarry's make, then the raid's base, never A56's morning.

## The chain that holds each beat

| Clock or gate | Condition | Sharp | Typical |
|---|---|---|---|
| V1 | `after_time` 4 233 600 s | 1176 | 1176 |
| `still_left`, `damp_left` at 0 → `film_ends`, `damp_ends` | the pools' drains, within the hour | 1176-1177 | 1176-1177 |
| SL51 | `drift_clock` ≥ 1010 | 1178 | 1178-1180 |
| V2, the snare line shown | `drift_clock` ≥ 1011, V1 | 1179 | 1179-1182 |
| the roofs' chip (`ash_laden`) | roof ash ≥ 16 (2 an hour from the turn) | 1184 (a route's old rule cures it) | 1184 |
| the track's chip (`drifted`) | road ash ≥ 12 (1 an hour) | 1188 (the same) | 1188 |
| snare line stage 2 → V3 | 2 × 1800 s from banked cord | 1180 | 1181-1185 |
| snare line stage 4 → A53 shown | 4 × 1800 s | 1181 | 1183-1189 |
| A53 → B34 | ready at 1184 h, 600 s (D-307: the arrivals count is not read) | 1184-1186 | 1186-1192 |
| V4 | B34 + 3 h | 1187 | 1189-1195 |
| V5, P9 shown, n44 joins | B34 + 6 h | 1190 | 1192-1198 |
| P9 stage 3 → the raid, the watch | 3 × 2400 s | 1193 | 1196-1203 |
| SL52 | B34 + 10 h | 1194 | 1196-1202 |
| V6 | P9 stage 3, V5 + 8 h | 1198 | 1200-1206 |
| P9 stage 6 → V7, the camp's cards, A54 shown, Camp 25 | 6 × 2400 s | 1196-1200 | 1202-1212 |
| A54 → B35 | ready at 1208 h, 600 s | 1208 | 1208-1216 |
| V8, the raider's step | `camp_clock` ≥ 6 | 1214 | 1214-1222 |
| V9, the dig shown | `camp_clock` ≥ 10, V8 | 1218 | 1218-1226 |
| O-split | `camp_clock` ≥ 14 | 1222 | 1222-1230 |
| dig stage 2 → V10 | 2 × 2400 s | 1220 | 1222-1230 |
| V11, P10 and the scribe's cards shown | `camp_clock` ≥ 20, V10 | 1228 | 1228-1236 |
| `camp_choked` | camp ash ≥ 12 (0.5 an hour from B35) | 1232 | 1232-1240 |
| SL53 | `camp_clock` ≥ 26 | 1234 | 1234-1242 |
| dig stage 5 → V12 | 5 × 2400 s | 1226 (V11 first) | 1230-1246 |
| dig stage 6 → A55 shown | 6 × 2400 s | 1228 | 1232-1248 |
| A55 → B36 | ready at 1256 h, 600 s | 1256 | 1256-1262 |
| P10 stage 3 → V13 | with B36 + 4 h | 1260 | 1260-1268 |
| P10 stage 6 → SL54 | | 1262-1270 | 1266-1280 |
| P10 stage 9 → V14 | | 1270-1280 | 1278-1294 |
| SB-face | `camp_clock` ≥ 96 | 1304 | 1304-1312 |
| O-price | `camp_clock` ≥ 98, SB-face | 1306 | 1306-1314 |
| P10 stage 12 → A56 shown | 12 × 2400 s | 1280-1290 | 1290-1302 |
| A56 → B37, `r4_clock`, Camp 26 | ready at 1304 h, 600 s | 1304 | 1304-1312 |
| V15 | B37 + 6 h | 1310 | 1310-1318 |
| dusk 56, V16 | `after_time` 4 816 800 s, V15 | 1338 | 1338 |

**The levers, in order:** the snare line's stage count (never A53's morning); P9's stage count; the raid's bases and the
watch's hold (odds), never the quarry's bar; the dig's stage count; P10's seam stone (the quarry's make), then the raid's
base; A53 to A56's mornings never move.

## The arithmetic (estimates)

**The snare line from the bank.** 8 cord and 4 stakes against cord 10.9-11.3 and stakes 36 at the ends (measured), cord
11.9-12 projected at 1176 h: every route holds every stage's inputs at the turn unless a week-seven job took cord
(`j_deep_rope`, 2). Four stages × 1800 s = 2 h of hands at full. Week seven's first chapter measured the hands' share:
`lamp_way`'s 4 h of hands took 12-14 h on every route (`../week-seven/week-seven-numbers.md`), about 30%; at that rate the
line takes 6-7 h from V2, so on typical it is done about 1186-1189 h and B34 follows within a visit. The morning binds
sharp.

**The camp.** 12 stakes, 6 iron and 12 cleared over six stages; 4 h of hands, 13 h at the measured share. Iron is the only
store not banked at the ends (0: the forge's cards open on day forty-four). Between B33 and V5 (about 48 h) the smith's
card at a half share makes about 24 iron against a cap of 12 (week seven's estimate of 0.5 an hour), so iron is at or near
its cap at V5 on a route that runs the forge, and P8's 10 are taken before. A route that never ran the forge makes the
camp's 6 iron on the hands' `forge_iron` (1800 s each): 3 h more of hands.

**The raid.** loss_bp = T / (T + P). Camp base 10, raider base 10 (placeholders). Unwatched: one in two. One lane on watch,
its card running: P 20, one in three. Two: P 30, one in four. Three: P 40, one in five. After V8 (T 12.5): unwatched 0.56,
one lane 0.38, two 0.29. The lights add 10 each while they run. One fight an hour; each loss takes one seam stone, so the
worst take is 0.56 an hour.

**Seam stone.** The hands' `quarry` makes 3 in 1800 s: 6 an hour at full, 0.6 at a tenth, 3 at full under the camp's chip
(halved), 0.6 at a fifth under the chip. Each of those is more than the worst raid's 0.56. The road crew's `{lane}_quarry`
(2400 s, 1 smoked → 3) runs at its share times the crew's free members (`docs/decisions/people.md`, "A crew's size is its
multiplier"). P10 takes 24 over twelve stages; at 1.5 an hour net (typical's expected hands and crew shares, less two
lanes' raid losses: estimate) that is 16 h of quarrying across the 70 h between the camp's finish and A56's morning.
Seam stone caps at 12, so the order card draws it in pairs as it comes.

**Stakes.** Required: 40 (the line 4, P9 12, the dig 12, P10 12) against 36 at the ends (measured), less P8's 20 taken
before the turn (week seven's design): about 16-36 banked at 1176 h (estimate). `{lane}_stakes` makes 1 in 1200 s from 4
damp wood, 3 an hour for a lane at full; one lane at a quarter share over the week makes about 125, far past need. Stakes
sat at their cap through every measured end, so the shares to make them are there; a route that moved them all elsewhere
finds the dig and P10 waiting on stakes, which their faces say. Camp 25 raises the cap to 48 at P9's finish.

**Cleared.** Required: 48 (P9 12, P10 36) against 72 at the ends on every route (measured), less P8's 20: about 52 at
1176 h (estimate), and the track's cure makes 3 a clear all week.

**Charwood.** Required: the dig's 6. Optional: the deep walks, the seams' cure (until the turn), the post's warming,
`bind_heat`, the torch. 25.8-34.6 at the ends (measured), cap 48 from Camp 24.

**The trade.** 3 wraps, 6 roots and 1 clay a trade against 130, 101.25 and 12 banked (measured, every route, both ends):
about 12 trades from the bank before clay's makers matter (`dig_clay` and its twins, uncapped). Each trade makes 4 eel oil and 1 ruddle; a lit camp takes 1 eel
oil in 2400 s, so one trade lights the camp for about 2.7 h at full, and three a day light its nights. O-price's ask raises the price by half.

**Arrivals.** 45 by night 49 (above); B34 +1, V5 +1, O-split +2: 49 by B36 on every route (estimate), cap 60. The table's
cost +1 an hour for each of the three joins.

**Camp.** On typical the camp rose from Camp 23's marker (9 600 000) at B30 (1025.4 h) to 10 612 726 at the end (1029.5 h):
about 250 000 an hour (measured, one route, one stretch); whenever stood at Camp 24's held marker at its end. Each
1 200 000 step is reached within hours of the last lift; the builds lift the levels.

**The finite pools against what progress takes** (the owner's direction; issue #438's check reads it the same way):

| Store | Required this week | Its makers | Supply over the week |
|---|---|---|---|
| cord | 8 (the snare line) | `n4_cord`, `twist_cord`, `{lane}_cord`, `hunt_deer`, uncapped | 10.9-11.3 measured; 11.9-12 projected at 1176 h |
| stakes | 40 | `cut_stakes`, `{lane}_stakes`, uncapped | about 16-36 at 1176 h (estimate); 3 an hour a lane |
| iron | 6 (P9) | `forge_iron`, `{lane}_forge_iron`, uncapped | about 12 at V5 on a forging route (estimate) |
| cleared | 48 | the clearing cards and the track's cure, uncapped | about 52 at 1176 h (estimate) |
| charwood | 6 (the dig) | the post's upkeep, the Ashwood walks, uncapped | 25.8-34.6 measured |
| seam stone | 24 (P10) | `quarry`, `{lane}_quarry`, uncapped | new; 6 an hour on the hands at full |
| `drift_left`, `track_left`, `bloom`, `bear_sign`, `camp_ash_left`, the drains' pools | nothing | the turn, B35 | optional or machinery |
| scrap, tallow | nothing | none uncapped (scrap: finds only; tallow: the bear) | left alone |

## Per visit (density)

The same targets as weeks one to seven, held on typical from V1's visit to V16's.

| Check | Target |
|---|---|
| New things per visit | mean ≥ 6 over each chapter's visits; none under 3 |
| Bigger things | ≥ 1 per visit |
| First new thing | within 60 s of opening |
| Something to spend | ≥ 1 per return: an affordable card taking a store at ≥ 80% of its cap |
| Something to decide | ≥ 1 per visit from content (an answer, a choice of two, a share or rule change that moves which of two goals lands first); queuing a build's stage never counts. This week's shares: who keeps watch against home work; the quarry against the dig and the causeway; the trade's goods for lights and ruddle against keeping the hands on the builds; stakes against the other uses of a lane; the camp's cloths against the quarry's halved make |
| Idle | no stretch over 90 s inside the activity window |
| Runs | no run of one card over 3 |
| Effort between bigger things | at most 10 |
| Visits, typical | day fifty 4; day fifty-one 6; day fifty-two 8; day fifty-three 10-12 |
| Visits, sharp | about 60 over the week; every one with a decision |

**The bigger thing in each typical visit, and its decision** (the design's expectation; the simulator replaces it):

| Visit | Bigger thing | Spend (store near cap) | Decide |
|---|---|---|---|
| 50a | V1, the season | the bloom (`bloom` full) | the bloom against the hands' other work; who climbs the roofs (or the old rule) |
| 50b | V2, the snare line | the line's stages (stakes at cap) | the line against the bloom |
| 50c | V3 | the line's stages | the track's cure: by hand, by rule or left |
| 50d | B34 ★ | `j_door_sacking` (wraps at cap) | Margaret's share; the job |
| 50e | V4 | | Margaret's snares against the forge |
| 50f | V5, P9, n44 | P9's stages (stakes, cleared at cap) | the smith's share on the forge against the digging |
| 51a | SL52 | P9's stages | stakes against the forge's lanes |
| 51b | V6, the raid, the watch | | who keeps watch, against what each makes at home |
| 51c | V7, the camp's cards | the quarry | the quarry's hands share against the watch |
| 51d | B35 | the trade (wraps, roots, clay at cap) | the trade's goods for lights against the builds |
| 51e | V8 | | the watch against the new odds; the lights |
| 51f | V9, the dig | the dig's stages (stakes) | the dig against the quarry |
| 52a | O-split, the camp's chip | `hang_cloths` (wraps at cap) | the answer; the camp's rule |
| 52b | V10 | | the dig's share against P10's coming stone |
| 52c | V11, P10, the scribe's cards | P10's stages (cleared at cap) | pages to charts or kept; the scribe's share |
| 52d | SL53, a job | | P10's stone against the dig's stakes |
| 52e | V12 | | the dig's last stages against P10 |
| 53a | B36 | | |
| 53b | V13 | a P10 stage | the watch against the quarry |
| 53c-54a | SL54, P10, the raids | P10's stages | `mark_flats` or more charts; the trade |
| 54b | V14 | | the quarry's share for the last stages |
| 55a | SB-face, O-price | | the answer (no kind's rule) |
| 55b | B37 | | |
| 55c | V15 | | the watch for week nine |
| 55d-56c | levels, the chores | | the chores' rules against the quarry |
| 56d | V16 | | (the edge of week eight's content: the exception stands) |

## Per absence

Overnight returns bringing four or five things are welcome (owner, 2026-11-24): the design never caps them. Expected at
most three moments in a 3-9 h absence: night 49 → 50a: V1 and SL51 (two). 50d → 50e, 50e → 50f: V4, V5 (two on a long
one). 51a → 51b: SL52 and V6 (two). 51d → 51e → 51f: V8 and V9 (two). 52a: O-split and the camp's chip (two). 52b → 52c:
V10 and V11 (two). 55a: SB-face and O-price (two). Every other absence brings one. The jobs share absences with at most one
moment.

## Cap loss, per chapter end

A readout, never failed (owner, 2026-11-20: the threshold is ours). Expected, by arithmetic only:

| Store | Day fifty | Day fifty-one | Day fifty-two | Day fifty-three |
|---|---|---|---|---|
| stakes | the line takes 4 | P9 takes 12 | the dig, P10 | P10; cap 48 from Camp 25 |
| cleared | (no taker) | P9 | P10 | P10 done: refills, the expected loss at the edge |
| wraps, roots, clay | `j_door_sacking` | (no taker until B35) | the trade, the cloths, `j_camp_oven` | the trade, the cloths |
| seam stone | | the quarry fills it | P10 | P10 done: at cap again |
| eel oil, charts, ruddle | | | the trade, the scribe | the lights, `mark_flats`, `bind_heat` |
| ashed ground, scrap, tallow | (no sink this week) | | | |

## Odds targets (combat)

loss_bp = T / (T + P) (`engine/design/combat/fights.txt`, "FIGHTS").

| Fight | Prepared | Loss share | Notes |
|---|---|---|---|
| `raid_camp` | nobody on watch | about 1 in 2 (0.56 after V8) | a lost raid takes one seam stone, never a hurt |
| `raid_camp` | one lane on watch, its card running | about 1 in 3 (0.38 after V8) | |
| `raid_camp` | two lanes on watch | about 1 in 4 (0.29 after V8) | |
| `raid_camp` | two lanes and the lights | about 1 in 5 (0.24 after V8) | |
| `walk_deep` | as week seven | as week seven's measured readout | unchanged |

The preparation check: a route with two lanes on watch loses measurably fewer raids than one with none.

## The 2 AM test

Level across night 49 to night 56: the chips by rules the route writes at each chip's first showing (the roofs' and the
track's already written in weeks two and five; the camp's new); the quarry, the watch, the lights and the deep walks held
in the mix; the four builds by their order cards; O-split by the kind's rule; the jobs answered in the visit they show,
one-offs queued When ready; A53 to A56 queued When ready from the visit they show; the raids and the colony as flows; the
cures by a rule or in the mix; O-price answered whenever the route answers it (nothing reads it this week). The babysitter
and the whenever player end week eight with the same stores and tallies, or the report names the visit.

## Placeholders the simulator sets

| Placeholder | Set to |
|---|---|
| the snare line (4 × 2 cord, 1 stakes, 1800 s) | done before 1184 h on sharp and by 1192 h on typical from the bank |
| P9 (6 × 2 stakes, 1 iron, 2 cleared, 2400 s) | typical's sixth stage before 1212 h |
| `camp` base 10, `raider` base 10, the watch +100%, the lights +100%, V8 +25% | the odds above on typical |
| `quarry` (1800 s, 3 seam stone), `{lane}_quarry` (2400 s, 1 smoked → 3) | P10 never waits on seam stone for more than a visit on typical |
| the dig (6 × 2 stakes, 1 charwood, 2400 s) | done before 1256 h on typical |
| P10 (12 × 2 seam stone, 1 stakes, 3 cleared, 2400 s) | typical's twelfth stage before 1304 h |
| camp ash 0.5 an hour, `camp_choked` at 12, the quarry −50% | unruled, the chip shows from about day 52 to the turn |
| the trade (3 wraps, 6 roots, 1 clay → 4 eel oil, 1 ruddle) | a route that trades keeps the camp lit through its nights from V8 (about 8 h a day) |
| Camp 25 at 12 000 000, Camp 26 at 13 200 000 | typical stands at each marker before its lifting stage |
| Lucy's jobs' countdown (`ask_wait`) | each typical and sharp return with no other decision finds one |

## Verified

- **The read.** Day forty-three's saved ends from nightly run 46248173082, loaded under this branch's rules and read with
  the engine; the projection to 1176 h by the engine with nobody deciding. The script and both outputs are kept by the
  author.
- **The flat check over the designed order.** A scratch copy of `content/beats.yaml` from week seven's last chapter's
  branch (`w7-day46`, which carries every week-seven list), with this week's five lists as `week-eight.md` designs them,
  the four spine entries' gates and `pays`, and SL51 to SL54, run through `content/team/tools/flatcheck.py`: without D-301
  it raised exactly the six flags D-301 lists (near_untouched on 50a, 50b, 50e, 51e and 52c; thread_no_end for th-town at
  V14, the acceptance week seven carried at O-fog, moved to the thread's new last entry); with D-301 it reports 0 flags.
  The same branch's own run is unchanged (0 flags).
- Nothing is played through week eight: the bands are targets for the simulator to measure.
