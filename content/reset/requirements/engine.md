# The build's requirements: state, rules, engine, saves and time

**Spoilers: beats and cards are named by id.** Written from the sheets (#949, step 14). Each requirement names what it serves.
Those marked **(plan)** are the four the plan allows by name: the player can't get stuck, saves made in the new game aren't lost, numbers on
screen are true, and the game opens quickly after time away.

- `F` is `content/reset/sheets/format.md`, and the name after it is the section. `W` is `path/act-1/words-and-ids.md`, where the rules every act keeps are stated in full.
- `ARC` is `path/act-1/the-arc-in-one-page.md`, and `SYS` is `systems-worth-adding.md` beside it. "iii-1 gap 5" is item 5 in that stretch's `gaps.txt`.
- "The reader" is `tools/reset_sheets/`. "Carried by" names a row of `docs/systems.md`, or says "new".
- "Static" is one pass over the data with nothing played. "Scenario" is one save put in one state, moved once and read.

## 1. Loading the design

- **EN1. Every stretch is loaded from the first day, and takes part once its `opens` holds.** Serves: iii-2 gap 3. Carried by: Catalogue. Checked by: static, every name in a condition exists in its own or an earlier stretch.
- **EN2. No line, cost, odds figure or rate is typed into code.** A starting size changes in one place. Serves: F "Cards", "Rates". Carried by: Catalogue. Checked by: static, the converted files hold the sheets' ids, texts and numbers.
- **EN3. Every rate, `pays` entry and gift says in fields what it acts on, how, and per what.** The field is `acts`, and `acts-vocabulary.jsonl` lists every value it has. The kinds are: what a store gains or loses in a time; how much a store, cart or place holds; hours of somebody's work; a share of the player's day; a need, whole and lesser; the yield of a card; days of a hurt or a wait; odds; a skill's top; and a price or worth that is only quoted or compared. Serves: F "Rates", every `rates.jsonl`. Carried by: Modifiers. Checked by: static, every record has a known target, operation and period.
- **EN4. A rate is known by its stretch and id together.** Some ids are used by two stretches for different things. Serves: `r_hand_share` (i-2, ii-4), `r_lamps` (i-4, iii-8). Carried by: Catalogue. Checked by: static, a reference to a repeated id names its stretch.
- **EN5. A rate that takes over from another names it in `takes_over`, and only the newer one acts while its `when` holds.** Serves: iii-1 gap 16 (ruled), i-7 gap 1, `r_stew_lamp`, `r_four_mouths`. Carried by: Modifiers. Checked by: static, each "in place of" has the field.
- **EN6. One store has one name.** Some are spelled two ways (`smoked_strips`, `smoked strips`) and a few are whole phrases. Serves: F "Rules for writers", `inputs`, `cost`, `gives`, `takes`. Carried by: Stores and caps. Checked by: static, every item is in one list of stores.

## 2. Conditions and states

- **EN7. One condition language serves every record, with the meanings in `sheet_conditions.py`.** The sheets use every form in the table. Serves: F "Conditions". Carried by: Gates. Checked by: static, the game's parser and the reader's agree on every condition in the sheets.
- **EN8. A state with a `rule` is worked out when it is read, first match first.** With no match it has no value. Serves: F "The files", `bank_now`, `sides_up`. Carried by: Gates. Checked by: static, no rules read each other in a circle.
- **EN9. A `fixed` state keeps the value it had when its condition first held, and that value is saved.** Serves: F "States", `night_watch`, `light_far`. Carried by: Gates. Checked by: scenario, fix it, change what it reads, reload.
- **EN10. `sets` can give a value, add to a count or clear a value.** Serves: F "States", `B26`, `sent_for`. Carried by: Story. Checked by: static, every value set is declared.
- **EN11. `days:` counts time since a scene or question first happened or a card was last finished, and `visited:` counts only days the player looked in.** Serves: F "Conditions", GA1. Carried by: Clock. Checked by: scenario, ten days away moves one by ten and the other by one.
- **EN12. While a `hushes` state holds, no chatter, nag, journal page, screen note or scene of an earlier stretch plays, and the coming-home scene says only what is waiting.** They play later if they still hold. Serves: F "States", `in_fog`, `mourning`, `close_hush`. Carried by: Story. Checked by: scenario, an older scene and a chatter line both ready under `mourning`.
- **EN13. The game sets the states marked `odd`.** They are stores low, empty or over an amount (`wood_out`, `ash_forty`), stores full for a week (`chitin_full`), what raids took (`raid_took`, `carts_gone`), how the player has been answering (`plays_no`, `plays_left`), and a few counts of their own (`hand_past`, `lamps_plain`). `nightly`, on `short_night` alone, is the same kind of thing. Serves: those states. Carried by: Stores and caps, Triggers. Checked by: static, each has a named source in the game.
- **EN14. A count that was ruled the game's, with no record in the sheets, gets one at conversion.** Serves: iv-1 gap 49 (each walker's mark), iii-6 gap 24 (the furthest walk), ii-5 gap 25 (answers to Sorrel). Carried by: Story. Checked by: static, a list of them, each matched to a state.

## 3. Beats and scenes

- **EN15. A visit plays every scene its finished cards brought, and up to three that were waiting, in story order.** A scene opened by another waits for the next visit. Serves: F "Beats". Carried by: Triggers, Story. Checked by: scenario, five waiting scenes give three, then two.
- **EN16. A `light` scene plays on the first visit after a night has passed.** Serves: F "Beats". Carried by: Triggers. Checked by: scenario, two visits in one day and one the next.
- **EN17. An `at_once` scene plays on the same visit as the scene that opens it, after the others, looking again after each.** It counts towards no limit. Serves: F "Beats", `way_1_count`. Carried by: Triggers. Checked by: scenario, a chain of two.
- **EN18. A scene's versions are all picked before its first line, and `says` speaks the lines of a state's value as the scene starts.** With no value it is silent. Serves: F "Beats", "Lines", `heard_1`. Carried by: Story. Checked by: scenario, a line that sets what a later line reads.
- **EN19. A scene waits while somebody who speaks in the version that would play, or is in `waits_for`, or the player if they are in it, is out on a job.** It doesn't wait for people on the card it lands on, or on a card whose later stage `needs` it. Serves: F "Beats", `cork_rolls`, `bench_evening`. Carried by: Story, People. Checked by: scenario for each case.
- **EN20. A build stops at a stage a beat lands on until the beat is seen, and its loads pile up beside it.** Then the pile goes in, up to the next such stage. Serves: F "Beats", GB1, W "Rules every act keeps (Phase 2)". Carried by: Cards. Checked by: scenario, ten days away with a scene halfway up a build.
- **EN21. A scene can give to the stores, take a number, half or all, leave a least amount, and reopen a finished card.** It takes only what is there. Serves: F "Beats", `B7`, `cold_gone`, `wedding_eel`. Carried by: Story, Stores and caps. Checked by: scenario, each kind on a store that is too small.
- **EN22. A result line plays after the scene its card's last stage brought.** Serves: v-1 gap 33, `push_1`. Carried by: Story. Checked by: scenario, that card.
- **EN23. A scene that must not play before another waits with `!waits:` in its `when`, so it never waits for one that can't come.** Serves: iii-3 gap 31 (`ulric_warns` after `valley_night`), iii-5 gap 46 (`last_in_line` before `frost`). Carried by: Triggers. Checked by: static, no two scenes wait for each other.

## 4. Coming home

- **EN24. A visit after three days or more away opens with the coming-home scene, and plays one other if the visit before it wasn't such a return too (`just_back`).** Otherwise it plays as many as any visit. The coming-home scene comes before anything else, what was left included. Serves: F "Beats", GA12, v-6 gap 53 (ruled). Carried by: Chronicle and unwrap. Checked by: scenario at two days and three, and somebody who looks in every three days and every seven, from the start to the end.
- **EN25. The opener, what was finished and what is waiting each come from the latest stretch that wrote that part, and `away` picks the version.** `away` holds for that visit only. Serves: F "Conditions", "Lines", the `return` lines. Carried by: Chronicle and unwrap. Checked by: scenario at 3, 14 and 60 days in one stretch an act.
- **EN26. The same version never opens two such visits running.** Serves: W "Rules every act keeps (Phase 2)", `return.1` and its `sets`. Carried by: Chronicle and unwrap. Checked by: scenario, two equal absences.

## 5. Questions

- **EN27. A question stays on screen while its `when` holds, and another question opening never takes it off.** If the `when` stops, it goes unanswered and its day for `left` starts again. Serves: F "Offers". Carried by: Offers and quests. Checked by: scenario, a `when` that reads `open:`.
- **EN28. A question is left when its card was seen, a day has passed, and the player goes past it again.** A `soon` one is left at the next visit, and one with no `left` never is. The visit somebody is `just_back` on never leaves an ordinary question. Serves: F "Offers", GA2. Carried by: Offers and quests. Checked by: scenario for each, with and without ten days away.
- **EN29. The save keeps yes, no and left apart.** Serves: GA6, GB8, `plays_no`. Carried by: Offers and quests. Checked by: static, every outcome has a reaction.
- **EN30. An answer can be changed to what `change` lists for as long as its `until` holds, at the change's own cost.** What was spent stays spent. Serves: F "Offers", GB12. Carried by: Offers and quests. Checked by: scenario, change and change back.
- **EN31. A question with `again` is asked once more, and leaving the second asking changes nothing.** Serves: F "Offers", `o_guard_food`, `o_tell`. Carried by: Offers and quests. Checked by: scenario, asked again and left.
- **EN32. An answer that can't be picked is grey with its line, or absent where no `grey` line holds.** The game greys one the player can't pay for and says what is short. Serves: F "Offers". Carried by: Offers and quests. Checked by: scenario, a cost one over the store.
- **EN33. A cost is taken once, when the answer is given, by the first case that holds, and an answer can give things.** Serves: F "Offers", `o_sun`, `o_bag`. Carried by: Offers and quests. Checked by: static, every list of costs ends in `always`.
- **EN34. A later stretch's `closes` shuts older questions, changes, cards and daily talk while its `when` holds.** Whoever is out on a closed card finishes it. Serves: F "Offers", v-4 to after-the-ending. Carried by: Offers and quests, Cards, Story. Checked by: scenario, somebody out as the card closes.

## 6. Cards and jobs

- **EN35. An open build holds its own pile, and a store's cap counts only what is spare.** The card shows what each stage takes. Serves: F "Cards", W "Rules every act keeps (Phase 2)". Carried by: Cards, Stores and caps. Checked by: scenario, a pile larger than the cap.
- **EN36. Fractions of a stage's inputs add up to the whole amount.** Serves: ii-4 gap 3. Carried by: Cards. Checked by: static sum.
- **EN37. A stage with `needs` doesn't start until its condition holds, and the card says so.** Serves: F "Cards", `lift`, `forge_plan`. Carried by: Cards. Checked by: scenario.
- **EN38. An unlimited card repeats until the player takes its people off, with its `brings` and `marks` each time.** Serves: F "Cards", "Cards", `stream_bed`, `rim_carts`. Carried by: Cards, Mixes. Checked by: scenario, three trips and a stop.
- **EN39. A card's settings can be moved on any visit.** If the chosen value is taken away, the setting falls to one that is allowed and the card says so. Serves: F "Cards", `deep_walk`, `causeway_works`. Carried by: Cards. Checked by: scenario, a value withdrawn.
- **EN40. A finished card's `marks` read who went and what was set.** Serves: F "Cards", `walk_2`. Carried by: Cards. Checked by: scenario, two parties.
- **EN41. One person has one job at a time, and a card says who is busy and where.** Somebody a setting names counts as on it. Serves: F "Cards". Carried by: People, Lanes. Checked by: scenario, one person asked for twice.
- **EN42. A party has its least, its places and those left out just now, and a job short of its least waits.** Serves: F "Cards", ii-2 gap 13, v-2 gap 46. Carried by: Expeditions. Checked by: scenario, one too few.
- **EN43. A job with `waits`, or with outcomes, stays put until the player sends somebody, unless its text says that somebody goes anyway. Any other sends its `if_empty` people.** A job under way isn't closed when its `when` stops holding, unless an answer turns it into another. Serves: F "Cards". Carried by: Expeditions. Checked by: scenario for each.
- **EN44. A standing order can fill a one-place job, and a job it can't fill says why.** Serves: `card_orders.1002`, `screen_after.order`, iii-4 gap 5. Carried by: Standing orders and the queue. Checked by: scenario, an order nobody fits.
- **EN45. A hurt keeps somebody off their feet, then off named work, for the days on its card.** Hurts heal while the player is away, but the last day in bed waits for a visit. Serves: `r_caught_martin`, `r_oliver_days`, W "Rules every act keeps (Phase 2)", iii-4 gap 40, iv-6 gap 61. Carried by: People. Checked by: scenario, a hurt due to end during an absence.
- **EN46. A walk takes its real time, and its people are out for all of it.** Serves: iv-7 gap 30, v-1 gap 1, v-5 gap 71. Carried by: Expeditions. Checked by: scenario, a day-and-a-half walk read each half day.

## 7. Odds and danger

- **EN47. Outcomes are rolled once, when the last stage is done, among those that can happen to the party that went.** Serves: F "Cards". Carried by: Expeditions, Chance. Checked by: static, one outcome is always possible.
- **EN48. (plan) Odds are shown before anyone is sent, for each party that could go, and the roll uses the same figures.** Until `odds_known` holds, the card says nobody knows. Serves: F "Cards", `hunt_wolf`. Carried by: Expeditions. Checked by: static, one function gives both.
- **EN49. Closing and opening the game can't change a roll.** Serves: S21. Carried by: Chance. Checked by: scenario, the same save finished twice.
- **EN50. A hunt ruled to be tried every night can be tried again after it fails, and each try rolls.** Serves: ii-6 gap 1, `cat_hunt_1`, `hunt_rut`. Carried by: Cards. Checked by: scenario, a failure and a retry.
- **EN51. Work goes on while the game is closed, but nothing that asks, hurts, kills, lapses or spoils finishes.** It stops one step short. A danger's clock starts once the player has seen its card, and what would end the danger waits too. Serves: GA1, W "Rules every act keeps (Phase 2)", v-4 gap 23. Carried by: Engine core. Checked by: scenario, the post on its last night of fuel and thirty days away.

## 8. Mixes, stores and skills

- **EN52. The town's hands come from its people, their hurts and who is out, never from `hands_per_visit`.** That number is the reader's stand-in. Serves: `numbers/units.md` section 2, S14. Carried by: People, Mixes. Checked by: static, nothing reads the field.
- **EN53. Shares of a person's time sum to at most the whole, and every claim on the player's day is in one bar that shows what fails first.** A claim that fails sets `bar_full`. Serves: `r_stones`, `r_working`, iii-3 gaps 28 and 35, ARC "1. The arc in one page". Carried by: Mixes. Checked by: scenario, claims just over the whole.
- **EN54. The mix editor shows when each open goal lands at this mix and which store holds it back.** Facts only. Serves: S3, `card_ready_in`, `card_waiting_for`. Carried by: Forecast. Checked by: scenario, the time shown is the time it lands.
- **EN55. A full store loses only what is spare, and says how many hands are making what won't fit.** Serves: GA8, W "Rules every act keeps (Phase 2)", `r_post_room`. Carried by: Stores and caps. Checked by: scenario, one store past its cap.
- **EN56. An empty store shuts its place the way the sheet says, and nobody dies of it.** An empty pot calls crews off their jobs until there are thin bowls. Serves: GA10, `no_meal`, `wood_out`, `charwood_out`. Carried by: Stores and caps. Checked by: scenario for the pot and for dry wood.
- **EN57. Things that draw on one store share it equally unless the player changes that on the store's page.** Serves: `screen.1902`. Carried by: Stores and caps. Checked by: scenario, three uses and one change.
- **EN58. A held working gives a set amount along an order the player sets.** A lamp that a working feeds burns none of the town's oil. Each thing takes its whole need, or its lesser one if the whole can't be met, and one that can't have even its lesser need gets nothing, while what is left runs on to the things below it. A new order takes effect at the next light. Serves: SYS "Systems worth adding (S17)", the `r_need_*`, `r_join_*` and `r_feed_*` rates, `screen.order_set`. Carried by: new, because no row has one source feeding an ordered chain. Checked by: scenario, the worked sums in the iii-6 and iii-7 gaps.
- **EN59. One table of needs gives every text about a working.** Serves: iii-6 gap 23, iii-7 gap 32, `card_third_last`. Carried by: the system of EN58. Checked by: scenario, the sheets' examples against the game's text.
- **EN60. A skill rises to the top its story allows, and experience past it isn't kept.** The story point lifts a top whether or not a path pick was made. Serves: S6, GA7, the `r_*_top` rates, `screen_crafting`. Carried by: Pacing curve, Unlocks. Checked by: static, each skill's tops in story order.
- **EN61. A lesson goes to the one person the answer names, and nobody else gets practice from that card meanwhile.** Serves: S6a, `practice_combat`, `practice_davy`, `o_build`. Carried by: Cards, People. Checked by: scenario, one answer.
- **EN62. The head start after a long absence comes from a practice card the player chose, into a store with a cap, paid as a faster rate when the next part opens.** Being away never beats playing. Serves: S6, #949. Carried by: Cards, Stores and caps. Checked by: scenario, one mix for thirty days with one visit and with many, equal in stores and levels.
- **EN81. A person with a share of their own, and nothing in it that can run, works the town's cards until something of theirs can run again.** Serves: i-1's own rows (`i-1/screen.jsonl`, `martins_row`), #939. Carried by: Mixes, People. Checked by: scenario, one person whose only card is shut.

## 9. Seasons and raids

- **EN63. Until the ending the story turns the seasons.** A sign starts a count. The season turns when the count ends or the first scene that needs it is ready, but only after the old season's marked scenes have played and the player has had a visit on the last day. Serves: W "Rules every act keeps (Phase 2)", F "States", `ulric_sign`. Carried by: Clock, Story. Checked by: scenario, a count that runs out while the player is away.
- **EN64. Works, guards and raids are paid at the turn, on the season's tenth day, and every seven days after, only for weeks the player visited.** A standing rule says what is paid, and a payment can set a state, as a ward laid again must. Serves: W "Rules every act keeps (Phase 2)", `screen.1901`, iii-9 gap 57, iii-1 gap 5. Carried by: Standing orders and the queue. Checked by: scenario, a sixteen-day season with visits and without.
- **EN65. A card that a season brings comes back each time that season does.** Serves: iii-8 gap 15 (ruled), iii-9 gap 15, `retie_runs`, `shoe_piles`. Carried by: Cards. Checked by: scenario, the second return.
- **EN66. After the ending a season lasts seven days, and an absence turns it once and then holds.** The turns go on past the last the sheets name. Serves: GB6, `screen_after.season`, after-the-ending gaps 1 and 3 (ruled). Carried by: Clock. Checked by: scenario, sixty days away gives one turn.
- **EN67. Each raid goes where the raiders would get away with most, and a guarded place turns one away for good that season.** The line shows where the next would go and what would be lost, never the worth. Serves: SYS "Systems worth adding (S17)", `r_worth_*`, `r_raid_takes`, `card_line.1101`. Carried by: Combat. Checked by: scenario, a table of places and guards.
- **EN68. A raid is told once, when somebody next looks in, by the latest stretch's `raid` line that holds.** What it took comes off the stores or the cart. Serves: F "Lines", `raid_took`, `cart_lost`, iii-5 gap 30. Carried by: Combat, Story. Checked by: scenario, one raid in two days away.
- **EN69. No raid comes in a week the player didn't look in.** Serves: GA1, W "Rules every act keeps (Phase 2)", `r_raid_nights`. Carried by: Combat, Clock. Checked by: scenario, three weeks away in a Drift.
- **EN70. A place's bar counts the loads that set out for it in the last seven days, less those a raid took, and is read at a turn or at the lighting.** Serves: GB5, v-5 gap 7, `screen.v5.rim_bars`, `rim_carts`. Carried by: Stores and caps, with a seven-day window added. Checked by: scenario, loads one, six and eight days old.

## 10. What is said

- **EN71. Lines with the same `in` and `seq` are versions of one line, and the first that holds plays.** Serves: F "Lines". Carried by: Story. Checked by: static, the last is `always` or silent.
- **EN72. A visit has at most two chatter lines and one nag, and each plays once in a game.** Chatter takes the latest stretch first and stops when the next act opens. Journal pages and screen notes play once, when they become true. Serves: F "Lines". Carried by: Story, Living world. Checked by: scenario, more ready than fit.
- **EN73. (plan) A blank shows the run's own number, and a sheet's example never reaches a player.** Most examples name a rate and need only a reference to it. Only the game can fill the rest: days away or left, what a store holds or is short of, how many people eat, when a stage lands, the odds of one party, and sums from the table of needs. Serves: F "Lines", `return_v1_1.v5`, `goal.701.3`, `card_ready_in`, `card_boar_wait`. Carried by: Story, Forecast. Checked by: static, every `from` has a named source.
- **EN74. (plan) A price in a line is read from the cost that will be charged, even before its `when` holds.** Numbers in speech and the journal come out as words. Serves: F "Lines". Carried by: Story. Checked by: scenario, a changed cost changes the line.
- **EN80. A journal page keeps the words and numbers it was written with.** The reader works them out again each time it prints the journal, and an old page then shows today's number or none. Serves: `journal.3172`, F "Lines". Carried by: Story, Saves. Checked by: scenario, a page with a count, read again once the count has changed.

## 11. Never stuck, never lost, quick to open

- **EN75. (plan) From every state a player can reach, something they can do moves the story on, and the goal line names it.** Where a step waits on something optional, there is a second way. Serves: GA3, GA5, W "Rules every act keeps (Phase 2)", `goal`. Carried by: Triggers. Checked by: static, every condition a stretch's `ends` leans on can be set by something in the sheets, and the last goal version always holds.
- **EN76. (plan) A save made in the new game loads in every later version with everything it recorded.** Serves: the plan. Carried by: Saves. Checked by: scenario, one saved file from each release, compared field by field.
- **EN77. (plan) A released id is never reused or renamed.** Story added later doesn't pour old scenes onto a player who has passed that stretch. Serves: #949 step 25. Carried by: Saves, Catalogue. Checked by: static, every released id is still there or reserved.
- **EN78. (plan) Two pages or devices on one save can't undo each other's actions.** Serves: the plan. Carried by: Saves. Checked by: scenario, two pages answering in turn.
- **EN79. (plan) The game opens within a few seconds after any absence.** Catching up costs by what happened, not by the time that passed. Returns after a day took 70 to 169 seconds in the old game (#949). It holds even when stores run dry again and again and rules keep switching the running mix (#875). Serves: #949, Engine. Carried by: Engine core. Checked by: scenario, a late save and sixty days away, timed.

## 12. What `play` does that the game must not

- It finishes jobs by the next visit, so no scene ever waits for somebody who is out (EN19, EN46).
- It lets one person hold two jobs, and finishes a job with nobody sent (EN41, EN42).
- It plays older scenes under a hush (EN12), and never plays a raid line (EN68).
- It sets `odd` states by dice in `check`, never in `play` (EN13), and reads no rate (EN3, EN73).
- It holds no store but stones, so nothing else is ever short (EN32, EN55).
- It puts up one stage a visit however long the player was away (EN20), and takes sixty days as eight turns (EN66).
- It tells an outcome before its scene (EN22), and tells what was left before the coming-home scene (EN24).
- It leaves every setting at its start (EN39), and doesn't wait for a `tap`, which is the screen's requirement.

The format also allows outcomes on an unlimited card, which no sheet uses.

## 13. What the sheets left open, and the ruling

1. **When does a visit begin?** A page can stay open all day. *Ruled:* on opening the game, on coming back to the page after an hour, or on the first action after dawn. The hour is a starting size. The shortest gap the paper plan uses is three hours (`numbers/units.md`, section 4).
2. **Where is dawn on a real clock, and does `days:` count dawns or full days?** The reader counts full days, so somebody who comes at eight one evening and seven the next finds that no day has passed. *Ruled:* one dawn a day, at an hour fixed from the player's time zone, and `days:`, `visited:`, `light` and the day before `left` all count dawns. Some scenes then come half a day sooner than in `play`.
3. **What plays during a long sitting?** *Ruled:* a scene a finished card brings plays when the card finishes. Waiting scenes keep to the visit's three.
4. **How many scenes follow a return?** GA12 and the format say one. The reader plays one waiting scene and every scene a finished card brought. *Ruled:* one in all, a card's first, with `at_once` scenes on top. The reader is the one that is wrong.
5. **Who writes the fields EN3, EN5 and EN23 ask for?** *Ruled:* the design session. They are in the sheets now.
6. **Who does a card whose `who` is a phrase?** Many say "anyone", "a crew" or "whoever you picked, you or Richard", and EN41 can't check those. *Ruled:* each has named people, or a `crew`.
7. **Is `percent_of_your_day` in a cost paid once or daily?** One answer to `o_fog` costs 17, and `r_hand_share` takes 17 while it stands. *Ruled:* where a rate makes the same claim, the card shows it and charges nothing extra. Where none does, it is that share of one day.
8. **How does a card's work join the mix?** The sheets give hand-hours, `units.md` gives shares, and nothing joins them. *Ruled:* a crew's card is a line in the mix that takes a share until its hours are spent. A party's card takes its people whole.
9. **How fast do levels come, and what does one do?** The sheets lift tops and give no experience. The one effect I found is `r_arcana_sharper`. *Ruled:* a level makes its card a tenth faster, as in `units.md`, and a top is reached at about half the work its stretch asks of the skill (ARC "1. The arc in one page").
10. **How big is the practice store, and what does it pay?** I found no rate that says. *Ruled:* it holds one lesson's 12 hand-hours, and the next part's first three levels come twice as fast. Both are guesses to tune in play.
11. **What are the sizes left null?** Among them are `clay_hearth`, `larder_floor`, `hunt_wolf`, `r_hearth_stew` and `r_first_goods`. *Ruled:* each has a starting size, or `game` and the thing in the game that supplies it. The sheets' check refuses a null.
12. **What are the skills called?** Cards use "gathering", "growing" and "digging", and `spellcraft` where the screen says Arcana. *Ruled:* one list, in `ui-words.jsonl`, and every card's `skill` is on it or is `none`. Arcana and Spellcraft are two skills. There is no Alchemy and no Ranged.
13. **How do the first two days hand over?** The sheets start at the end of day two, and say what stands there in words (`starts_with` in i-1). *Ruled:* `sheets/i-1/handover.jsonl` lists what they leave. The sheets' own gathering rates take over there, and cold, hunger and tiredness end.
14. **What if the stores can't pay when a question is left?** ii-6 gap 26 leaves it to the game. *Ruled:* it takes what is there, and nobody goes into debt.
