# Week six: landing bands, targets and the arithmetic behind them

Spoilers: under `content/`, never shown to the owner. Ids and numbers only, no lines. The spec is `week-six.md`. A figure
marked **measured** is; everything else is a target or an estimate, labelled, for the week-six simulator
(`docs/design/weeks/week-six-plan.md`, item 9) to replace.

## What is measured, and what is not

**Measured, from main's committed readouts** (`app/tests/readouts/weektwo/`, played by CI through day thirty-three):

| Beat | Typical (h) | Sharp (h) | Whenever (h) | Band (typical) |
|---|---|---|---|---|
| B22 | 685.2 | 686.8 | 689.1 | 672-696 |
| B23 | 720.2 | 720.1 | 720.2 | 720-744 |
| B24 | 776.4 | 778.0 | 773.3 | 768-792 |
| B25 | 820.4 | 822.1 | 817.3 | 816-840 |
| Y15 (dusk 35) | 834.0 | 834.0 | 834.0 | on the calendar |

(B25's hours agree with `weektwo-thirtythree-<route>.txt`: day 34.18, 34.25 and 34.06; the rest are the probe's below,
whose landings match the readouts to the tenth of an hour.)

Day thirty-three's chapter on typical (`weektwo-thirtythree.txt`): 12 visits; **decide 0 on 8 of the 12**; per absence, 2-8 h
returns decided 3 times in 8, 8 h+ returns once in 4. Day thirty's: decide 0 on 4 of 7. Day thirty-one's: decide 0 on 3 of
11. Cap loss at day thirty-three's end, away 8 h: charwood, stakes, cleared, wraps, windbreak and ashed ground 100%, roots
85%, post stores 58%, stones 18%; away 24 h: post stores 61%, stones 20%. The pacing readout (`weektwo-pacing-*.txt`) still
reads from day twenty-five's plays and is not used.

**Measured at the end of week five by a local probe** (one chapter per route, under the writer rules' single-probe
allowance): each route's saved day-thirty-one end from CI run 46139575652 (the day-thirty-three pull request's, its
`chapter-saves-typical-5`, `-sharp-7` and `-whenever-4` artifacts), loaded under main's rules at `fdc4f2f8` and played on
through day thirty-three by the route players (`tests.weektwo.routes.play_on` with `laters("thirtythree", route)`), then
read with the engine's `value`, `store_cap` and `level`. Read at the play's end: typical 842.6 h, sharp 834.4 h, whenever
839.7 h. Stores in items.

| Skill | Sharp | Typical | Whenever |
|---|---|---|---|
| Scavenging | 21 | 20 | 20 |
| Woodcutting | 19 | 19 | 20 |
| Foraging | 16 | 16 | 17 |
| Cooking | 18 | 17 | 18 |
| Arcana | 15 | 15 | 16 |
| Melee | 21 | 21 | 21 |
| Spellcraft | 16 | 15 | 14 |
| Wayfinding | 20 | 19 | 20 |

No skill at its phase's top (22). Arcana rose one level from 672 h to 842 h on typical (14 to 15: #27's 672 h figures and
this probe), the slowest of the eight.

| Store (cap) | Sharp | Typical | Whenever |
|---|---|---|---|
| charwood (36) | 36.0 | 36.0 | 36.0 |
| stakes (36) | 36.0 | 36.0 | 36.0 |
| post stores (36) | 36.0 | 36.0 | 36.0 |
| cleared (72) | 72.0 | 72.0 | 72.0 |
| stones (18) | 15.8 | 18.0 | 18.0 |
| cord (12) | 10.0 | 11.0 | 11.2 |
| scrap (12) | 12.0 | 12.0 | 12.0 |
| smoked | 14.2 of 108 | 18.0 of 72 | 25.0 of 72 |
| stew (36) | 13.0 | 13.0 | 13.0 |
| pelt (12) | 7.4 | 7.2 | 7.1 |
| hair (12) | 2.5 | 0 | (not read) |
| tallow (6) | 6.0 | 6.0 | 6.0 |
| arrivals (cap 40) | 28 | 28 | 28 |
| meals | 467.6 | 564.0 | 554.5 |
| `hill_trips` | 9.0 | 6.1 | 7.9 |
| camp | 7 199 999.86 (the held marker) on every route | | |
| roof ash | 12.8 | 0 | (not read) |
| road ash | 0 | 0 | (not read) |

| Tally | Sharp | Typical | Whenever |
|---|---|---|---|
| `line_lost` / `line_fought` | 29.7 / 127.2 | 42.0 / 127.2 | 40.6 / 122.2 |
| `pack_chained` | 39 | 21 | 14 |

`clear_clock` read 506.6 at 842.6 h on typical, so it stands at 504 at 840 h (week three's clock, never stopped).

**Not measured:** anything inside week six. Nothing is played past night 35.

## Landing bands

D-93 (`pace_scale` 1.0), hours from the save's start. Week six opens on the calendar (the Clear's turn at 840 h). Sharp
floors are 0.83 × (day − 0.5) × 24; every one falls before the turn.

| Beat | Target day | Typical band | Sharp floor | What holds it | Estimate, typical | Estimate, sharp |
|---|---|---|---|---|---|---|
| X1 (clock) | 36 | 840 | 840 | `after_time` 3 024 000 s | 840 | 840 |
| B26 ★ | 36 | 840-864 | 707.2 | A45 ready at `clear_clock` 508 (848 h); P6 from banked stores | 849-858 | 848 |
| B27 | 38 | 888-912 | 747.0 | `seam_trips` 5, `r3_clock` 36, X7 | 891-905 | 884-890 |
| B28 | 39 | 912-936 | 767.0 | A47 ready at `r3_clock` 64 | 917-930 | 912-915 |
| B29 | 41 | 960-984 | 806.8 | P7's tenth stage, then A48 ready at `clear_clock` 630 (966 h) | 966-978 | 966 |
| dusk 42 | 42 | 1002 | 1002 | `after_time` 3 607 200 s | 1002 | 1002 |
| the Still's turn (week seven) | 43 | 1008 | 1008 | | 1008 | 1008 |

B29's risk is P7: ore binds it. If typical's tenth stage lands after 966 h, B29 follows P7, not the morning; the lever is
ore per stage, then the digging's bar, never A48's morning.

## The chain that holds each beat

| Clock or gate | Condition | Sharp | Typical |
|---|---|---|---|
| X1 | `after_time` 3 024 000 s | 840 | 840 |
| SL42 | X1 + 1 h | 841 | 841 |
| X2, P6 shown | `clear_clock` ≥ 503, X1 | 843 | 843-846 (the visit after) |
| P6 stage 3 → X3 | 3 × 2400 s from banked stores | 845 | 846-850 |
| P6 stage 6 → A45 shown, Camp 21 | 6 × 2400 s | 847 | 848-854 |
| A45 → B26 | ready at `clear_clock` ≥ 508, 600 s | 848 | 849-858 |
| the frost's chip | rime ≥ 12 (1 an hour from the turn) | 852 | 852 |
| X4 | `seam_trips` ≥ 1 (7200 s at full hands) | 851 | 853-862 |
| the post's chip | post rime ≥ 12 (0.5 an hour from B26) | 872 | 873-882 |
| X6 | `seam_trips` ≥ 3 | 866 | 872-880 |
| X5 (night 37) | `clear_clock` ≥ 549, B26 | 885 | 885 |
| X7 | `r3_clock` ≥ 30, X6 | 878 | 880-888 |
| B27 | `seam_trips` ≥ 5, `r3_clock` ≥ 36, X7 | 884-890 | 891-905 |
| X8, P7 shown | `pipe_clock` ≥ 4, B27 | 888-894 | 895-909 |
| SL43 | `clear_clock` ≥ 540 | 876 | 876 |
| X9 | `r3_clock` ≥ 48, B27 | 896 | 897-906 |
| SL44 | `pipe_clock` ≥ 8 | 892-898 | 899-913 |
| O-steam | `meals` ≥ 555, `pipe_clock` ≥ 10 | 894-927 (sharp's meals are lower) | 901-915 |
| X10, A47 shown | `seam_trips` ≥ 6, `r3_clock` ≥ 56, X9 | 900-905 | 905-915 |
| A47 → B28 | ready at `r3_clock` ≥ 64, 1200 s | 912-915 | 917-930 |
| SL45 | `mend_clock` ≥ 12 | 924-927 | 929-942 |
| X11 | `mend_clock` ≥ 24 | 936-939 | 947-950 (measured 949.6) |
| X12 | P7 stage 5, `mend_clock` ≥ 30 (P7's middle stages land before B28) | 942-945 | 953-956 (measured 955.6) |
| SL46 | `clear_clock` ≥ 610 | 946 | 946 |
| Camp 22 | P7's finish (stage 10: a camp level lifts at a card's cap) | 931-940 | 945-950 |
| X13 | P7 stage 8, `mend_clock` ≥ 36 | 948-951 | 959-962 (measured 961.6) |
| A48 → B29 | P7 stage 10; ready at `clear_clock` ≥ 630, 600 s | 966 | 966-978 |
| O-first-iron | B29 + 2 h | 968 | 968-980 |
| X14 | `forge_clock` ≥ 8 | 974 | 974-986 |
| dusk 42, X15 | `after_time` 3 607 200 s, X14 | 1002 | 1002 |

**The levers, in order:** P6's stage count (never A45's morning, which is a story fact); the seam walks' post stores and
bar, then B27's count; A47's `r3_clock` 64 (the walks' second day below); P7's ore per stage, then the digging's bar; A48's
morning never moves.

## The arithmetic (estimates)

**P6 from the bank.** 36 charwood, 24 stakes, 6 cord, 12 post stores against 36, 36, 10-11 and 36 banked (measured): every
route has every stage's inputs at 840 h. Six stages × 2400 s = 4 h of hands at full; under its order card the hands run it
at full whenever charwood ≥ 12, so typical finishes P6 inside its next two visits and B26 waits on A45's 848 h.

**The post's store** (36 at cap, 58% of its making lost on an 8 h absence: measured). Draws from B26: the upkeep 0.1 an hour
(D-232 cut it to a tenth), the hill's walks 0.26, the seam walks 0.26 (2 each at 0.13 an hour), P6 12 once,
the colony's raid from X5 (one fight an hour; unheld about one in two lost, 1 each: 0.5; held about one in five: 0.2), the
post's chip +50% of the upkeep while it shows (0.05). Draws total 0.9-1.2 an hour against the carts' 0.7 at typical's share
(D-232's probe) and up with the burners' half-again speed: the store leaves its cap for the first time since week five and
binds the seam walks against the hill's, which is the week's first share decision.

**The seam walks.** `walk_seams` 7200 s on the hands, the twin 28 800 s. At 15% hands and one lane at 25%: 0.075 + 0.031 =
0.11 walks an hour; five by about 46 h after B26 (900 h on typical), so B27 lands on the count near the band's middle, and
`r3_clock` 36 is a floor only sharp meets. Won at about two in three (Melee 21, the hands' side, against base 10); ore 2 and
chitin 1 per won walk.

**Ore.** `dig_ore` 1800 s, 1 ore; the twin 7200 s. At 15% hands and one lane at 25%: 0.3 + 0.125 = 0.43 an hour, plus the
walks' 0.15: about 0.58 an hour from X4. P7 takes 20 over its ten stages: about 35 h of ore from X8 (895-909 h), so the
tenth stage near 945-960 h if the stones keep up, and B29 on A48's morning.

**Stones.** 18 banked at cap (measured), 24 from Camp 21 (P6's last stage); the hill's walks 0.26 an hour and the everyday
cards. P7 takes 40: the bank pays the first four to six stages, and the hill's share pays the rest. The hill's walks
against the seam walks is the post store's decision again, from the other side.

**Charwood and cleared.** P6 takes 36 and P7 40 of charwood (makers about 1.7 an hour, week five's figure: estimate); P7
takes 20 of cleared (72 banked at cap, measured), the post's rime 4 a bank. Both leave their caps this week for the first
time since week three.

**The table.** Smoked stood at 14-25 (measured), the table +1 an hour from O-steam. The table running dry pauses eating and
slows arrivals, never more; the carts' smoked against the table stays week five's dial.

**The colony.** loss_bp = T / (T + P). Base 10 per member, 8 members, one fight an hour from X5. The lift side's base 10
(placeholder): unheld T 10 against P 10 = one in two; the torch +200%: P 30, one in four; the torch and O-first-iron's gate
(+100%): P 40, one in five. The jump on the colony resolves up to 3 due fights per cast (D-225's reach; +1 from Arcana 17).

**The tracker's mending.** `mend` 48, 1 an hour: 48 h unaided. A dressing drains 8; one a day under a rule: about 26 h.
The line's side halved while `laid_up` shows: with the tracker's card at +400% (D-227) the line is held anyway at about one
in five lost; halved, about one in three. Over 48 h at one raid an hour that is about 6 more post stores lost unaided, 3
with dressings: the visible price of not tending, and the reason tending is a decision.

**Arrivals.** O-steam +2 (30), B29 +3 (33). Meals 468-564 at 840 h (measured), about 1.25 an hour on typical while fed
(week five's rate): 560 near 900 h on typical, later on sharp's cellar (at 640, sharp never saw the offer in day thirty-eight).

**Camp.** The camp stands at the held 7 200 000 on every route (measured): Camp 21 lifts the moment P6's sixth stage lands.
Camp 22's marker (8 400 000) is reached only if the camp bar fills 1 200 000 between B26 and P7's sixth stage; the
simulator sets the marker so typical stands at it before P7's finish (stage 10), never after.

**The finite pools against what progress takes** (the owner's direction; issue #438's check reads it the same way):

| Store | Required this week | Its makers | Supply over the week |
|---|---|---|---|
| charwood | 76 (P6 36, P7 40) | the Ashwood walks, the upkeep line, uncapped | 36 banked; about 1.7 an hour |
| stakes | 24 (P6) | the stakes cards, uncapped | 36 banked |
| cord | 6 (P6) | `n4_cord`, the cord cards, uncapped | 10-11 banked |
| post stores | 12 (P6), 10 (the five walks B27 waits on) | the carts, uncapped, from smoked | 36 banked; 0.7 an hour or more |
| stones | 40 (P7) | the hill's walks, everyday cards, uncapped | 15.8-18 banked; about 0.5 an hour |
| ore | 20 (P7) | `dig_ore` and its twin, the walks' won share, uncapped | about 0.58 an hour from X4 |
| cleared | 20 (P7) | the clearing cards, uncapped | 72 banked |
| `frost_left`, `grow_left`, `deer_down`, `post_frost_left`, `mend` | nothing | the turn, B26, B28 | optional or machinery |

## Per visit (density)

The same targets as weeks one to five, held on typical from X1's visit to X15's.

| Check | Target |
|---|---|
| New things per visit | mean ≥ 6 over each chapter's visits; none under 3 |
| Bigger things | ≥ 1 per visit |
| First new thing | within 60 s of opening |
| Something to spend | ≥ 1 per return: an affordable card taking a store at ≥ 80% of its cap |
| Something to decide | ≥ 1 per visit from content (an answer, a choice of two, a share or rule change that moves which of two goals lands first); queuing a build's stage never counts. Day thirty-three measured 4 of 12; week six's target is every visit, which is why the post's store, the ore, the stones, the colony, the frost, the post's rime and the mending are each a share against something else |
| Idle | no stretch over 90 s inside the activity window |
| Runs | no run of one card over 3 |
| Effort between bigger things | at most 10 |
| Visits, typical | day thirty-six 4; day thirty-seven 6-7; day thirty-eight 5; day thirty-nine 14-16 |
| Visits, sharp | about 60 over the week; every one with a decision |

**The bigger thing in each typical visit, and its decision** (the design's expectation; the simulator replaces it):

| Visit | Bigger thing | Spend (store near cap) | Decide |
|---|---|---|---|
| 36a | X1, the Clear | P6 not yet shown: the deer (`deer_down` full) | the deer against the beds' reaping share |
| 36b | X2, P6, the frost's chip | P6's stages (charwood, stakes, post stores at cap) | write the frost's rule, cover by hand, or leave it; who covers (pelts) |
| 36c | X3 | P6's stages | the carts' share now the post's store is being drawn |
| 36d | B26 ★ | the seam walks (post stores) | the seam walks against the hill's walks |
| 36e | X4, the digging | `dig_ore` | the digging against the seam walks (ore against chitin and the count) |
| 37a | the post's chip, `j_lift_bell` | `bank_post` (cleared at cap) | the post's rule; the job |
| 37b | X6, SL43 | `hunt_deer` | the deer against the walks |
| 37c | X5, the colony | `hang_torch` (charwood) | the torch's share against the walks; the jump's cast on the colony |
| 37d | X7 | the walks | the walks' share for B27 against the hill (stones for P7 later) |
| 38a | B27 | | `j_pit_cover`; the colony's torch |
| 38b | X8, P7 | P7's stages (stones at cap, cleared at cap) | the digging against the walks |
| 38c | X9, SL44 | a P7 stage | P7 against the colony's torch (charwood) |
| 38d | O-steam | | the answer; their shares |
| 39a | X10, A47 shown | | `j_trench`; the walks' share now the count is met |
| 39b | B28 | | |
| 39c | the mending, `j_tracker_water` | `dress_wound` (roots) | tend by hand, by rule or leave it; the job |
| 39d-40a | P7, SL45 | P7's stages | the line without its tracker: dust and the carts against the digging |
| 40b | X11 | | the tracker back on the line, or on their old work |
| 40c | X12 | a P7 stage | the digging against the hill's stones |
| 40d-41a | Camp 22, finds, SL46 | P7's stages; `hunt_deer` | the Clear's last deer against the pipe; the post's chip |
| 41b | X13 | a P7 stage | the torch against the walks |
| 41c | B29 | | |
| 41d | O-first-iron | | pins or a gate |
| 42a | X14 | | the smith's share (cast lane) |
| 42b-42c | levels, the chores | | the line's share for week seven; the frost's last covers |
| 42d | X15 | | (the edge of week six's content: the exception stands) |

## Per absence

Overnight returns bringing four or five things are welcome (owner, 2026-11-24): the design never caps them. The design
expects at most two moments in a 3-9 h absence: night 35 → 36a: X1 and SL42 (two). 36d → 36e: X4 (one). 37b → 37c: X5 and
the post's chip on some routes (two). 38b → 38c: X9 and SL44 (two). 41c → 41d: B29 then O-first-iron (two). Every other
absence brings one. The jobs share absences with at most one moment.

## Cap loss, per chapter end

A readout, never failed (owner, 2026-11-20: the threshold is ours). Expected, by arithmetic only:

| Store | Day thirty-six | Day thirty-seven | Day thirty-eight | Day thirty-nine |
|---|---|---|---|---|
| charwood | P6 empties it | the torch | P7 | P7 done: the expected loss at the edge |
| stakes | P6 takes 24 | (no taker: refills toward cap) | the same | the same: expected |
| post stores | P6, the walks | the walks, the colony | the same | the same |
| stones | | (no taker until X8) | P7 | P7 done: expected |
| cleared | | the post's rime | P7, the rime | the rime |
| ore | | P7 not yet shown (the expected failure) | P7 | P7 done; O-first-iron's 4 |
| roots, wraps, windbreak, ashed ground | (no sink this week; week seven's) | | | |

## Odds targets (combat)

loss_bp = T / (T + P) (`engine/design/`, "FIGHTS").

| Fight | Prepared | Loss share | Notes |
|---|---|---|---|
| `walk_seams` | the hands at Melee 21 | about 1 in 3 | a lost walk spends its 2 post stores, brings nothing, never a hurt |
| `walk_seams` | after `r3_clock` ≥ 96 (+25%) | each about a fifth worse | R3's crawler step, near day 40 |
| `colony_lift` | none | about 1 in 2 | |
| `colony_lift` | the torch at a typical share | about 1 in 4 | |
| `colony_lift` | the torch and O-first-iron's gate | about 1 in 5 | |
| `raid_line` | the tracker's card, the chip `laid_up` showing | about 1 in 3 | week five's 1 in 5, halved side |
| `raid_line` | O-first-iron's pins (+100%) | about 1 in 6 | |

The preparation check: a route that keeps the torch on the lift head loses measurably fewer post stores from X5 to night
42 than one that does not; a route that dresses the wound loses fewer to the line than one that does not.

## The 2 AM test

Level across night 35 to night 42: the chips by rules the route writes at each chip's first showing (typical, sharp and
whenever; the babysitter the same instant); the seam walks, the digging and the hill's walks held in the mix; P6 and P7 by
their order cards; O-steam by the kind's rule; the jobs and O-first-iron answered in the visit they show, one-offs queued
When ready; A45, A47 and A48 queued When ready from the visit they show; the raids, the colony and the walks' fights as
flows; the torch and the dressing by a rule or in the mix; the jump on the colony queued. The babysitter and the whenever
player end week six with the same stores and tallies, or the report names the visit.

## Placeholders the simulator sets

| Placeholder | Set to |
|---|---|
| P6 (6 × 6 charwood, 4 stakes, 1 cord, 2 post stores, 2400 s) | done before 848 h on typical from the bank |
| `walk_seams` (7200 s, 2 post stores; won 2 ore, 1 chitin), B27's count (5) | B27 inside its band on typical |
| `crawler` base (10), step +25% at `r3_clock` 96 | the walks' odds above |
| `colony` (8 members, base 10, 1 an hour, 1 post store), `lift` base (10), the torch (+200%) | the colony's odds above |
| `dig_ore` (1800 s, 1 ore) | P7's tenth stage before 966 h on typical |
| P7 (10 × 4 stones, 2 ore, 4 charwood, 2 cleared, 3600 s) | typical's tenth stage in day 40 |
| A47 at `r3_clock` 64 | B28 inside 912-936 on typical |
| `mend` 48, 1 an hour, 8 a dressing; X11 at `mend_clock` 24 | the chip about two days unaided, X11 in day 40 |
| O-steam's meals (560) | they come in day 38 |
| `post_frost` 0.5 an hour, the chip at 12, upkeep +50% | unruled, the chip shows from about day 37 to the turn |
| Camp 22 at 8 400 000, lifted at P7's finish (stage 10) | typical stands at the marker before the stage |
| Lucy's jobs' countdown (`ask_wait`) | each typical and sharp return with no other decision finds one |

## Verified

- **The flat check over the designed order.** A scratch copy of `content/beats.yaml` with this week's five lists as
  `week-six.md` designs them, the four spine entries' gates, `moves` and `pays` as designed, and SL42 to SL46, run through
  `content/team/tools/flatcheck.py`: the result is in the pull request's "Verified" (`week-six.md`, "The flat check, authored
  order", names the flags expected).
- Nothing is played through week six: the bands are targets for the simulator to measure.
