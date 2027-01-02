# Mixes and standing orders

The mix, the rules that switch it, and the two layers it runs.

## You and the town: two layers, joint projects

You do one mix at a time and level personal skills (the Melvor/Idle Fantasy feel); the town's people work in
parallel under your standing orders (the town-builder feel). Some resources only the town can make (volume: stone,
timber, labor), some only you can (knowledge, spells, what expeditions bring back). Big things are **joint
projects** needing both: a wizard's tower takes the town's stone and labor, books from its scribes, and your
knowledge of magic. Each is a milestone the nobody and the town achieve together, the theme made mechanical.

## The mix: several actions at once

**In one line: Idle Awakening's mixes and its rules merged into one system, on one kind of card, designed so the best
way to play never means watching** (2026-10-15). From it: lists with shares, an editor with live
before/after totals, saved lists to pick and switch, rules that choose what runs, capped actions that complete, the
mix arriving when juggling by hand starts to hurt (studied in own-play notes kept outside the repo).
Better than it: a card is tapped or mixed alike; an order always runs a mix (one card is a one-card mix); a greyed
mix hands over to the queue or orders; shares and totals are exact, never an opaque "auto"; taught by need, each
system's first use a short lesson on its own controls; completed things in plain view; a full store is answered by a rule the player writes.

From Idle Awakening, whose mixes work well: pick several actions and give each a share of your time; all
their bars fill at the same time at different rates. A live ledger shows what the mix spends and makes as you adjust,
and you tune it, then hit go.
- Available from the start, not a late unlock; the actions you can add grow with your skills, so it is taught a
  piece at a time.
- **One card per kind of work, used both ways** (from Idle Awakening). Tapping a card does it by hand, which
  pauses the mix while the hands are busy; the mix runs the same cards, which show their share and progress. There is
  never a separate control for the same work. **A mix holding a retired or completed card greys out whole**: it
  stops, and the player can only edit or delete it, so a saved mix never quietly starts doing something else (see
  re-tuning below). The stop is the point (it sends the player to the editor), so it is never quiet either: the strip
  says the mix stopped and which card is done, and Edit takes the glow (a cold tester's grey mix ran nothing for the
  rest of her session and she never noticed). Unlike Idle Awakening, a greyed mix falls through to the queue or the
  orders, so the hands go idle only when nothing else is lined up (the 2 AM test). The player's mix holds the cards
  their own hands do; work on a rack or a building is tapped, by hand or by orders, until the town has a mix of its own
  (decided 2026-10-12).
- **The game states facts, never a verdict on the mix.** No "balanced" label: "balanced" means something different to
  each player, and draining a stockpile on purpose is a legitimate play (faster progress now, or a store that has to
  go). Each ledger line shows its rate and, when it falls, how long the stock lasts ("Candles −4/h · 7 h left"); the
  mix header shows how long the whole mix runs as set ("runs 7 h", or "runs indefinitely").
- Shares are percentages and the ledger is exact per hour (Idle Awakening took raw counts, so exact targets sometimes
  needed absurd numbers). A resource line once carried a control for its targets (hold it steady, make it last, let it
  run down). Superseded, 2026-11-09: a target is a rule ("No hold on a line", below).
- It is built goal-first, as a chain: pick what you want ("knowledge"), see what it costs, add what supplies that
  (work for money), then what supplies the new costs (rest or walking for energy). A falling line shows the actions
  that supply it, as cards beneath it (never behind a tap on the line; see "What can be tapped looks tappable").
- **Re-tuning comes from progress, never from drift.** A mix's rates never change by themselves (no input costs
  creeping up with level), so a saved mix keeps doing exactly what it did. New actions, tools and materials do
  replace old ones at unlocks, so the best mix changes every so often and re-fiddling your blocks is part of play
  (Idle Awakening makes it necessary, which is good, but too often). A saved mix with a better option
  available is never marked (that would be a verdict); the editors' goal-time rows show what a change does once the
  player opens one. **A re-tune is never necessary:**
  nothing the game does lowers a mix. What the player chooses (an upgrade bought, a tool made) or
  what the game brings (a season, an ask) may make one worth making, so tweaking a mix pays off a
  decision, never upkeep the game imposes; it counts as the decisions kind of effort, not the taps kind. Mixes and
  rules should be worth coming back to more than basically never (`design/worth-a-change.md`). **Give the player the
  tools, not a button**: after the guided first mix, second mix and first rule, no offer builds a mix or a
  rule: a quiet dot marks the card, chip or line one could answer.
- **Mixes are building blocks:** named and saved ("Study", "Stockpile wood", "Recover"). Standing orders switch
  between saved mixes ("when knowledge is capped, run Stockpile wood") while the order's condition holds; the
  player's own mix comes back after. So orders and mixes are one system: a default mix everything falls back to,
  and mixes that run when something happens, in priority order.
- **A mix is what the hands do; a rule is what waits on something happening.** A side lane's rule (drying) is a
  single task, not a mix. Superseded for people, 2026-11-10: the first helper joins the camp's mix when the first
  other person does, her always task becoming her whole share, and her time splits as theirs does from then on. Her
  single task was a leftover from before mixes existed, its intent drifted over time. A lane that is not a person (drying, a cure) still runs one task.
- **Blocks nest:** a saved mix can contain other saved mixes ("Recover" dropped into "Study" with one share).
- Running dry never stalls the mix: a dry card's share goes to the rest of the mix until its store refills (the dry
  store's handover). Nothing answers the dry store for the player; a rule the player writes can ("if food runs low,
  more foraging"), and so can a maker of the store in the same mix, which takes the dry card's share and refills it.
  The ledger shows the line as starved until something does; a refill the dry card would drain again on resuming
  does not count (#941). The first time a mix card stops on a store a card in play
  could refill, the line gets the hint dot and a lesson walks adding that maker to the mix.
- **A rule that cannot let go says so, and nothing more.** "Under 6 wattle, until 15 -> Weave wattle" with damp wood
  gone never reaches 15 and holds the hands. The game does not release it, change the defaults or block Save
  (choice-not-protection.md): the rule's row states the fact ("can't reach 15: out of damp wood"), and the editor
  states beside Save, before it is written, that nothing in the mix makes a store the mix consumes. Server decision
  (contract/goals/dry-rules.txt, "Dry rules"); the client words it.
- **No hold on a line**. The Hold, which kept a store at a level by slowing one card of the mix, is
  gone, from the engine to the page. It was left over from protecting players who don't want to play the game
  ("Choice, not protection", `design/choice-not-protection.md`): mixes and rules cover everything met so far,
  for a player paying a little attention. A card that drains its input hands its share to the rest of the mix (the dry
  store's handover), and a reserve kept for a second consumer is a rule the player writes. No player had saved a mix
  with one.
- **Hitting a cap is a rule for the player to write, and the game teaches it.** Idle Awakening's knowledge maxed in
  seconds, so pausing to swap by hand was optimal and the game turned active. Here a rule switches instantly
  ("when it's full, move to the next thing"), and better rules are faster. A new save starts with no cap rule: the first full store the hands fill gets the hint dot and starts the cap rule's lesson, once the player
  has seen a rule of their own come on and let go. The lesson also starts before the loss, when the running mix fills a store
  within `CAP_SOON_S` (`app/client/src/game/hands/caphint.ts`), so it lands while the player can still write the rule; the mix
  editor's store rows say "full now" for a store already at its cap that the edit still feeds, and a return's "Since you left"
  chapter names each store the running mix fed that sat full while away, and for how long. Nothing drops a full store's task:
  the game never decides for the player. The lesson walks the Rules tab's own New rule with nothing filled in.
  A player who skips it loses only the overflow, which the full line states ("full"). The 2 AM test fails any design where swapping by hand beats the
  rules the game has taught. Upkeep the player can answer with a rule
  (a chip's cure, a store that falls) is left to the player, guided by a hint, not installed for them.
- **Orders are the player's to edit and write**: change an order's threshold ("dry wood ≤ 2" to 4), pause or
  remove it, or write a new one from any line and any card ("when wood is low, forage", even if it is odd). It
  arrives as its own taught step, after the first pre-filled orders have been set and seen working, never alongside
  them; until then orders come only from the order cards.
- **A rule's levels can be a share of full or an exact number**, so a rule keeps meaning the same thing as its
  store's maximum grows (owner: keeping the numbers up as maximums grow is tiring). A share reads as a word in the
  rule: empty, a quarter, half, three quarters or full, or a percentage in five-point steps; an exact number stays for
  a rule that needs exactly 12. A new rule starts with shares, a rule already written keeps its numbers until either
  level is switched, and a goal stint can also run until a store is half, three quarters or full. The engine reads a
  share against the cap at that moment (`engine/design/`, "SHARE LEVELS"). The editor builds only a rule that
  starts and stops at least one whole item apart (`valid` in `app/client/src/game/condition/storerule.ts`), so on a small store a
  share can sit no nearer full than that allows: "down to 95%, until full" works on 54 roots but stops at 90% on 18 wood.
  Kept as it is, with nothing on screen saying why (owner, 2026-11-16: "we can leave it as is"): a rule one item from
  full would restart on every item.
- **A rule can carry guards and fallbacks, and has no "or"** (owner: rules are dumb, but with combinations they could
  be way smarter). Up to three guards pause a rule while any of them holds ("13 or more catch, until under 1, unless
  smoked is full"): the main condition keeps its "until", and the rule picks up where it left off when the last guard
  lets go. Up to two fallbacks follow what it does ("Smoke the catch, or else Smoke roots"): it does the first it can
  start, all on one lane or one layer. "Or" between conditions is two rules with the same action, so every rule stays
  one sentence with no precedence to work out. Both sit behind `More options`, open from the first rule and never
  unlocked by progress. Semantics, the saved shape and the contract: `docs/design/rule-guards.md`.
- **The editors open simple; the full editor is one deliberate tap away** (after playing day one:
  poking around found the editors, and they were a bit much). A new rule opens on what it does and, once
  that is chosen, what that answers: a chip such as hungry, or a rising one such as ash-laden on a store the task takes, or the stores the task is about, first what it makes,
  then what it takes, then one step out, read off the cards' own inputs and outputs and never off words in their
  names (owner: the store a task takes belongs there too). So a rule like "cook roots when hungry" takes two taps,
  and it reads as one sentence with its levels showing, each part a choice in place (owner: the levels should not
  hide behind More options). `More options` keeps the uncommon: every mix, chip and store, an exact number, and the
  rate. Every list of cards a rule editor offers (Do, Or else, the quick add's action) goes under the Tasks page's
  sections, alphabetically by shown name within each, with the mixes last under their own heading (owner: too many
  cards to sift through unordered). A rule being changed can be copied in one tap, which is how a rule comes on at either of two conditions:
  two rules doing the same thing. The full editor keeps all its power, since it is what makes rules handy later; only its first view shrinks.
  The mix editor likewise shows only what an edit changes. Each is first met through a lesson on its real controls
  at the moment it matters, the mix before rules, skippable and never repeated (after the galaxy.click
  reviewer's mix ran nothing for fifty minutes: `docs/design/opening-screen/lessons.md`, "Lessons"); beyond the first rule,
  discovery stays the way in.
- **The Rules page switches between Mine and Camp** (owner, 2026-11-15): once a second person has hands, a switch at the top of the
  list shows one side at a time, the player's own rules or everyone else's, with the same editor and controls; the camp's
  rules are as first-class as the player's. A rule's side is the lane its action runs on (a task on a person's lane),
  never its wording; a new rule offers its side's tasks, a person's by name on Camp. The
  side is kept per device and follows a rule the player adds or opens (`app/client/src/game/rules/ruleside.ts`).
- **Lessons are kept per save, and a player who knows the game can turn them off**. A new game
  teaches everything again from each lesson's own moment, whatever another game kept; one account-wide setting, on by
  default, turns every lesson and the hints only a lesson gives off, and back on from where each game stands.
- **Saving a mix never changes which mix runs** (a new mix took over, and getting back to Main took working
  out). Running a mix is its own tap, in the Mixes list, which says which one runs and offers `Run` on the rest. It is
  the hands' version of "a saved mix never quietly starts doing something else".
- **The hands strip's bar always shows what the hands are actually doing** (owner: Rest sat at "1s remaining" for minutes while
  a planned build held the hands, findable only by scrolling to its card). While a tap holds the hands, whoever started
  it, the bar is that card alone with its time left and a small "then {mix}" names what the hands go back to; a rule's
  or a goal stint's mix is the bar while it runs, with where it lets go and "then {mix}". When the holder lets go, the
  mix returns. Nothing says "paused because…", on a card or the strip: the bar already shows what runs
  (`docs/design/opening-screen/hands-strip.md`, "The hands strip").
- One mechanism for both layers: your mix runs your day, the town's mix runs its buildings and people.
- **A person's mix is the simple version of yours, on purpose** (owner, 2026-11-17: "Multiple people is complicated
  enough"). Each person has one split in the one town mix: no saved mixes of their own, and no rule switches it when a
  store reaches a level. A rule made for the hands applies to people only where it keeps them working and the screen
  true; a person is never left idle because of a hands-only rule. A person's one-off is tapped as yours is (owner,
  2026-11-17: "what's the point of 1/3 if, when I tap it, it's going to go to completion regardless?"): each tap is
  one completion, no rule is made, and while it holds them their bar is that card with "then {their split}".
- **A big town will not be tuned person by person** (owner, 2026-11-17). A few people keep their own split (the marked
  four to five: the first four keep theirs, the owner's call) and the rest run one split per type of work, a group: a
  pooled lane holding the cards its members can do, each share a part of each free member's time, so a member added
  raises the output with no retuning. Who keeps their own split is an authored mark per person that the story sets and
  clears, never arrival order or a headcount. The player sees their own mix, a page per marked person and a page per
  group; the town mix stays the engine's container and is never a thing named on screen. A group page shows one share
  bar and the crew size as the multiplier beside it; a group of one draws as that person; a big group shows a count with
  its members a tap away (`docs/design/opening-screen/town-and-book.md`, "The Town view"). Rejected: job tags on per-person cards
  (content authors a card per person per job, the chore again); a mix per group (a running mix and always rule each, which
  the town mix already declined per person); the mark as an unlock (unlocks only grow); per-member exceptions inside a
  group (a person who cannot do a general job belongs to a group without it); whole-camp switching between town mixes
  (#63, closed).

## Automation is designed, not clicked

The Farmer Was Replaced and scripting past Clicker Heroes' anti-macro bits both hit. On a phone that means rules
built by tapping: standing orders, a priority list of "when X, do Y" lines (FF12 gambit-style); a smarter list is
a faster route.

- **"Once a task is done n times" is offered only for a task with a cap** (owner, 2026-11-17). A task with no cap counts
  a completion for every share of work it gets, so such a rule is soon true and stays true; it read as a rule that
  waits for an end that never comes. "While a task is running" is the rule for a task that repeats.

**One pot on the fire.** Where several cards make one kind of thing (the pot's stews), each kind does something of its own, and only one kind's
effect applies at a time (owner, 2026-11-24: "what's the point of different stew if they're all stew, in the end?").

- The camp eats from the one kind on the fire, which the player picks and can switch at any time. The other kinds keep
  as a buffer to switch into; their effects never stack, so stocking every kind is a buffer, not a bonus to everything.
- When the kind on runs out there is no bonus until more of it is made, however the player makes it. The game never
  cooks on its own and never switches kinds by itself (owner: "Cooking more would mean guessing what the player
  wants"). Keeping a stocked kind on needs no tap: the pot's choice is a rule, so it holds at 2 AM.
- Choosing by rule is there from the moment there is a choice: "when X, put Y on" is an ordinary rule on the pot, and
  a fallback ("or else") switches when the kind on runs out. The first time the pot has a second kind, a lesson walks
  switching it and writing a rule for it, once.
- No clutter: kinds of one card are one card with a kind picker on the Tasks page, and kinds of one store are one
  ledger row that opens on a tap. Each kind is still its own card to tap, mix, queue and rule.
- Shape: the pot is a station, a ruled lane that is not a person, so it runs one task, which its rules set ("A lane that
  is not a person still runs one task", above). Each kind's card on it holds that kind's effect while it runs, and its
  cost is the camp's eating, a portion an hour for each mouth. Rejected: an eater per person per kind (a card per person
  per kind, and nothing switches a standing action off); stacking effects with upkeep as the trade-off (the owner chose
  one at a time); switching to another stocked kind by itself (guessing what the player wants).

## Cards, mixes, lanes, orders and modifiers, as built

How these engine parts behave today, moved from their rows in `systems.md`.

Cards: one card per kind of work, tapped by hand or run in the mix (gathering, making, studying, resting, one-off story
steps, building stages, recipes). A one-off is a card with a cap; at its cap it moves to Completed, and the story can
raise the cap. Standing actions (a fire burning) are not cards. Semantics: `engine/design/`, "CARDS".

Mixes: one mechanism for both layers, the player's time (hands) and the town's. A mix is a hands mix or a town mix by
the lanes its cards sit on (`engine.orders.plan.mix_layer`); a town mix's share is a part of one person's time, the person
being the lane its card is on, each person's shares summing to at most 100%, and the running one is set by the town's
always rule, a SwitchMix order, never the player's switch (`app/ashfall_app/engine/mixes/mixruns.py`; `engine/design/`,
"THE TOWN'S MIX"). A mix holding a completed card greys whole and falls through to the queue or the orders. A card
paused on a dry store gives its share to the rest of its mix on its lane until its pause lifts (a store a maker refills
at its hourly resume, a spent one, which nothing in play can make again, when an outcome refills it), each gain named
in `explain()` and shown on the page as the split that runs now: derived at the instant, never saved
(`app/ashfall_app/engine/mixes/spent.py`; `engine/design/`, "SPENT"). A card on an empty pool nothing will refill
(a store content marks `one_time`) moves to Completed but is never retired, so a mix holding it runs on without it
(`engine/design/`, "ONE-TIME POOLS"). Buildings running cards remain planned: pooled
work is a known gap. A rule whose taps a dry Pause refuses says so (`View.order_blocked`: paused, or spent when nothing
makes the store, with the store and the level the pause lifts at); the rule stays on and fires nothing until then.

Standing orders and the queue: an order's mix is a pushdown of one over the player's, read per layer (a town mix's
order never moves the hands' running mix), and a tap yields the mix. Evaluation applies every verb that can
act at an instant, not only the first, so no lane idles on a ready order (`engine/design/`, "Evaluation applies
every verb"). A story outcome installs a ruled lane's always rule as an ordinary order, and an answer can queue a hands
one-off as a When ready entry (`engine/design/`, "Installed rule", "Queued one-off";
`app/ashfall_app/engine/orders/installs.py`); a new save has neither, and nothing installs a rule that watches a store.
Content order cards are never built for the player: they feed the first rule's lesson and the hint dots. Where each
order stands (on, waiting, outranked, passed over, behind Next) is served on the View as order_states (`engine.orders.plan.order_states`),
and the Rules tab says why a rule is off under it (`app/client/src/ui/rules/rulewhy.ts`). The page queues one run of a card
(held until its count is one past the runs planned before it), and a mix until a goal row lands (a goal
stint: a queued switch runs over the player's mix until it pops, `engine/design/`, "Queue mix";
`app/client/src/ui/next/stint.ts`), and lists the queue as Next in the Rules tab (`app/client/src/game/mixes/queue.ts`).
Next is a row among the hands' rules, moved like one (owner: not taking the next planned thing when it is ready feels
off, but Plan should not jump every rule: a rule that cures tiredness still comes first). Rules above it outrank a ready
entry; rules under it wait while one has the hands and pick up again after it pops. A ready entry takes the hands when
the task under way ends, never mid-task, and a head that cannot act holds nothing, so the rules under Next run while it
waits (the entries behind it still wait inside the queue). Where the row sits is the player's alone (`Order.below_next`,
`engine/design/`, "NEXT'S ROW"), never read off a rule's card or wording; every save starts with it at the bottom,
which is the queue as it always was, and the why-line names Next when it is what outranks a rule.
The new game has the row too (SC75), with the same order. A project that waits for a store stands in Next, the rule that
gathers for it stands under, and the project has the hands again after the round in hand. Its save has how many rules
stand under the row in a tally (`app/ashfall_app/game/save.py`) and not in a field of the day, since the image before
refuses a field it doesn't know. Without that tally the row is under every rule.
One queue, two ways in (owner: planning what to build next is where Plan is most useful): Next's Plan adds
either kind of entry, cards first. It lists every card the queue takes, picked through the card's own path: steps and
work done again and again, ready now ones included (a build planned while the hands are busy runs after the task under
way), and a card a lane runs now. Each pick is one run of the card, counted after the runs already planned: the tap
under way and its earlier entries, so a running card's adds one more run after that tap (owner: "I start a thing, then
go 'oh I should add this to the plan so I don't have to tap as much'"). More runs are more picks, and the queue's order
says what happens in between; Next draws runs of one card one after another as one row, "once" or ×N, whose Remove and
≡ act on one entry. Each entry is checked when its turn comes, never when it is queued: one that cannot run then waits,
and one whose card reached its cap leaves the queue at that instant (`engine/design/`, "Greyed mix"). Plan offers a
capped card only while one more run fits under its cap. Not a card on a ruled lane (the queue is the hands' plan, and
the server refuses it). Then the steps it would take but for what they wait on, off, each saying what in its card's
face words, then the mixes. A card's When ready stays as
a shortcut into the same queue, offered where a tap cannot do the job: on a step not ready yet, or ready while its lane
runs another tap. While a staged card a tap started is running, its face offers Until done in When ready's place
(owner, #464: the moment to decide is right after the first tap). It sends the plan the card would have had were it
planned before the tap, its work kept: on a lane the queue takes, the entry tapping it to its cap (at Next's front, or
a running When ready entry held on to the cap); on a person's lane, an always rule tapping it where a new lane rule
goes, passed over at the cap (`app/ashfall_app/api/contract/goals/until-done.txt`, "UNTIL DONE"). When ready's own default still
never holds a staged card to its cap (the engine design's REJECTED list).

Modifiers: buildings, tools, spells, prestige, seasons, injuries and supply are all modifiers, and a cap only rises.
Planned for combat: a side's and a threat's strength are targets too, a threat's raised only by its region's schedule
triggers, and a fight's odds join the effective stack while it runs (`engine/design/`, "FIGHTS"). A card's
`while_running` entries on a side join the stack while it runs, at its share of its lane's time
(`app/ashfall_app/engine/modifiers/heldentries.py`, "ENTRIES HELD WHILE A CARD RUNS"): derived from the lanes and running mixes
wherever the stack is read, never stored.

Lanes: tapping trades mix time one for one, so attention earns nothing. Tapping a card unready is a failed tap: no
time, nothing changed, its line at once (known at the tap, never chance). A glowing step not yet done cuts in on a
hands task the queue or a rule holds (a stage an order names too, its latch having fallen as the stage drank the
store), which takes it up again once the step lands, and a player's tap of a cure for a chip shown now cuts in on any
hands task but a cure, the task going to the queue's front if nothing else would take it up (`engine/design/`,
"CUT-IN", "CURE CUT-IN", "ORDER CARD ON A STAGED BUILD"; `app/ashfall_app/engine/orders/decisions.py`,
`app/ashfall_app/engine/cards/cure_reading.py`). Other lanes (a drying rack, later buildings) never touch the player's time.
A ruled lane's person is in the town mix once they have joined, and a tap on that lane (a rule's) takes the whole of
the person while their shares yield, as a hands tap yields the hands' mix. A townsperson who works is a ruled lane: the
player's rules set its task (a single task, never a mix), the player never taps it, its rules' order is its priority,
and the view names the rule whose task it runs (`engine/design/`, "Ruled lane", "Lane order", "THE TOWN'S MIX";
`app/ashfall_app/engine/orders/plan.py`). A lane whose rules would start the same card again at each completion runs it as a
rate, as a mix runs its cards, and lands only when its task changes (`engine/design/`, "REPEATING TAPS";
`app/ashfall_app/engine/orders/retap.py`).
