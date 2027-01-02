# Build sheets: the format

A build sheet holds everything the build needs for one stretch of the story: who is there, what happens, what is
offered, what it costs, what is drawn and every word on screen. One folder a stretch, named for it (`i-1/`). Records are
JSONL, one a line, so they can be converted without retyping. Nothing is keyed to a date.
Stretches run by act and number; `the-close` comes after every `v-` stretch, in act five, and `after-the-ending` after it, as an act of its own.

`python tools/reset_sheets/sheets.py check` fails on what the rules below call an error, then sends 400 random players through (fewer where an act says its `visits`) and lists the lines
none of them met. Before that, a few players who always look in after the same gap (1, 3, 7 or 30 days) go through the whole story, and it says where one gets stuck. An act is walked from where the one before it ended, and walked again only when one of them changes.
`play` runs the sheets as a story, one visit at a time. Start from `i-1/`, the worked example.

## The files

| File | One record is | Fields |
|---|---|---|
| `stretch.json` | the stretch | `id`, `opens`, `ends` (conditions), `hands_per_visit` (hand-hours), `limit` (what stops being good enough), `tinker` (what the player would want to adjust), `closes`, `visits`, `drops_waiting`, `second_day` |
| `states.jsonl` | one thing the save remembers | `id`, `kind` (`flag`, `choice`, `count`), `values`, `start`, `about`; `rule` if it is worked out from other states, and `fixed` if it stops being; `waits`, `waits_word`; `odd`, `nightly`, `on_board`, `mark_of`, `ash`; `read_later` (stretch ids) |
| `beats.jsonl` | one scene, in story order | `id`, `when`, `lands`, `light`, `who`, `where`, `picture`, `sets`, `serves`, `at_once`, `says`, `repeats`, `light_only`, `clears`, `bill_from`, `heard`, `leaves_out` |
| `offers.jsonl` | one question to the player | `id`, `when`, `who`, `where`, `told`, `answers`, `left`, `change`, `again`, `pick`, `serves` |
| `play.jsonl` | one card | `id`, `who`, `when`, `stages`, `inputs`, `work_hh`, `skill`, `pays`, `outcomes`, `lands`, `again`, `takes_over`, `heat`, `crosses`, `street`, `hours_out`, `source` |
| `lines.jsonl` | one line of text | `id`, `in`, `seq`, `who`, `when`, `text`, `from`, `fills`, `sets`, `tap`, `struck`, `after_scene`, `mark` |
| `rates.jsonl` | one lasting effect on a rate, a store or somebody's hours | `id`, `when`, `what`, `amount`, `source` |
| `people.jsonl` | one person in one state, the player included | `person`, `when`, `day`, `night`, `job`, `sprite`, `guest` |
| `crews.jsonl` | one crew, each time it changes | `crew`, `when`, `lead`, `members`, `size`, `hold`, `open`, `works`, `source` |
| `abilities.jsonl` | one person's bent for some kinds of work, for the whole game and beside the stretches' folders | `person`, `cant`, `slow`, `good`, `when` |
| `needs.jsonl` | one thing that everybody in town needs, for the whole game and beside the stretches' folders | `id`, `on`, `met_by`, `source` |
| `presses.jsonl` | one sound that a press or a finished job makes, for the whole game and beside the stretches' folders | `on`, `piece`, `asset`, `sound`, `why` |
| `scene.jsonl` | one building, prop or effect | `id`, `at`, `when`, `until`, `day`, `night`, `art`, `small_view` |
| `screen.jsonl` | one change to the screen, or one sound | `id`, `when`, `lines` (ids) or `sound`, `beside`, `page`, `leads`, `why` |
| `pages.jsonl` | one place with a page of its own | `place`, `name`, `opens`, `picture`, `reached`, `became` |
| `pictures.jsonl` | one picture the game draws | `picture`, `name`, `shows`, `size`, `views`, `states`, `ash`, `ash_over`, `seats`, `day_step`, `art` |
| `spots.jsonl` | one spot in a picture | `id`, `picture`, `at`, `for`, `holds`, `row`, `rows`, `day_seats`, `door`, `box`, `closed`, `during`, `instead` |
| `maps.jsonl` | one sheet of the drawn map | `id`, `title`, `when`, `drawn`, `shows`, `marks`, `names`, `ground`, `lamps`, `rim`, `rim_from`, `why` |
| `ui-words.jsonl` | one word or line of the page's own | `id`, `kind`, `text`, `plural`, `unit`, `where`, `serves` |
| `pieces.jsonl` | one piece of art or sound | `id`, `kind`, `shows`, `from`, `pack`, `file`, `box` or `cut`, `parts`, `how`, `credit`, `by` |
| `vocabulary/acts-vocabulary.jsonl` | one value a rate's `acts` may have | `field`, `value`, `what` |
| `bill.jsonl` | one thing paid for each season, beside the stretches' folders | `id`, `price`, `joins`, `leaves`, `seasons`, `pays`, `order`, `unpaid`, `back`, `sets`, `after` |
| `gaps.txt` | what the path leaves open | the question, the proposed answer, and what it touches |

`visits` is how many visits one of `check`'s random players has for the stretch, 30 where it is left out. Give it where that isn't enough to reach `ends`.

The seven from `pages.jsonl` to `acts-vocabulary.jsonl` stand beside the stretches' folders and serve them all; those that only the checks and the compiler read are in `vocabulary/`. They are split as the lines files are when they grow long. `i-1/handover.jsonl` lists what the first two days leave behind.

A long file splits into `lines-1.jsonl`, `lines-2.jsonl` and so on; keep each under 100 KB. They are read in that
order, so versions that have to be looked at before all the others go at the top of the first.

## Conditions

`when`, `until`, `opens` and `ends` share one small language.

| Written | Holds when |
|---|---|
| `always` | always |
| `seen:K1` | that beat has played |
| `waits:K1` | that beat hasn't played and its own `when` holds, so it would play on the next visit it has room on. Never a scene that lands on a card: its `when` can hold for ever |
| `stage:clay_hearth>=2`, `done:clay_hearth` | that many stages are built; all of them are |
| `begun:clay_hearth` | its first stage is paid for and has begun, or somebody has left for it. It still holds between two stages, with nobody on it, and when it is done |
| `open:o_bank` | the question is on screen and unanswered |
| `days:B5>=3` | three days have passed since that beat, card or question. A beat or a question counts from its first time, a card from the last time it was finished |
| `visited:K2>=7` | the player has looked in on seven days since. Use this wherever a week nobody visited doesn't count (GA1). `visited:start` counts from the beginning |
| `sign:ulric_sign>=3` | three days have passed since the scene that read a season's sign, counted no further than the day after the last one the player looked in on before today. So a season never turns before the player has had a visit on the old one's last day (EN63). Use it for a season's count and nothing else: the season's card counts by it |
| `sent:walk=davy`, `party:walk>=3` | Davy went on that job; three or more did. On a card with no stages it is the trip that is out now, and in the card's own marks the one that has just come back |
| `o_stay=room`, `o_stay!=no`, `heap<12`, `no_meal` | a state has that value; a flag is set |
| `away>=3` | this visit comes after three days away |
| `just_back` | this visit comes after three days away and the one before it didn't. A danger that must not meet somebody at the door waits with `!just_back`, never `away<3`: a player who always looks in every three days would never meet it |

Join with `&` and `|`, negate with `!`, group with brackets. A sheet names only records in itself or an earlier sheet.

## States

- A person who matters has one state that says where they are, such as `martin_is`, with values like `town`, `post`,
  `road`, `hurt`, `hollowed`, `dead`. Beats and outcomes set it, and lines read it before that person speaks (GA9).
- Keep the first answer to a question apart from how things stand now, if it can be changed: `o_stay` and `martin_sleeps`.
- `"fixed": <condition>` on a state with a `rule` stops the rule: from the moment the condition first holds, the state keeps the value it had then,
  whatever the rule reads later.
- `"odd": true` is for a state only the real game can set, such as an empty store. Nothing in the sheets sets it. For `check`'s random players
  a flag is on, and a choice has one of its values, after about one visit in ten; a count, like every state in `play`, stays at its `start`.
- `"on_board"` is on the state of everybody whose death is one of the town's. When the state turns `dead`, by whatever sets it, the list of the town's dead gets one row: `named`, or `nameless` where nobody knew the name.
  The marks on Lucy's board are the rows, and the marks with names are the rows with one. No other death adds to it, nor does a mark cut for somebody alive.
- `"mark_of": "<person>"` on a flag says whose lasting mark it is. On a choice of who, `"mark_of": "value"` says it's the mark of whoever it names, and `player` carries none. `r_mark_odds` counts these and no other hurt, on every card with outcomes and a party, except where the card's own odds read the flag.
- `"mark_of": "value"` on a choice says that its value is whose lasting mark it is, and `r_mark_odds` counts that person too. Nobody is counted twice.
- A state has its `start` from the first moment of the game, whichever stretch it is in, and nothing sets it again as that stretch opens. A save from before the state was written gets it as it is loaded.
- `"nightly": {"when", "stones"}` takes that many stones each night while its `when` holds, and the state is whether there were too few. They come out of the store first and the rest out of `heap`. With too few in both together, none are taken.
- `sets` gives a state a value, and `"+1"` adds to a count. `null` leaves a flag or a choice with no value, as it was before anything set it.
- `"hushes": true` is for a state that puts the player where the town's daily talk can't reach them. While it holds, no chatter, nag,
  journal or screen line plays, and the coming-home scene says only `seq` 3. They play later, if they still hold.
  No scene of an earlier stretch plays either. (`play` doesn't enforce this.)
- Where two hurts can overlap, each lays its own person up for its own days, and `crack_down=davy` means that Davy is one of them. The same goes for every state that says who is laid up.
- `season` is a state that only a beat turns, or, after the ending, a card's marks. The beat that reads the sign and the beat that turns it are ordinary beats.
  A scene the turn must wait for is named in the turning beat's `when`.
- After the ending, when the town starts again at `o_go_on`, the clock waits for the player: `days:` counts dawns, but stops on the day of the first turn that nobody has looked in since, and goes on from the next visit.
  A turn comes every seven days of that clock, so an absence brings one at most, however long it was.
  `turn_n`, `turn_step` and `breath_n` are written out as far as the eleventh breath and go on past it the same way, with no end. A rule that names every fourth breath, as `dune_now` does, goes on too.
- `second_day` is for the opening's `stretch.json` alone: the condition from which what is said is of Day 2. All before it is of Day 1, whatever the dawns, and the day of the hand-over is Day 2 as well. Each dawn after that adds one.
- While the close plays, from `fin_rim` to `o_go_on`, the town stands still: no rate, feed, upkeep, hurt, raid or season runs. At `o_go_on` every earlier stretch's scene that is waiting is dropped,
  but not one that lands on a stage of a card still on screen, nor one that such a card `needs`, by name or through a state's rule. One that comes true later still plays.
  The stretch that opens then says so with `"drops_waiting": true`. A dropped scene never plays, even if its `when` ends and holds again. It isn't seen, and `waits:` no longer holds for it.
  Of a scene that `repeats`, only the time that was waiting is dropped, and it plays the next time its `when` comes to hold.

## Beats

- `lands` is `visit` (the next time the player looks in), `light` (the first visit after a night has passed) or
  `card:<id>@<stage>` (that stage was just finished). A `light` scene that nothing but the player's being out kept back on such a visit
  lands on the first visit that finds them at home, if its `when` holds then too. If it doesn't, the scene waits for the next light. A build stops at a stage a beat lands on until the beat has been seen.
  A scene that lands on a stage stays pending from the moment the stage is finished, and plays on the first visit its `when` holds.
- A visit plays every scene its finished cards brought, and up to three that were waiting. A scene that another scene opens
  waits for the next visit, unless it is marked `at_once`. A visit after three days away plays the coming-home scene. If the player is
  `just_back`, it plays one other in all, a finished card's if there is one (GA12). The rest wait, but `at_once` scenes still come on top.
  Somebody who always looks in every few days is only just back the first time, so the story keeps its pace for them.
- A scene's `when` is read again as the scene starts. If an earlier scene of the visit has ended it, the scene doesn't play and none takes its place, but it still waits, and is picked again if its `when` holds again.
  A scene that has started is finished: what is left unread of it is shown at the next visit, before anything new and in the order picked, whatever its `when` says by then. Only the coming-home scene comes before it. What has been read never comes back, even if the word of it was lost on the way: the page sends it again with the next.
- A beat with `"at_once": true` plays on the same visit as the scene that opens it: once the visit's other scenes have played, every such
  beat that can play does, one at a time in file order, looking again after each. It counts towards neither the three nor the one.
- `"light_only": true` is for a `light` scene that is only right as the day begins. Being out never keeps it for later: it plays at a light that finds the player at home, or not at all. So nothing may wait for it or for a state that it sets.
- `"says": "<state>"` gives a scene the lines whose `in` is that state's value as the scene starts, in place of its own id. Every one of
  the state's `values` needs lines, and with no value the scene is silent. No value may be a beat's id, in any sheet.
- `"repeats": true` is for a scene that plays each time its `when` comes to hold, however often it has played. Its `when` must stop holding once it has, unless it lands on a card's stage: then it plays at most once each time that stage is finished.
- `clears` is what a scene starts afresh, so that something can happen again: a list of `{"when", "scene", "states"}`. As the scene starts, before its lines are
  picked, those states are as they were before anything set or `fixed` them, and the scene named counts as played today: `seen:` still holds and `days:` counts from now.
  A question whose own state is cleared is asked again if its `when` holds. `strain_round` in `after-the-ending` is the one that does this.
- A scene waits while somebody who speaks in the version that would play is out on a job. Every scene the player is in waits too, while the player is out on a job. A scene that lands on a card's stage doesn't wait for the people out on that same card. Nor does a scene that a later stage of a card `needs`, by name or through a state's rule, for the people on that card: they stop where they are until it has played, so it has to be true there. (`sheets.py play` finishes every job by the next visit, so it never meets this.)
- `waits_for` is a list of people in the beat's `who`. The scene waits while any of them is out on a job, though they don't speak in it.
- `gives` and `takes` are what a scene puts in the stores or takes out: a list of `{"when", "what", "amount"}`, every one that holds,
  with `"all"` for an emptied store or `"half"` for half of one, and `leaves` for the least that is always left. `part` says that it comes out of a part of a store: `of` is the store and `share` the rates whose amount, by whichever held as the scene began, is how much of it is in that part now. `leaves` always counts the whole store. A number takes only what the store has.
  An answer can have `gives` too. `reopens` is a list of `{"when", "card"}`: finished cards the
  scene undoes, which start again from nothing, with nobody sent.
- When a scene plays, every line's version is picked, what those lines set is applied, and only then are `takes`, `gives` and `reopens` read. A state worked out from a store keeps the value it had when the scene began.
- A rule about how much goes in fields, never in `what`: `upto` (`room`, `stock` or a number) caps an amount, `from` names the store it comes out of, and `each` the count it is multiplied by.
- `light` is how the scene looks: `night`, `morning`, `day` or `dusk`. It follows the story, not the player's clock.
- `who` is everyone there. Nobody else may speak in it. While a scene plays, the people in it are where its `picture` puts them, and
  everybody else is at their own spot in `people.jsonl`.
- `closed` on a spot says it is indoors, and holds a condition: `always`, or the one that says the house is done (`done:second_house`). While it holds, whoever is asleep there isn't drawn, unless the scene names them. A house's window is lit only while somebody sleeps there: its row in the art's `scenes.jsonl` gives the lit state, and under `unlit` the dark one.
- `stands` puts somebody, or a scene record, at a spot of the backdrop for that scene's picture only, whatever their own record
  says: by a person of its `who`, `{"spot", "pose"}`, and by a scene record's id (`the_dog`), `{"spot", "side"}`: it is drawn
  as its `day` or `night` drawing. Without `pose` or `side` they keep their own.
- Somebody who is out on a job that takes them away as the scene happens isn't drawn in it, unless they speak in the version that plays, the scene lands on that job
  or one that a later stage of it needs, or they came home from a job that it lands on or reads `sent:` of (ruling 1305). No `leaves_out` is needed for that.
- `heard` is a list of people in the beat's `who` whom the scene only hears, from somewhere else. They may speak in it and aren't drawn for it, and it counts as meeting only those who do speak.
- `leaves_out` is a list of `{"person", "when"}`, as on a card: somebody of the beat's `who` who isn't there while the `when` holds, such as whoever wasn't sent.
  They aren't drawn in its picture, `waits_for` doesn't wait for them, nor does the scene wait for the player. Whoever speaks in the version that plays is there
  all the same. It counts as meeting those it can leave out only if they speak. Its `when` reads only what stays as it is once the scene has been picked,
  since the picture is drawn again each time the scene is opened. It may read something that still
  changes, such as how a hurt person is, where the worst that comes of it is that they are drawn. `sent:` of a card with an `again` is gone by then: such a card's `marks` keep who went,
  each with `!seen:<the scene>`.
- Somebody who never gives a name has a `name` in `people.jsonl`, which is what the screen calls them.
- `where` is a plain place name that the story reader prints. `picture` is for whoever draws it, and no player reads it.

## Lines

- `in` is where a line plays: a beat (`K1`), a value of a state some beat `says`, a card's stage (`clay_hearth@2`), an answer (`o_bank=hers`), a changed answer
  (`o_bank>his`), a job's result (`hunt=hurt`), text on a card or button (`card:<id>`, its label first), or a slot below.
- All of a scene's versions are picked before its first line plays, so what a line `sets` is read from the next scene on.
- Lines with the same `in` and `seq` are versions of one line. **The first whose `when` holds plays.** The last has
  `when: always`, or `"silent": true` where nothing need be said. `silent` only means that no version has to hold: a line marked with it
  that has words still plays when its `when` holds.
- `who` is a person, `telling` (the game's own voice, in second person and full sentences) or `journal` (the player).
- A line with `tap` waits until the player taps the thing it's about. `"tap": {"name", "spot"}` gives the words on its button and the spot in the backdrop that is marked. The name never says what is found there. `play` doesn't wait: it shows the scene's lines in order.
- `"struck": true` shows a line struck through, as words somebody wrote and crossed out. `play` prints it plain.
- `from` is `path` (settled, copied exactly), `old:<key>` (from the old game, reworded) or `new`.
- A `{blank}` is filled from the run. `fills` says with what: a state, `stage:<card>`, `input:<card>.<item>`,
  `cost:<offer>.<answer>.<item>`, or `{"from": "what is counted", "example": "six"}` for a number only the real game knows.
  `play` prints the example, except where `from` is `away`, which it counts itself.
  `people` beside `from` is `{"scene", "but"}`: everybody in that scene's `who` who is in town or at the post and out on no job as it starts, less those in `but`, whose entries may be `{"person", "when"}`.
  The page's own voice (cards, buttons, goals, `screen` notes, ui-words) gives every rate, share and chance as a number: 20%, 2x, 1/3, never "a fifth" or "twice". People may say it in words. A card's text never says again what its tile shows: its price, its parts, its time, or what its `upside` says.
  Every price in a line is a blank, so a changed cost never makes a line untrue. A plain number comes out as digits where the game's own voice says it on a card, a button, a goal or a `screen` note, and as words everywhere else: in a scene, in speech, in the journal, in chatter and coming home. At the start of a sentence it is always words. Zero in words is "no", or "none" where the fill says `"zero": "none"` because no noun follows. A line of `chatter` or `nag` whose blank counts to zero, with no `zero` in its fill, isn't picked until there is something to count.
  A blank that counts how long a store lasts reckons with what is burned or eaten and what comes in over a whole day, the dark hours included, unless its `from` says it goes by what is in the store. Where the store isn't going down, the fill's `never` is printed in place of the number.
  A blank filled from a rate reads its amount whether or not its `when` holds, because a card shows a price before it's paid.
- A line of `goal`, and one of `return` with `seq` 3, leads to one thing, worked out from its `when`: the question, if the `when` names exactly one with `open:`; else the card, if it has exactly one that isn't done yet (`!done:` or `!stage:`). It leads there only while that question or card is on screen, and otherwise nowhere.
  `leads` on the line is written only where that is wrong: `{"card"}`, `{"offer"}`, `{"place"}` or `{"tab"}`, or `null` for nowhere. A card may be a list, `{"card": ["wall_gap", "wall_stream"]}`: then it is the first of them that is on screen. A step that a stretch can't end without always has a goal line that leads to it. A `screen` record may have one too. Without it a note leads to what it is `beside`. No other line leads anywhere.
- `mark` on a journal line is the stain that its evening left on the page: `blood`, `soot`, `mud` or `water` (SC73). `blood` only where the line's own words speak of a wound or of blood.
- The journal has one page a day, headed `day_page`, its lines in the order they were written. The `screen` notes aren't in it: they have a page of their own in the Book. It keeps the words and numbers it was written with, whatever changes later.

| Slot | Speaks |
|---|---|
| `goal` | the goal line; always one |
| `chatter` | at most two a visit, always with one that is ready left for the next, but a visit that plays no scene says one even if it's the last, the latest stretch's first, each once in a game |
| `nag` | one a visit, each once, when a step has waited a week (GA3); its `when` says so with `visited:` |
| `journal` | each once, when it becomes true |
| `screen` | each once, as a note on screen |
| `row:<offer>` | an answered question in one line, in a closed row (SC20, SC52), read live and never counted as said. It asks what was asked, in a few words, and still fits once it's been answered. An offer needs one unless its card has a line of its own that is the question and always holds: one that isn't `told`, `holds`, a button, an answer's text or a grey |
| `person:<person>` | what the player knows of them, on their page in the Book, a `seq` for each thing known, the first at the top; it stands while a version holds. It was told or shown by a scene, stays true whatever comes later, and is always `telling` |
| `long_work:<row>` | one row of the town's long work, at the top of the Book's part "Done": `dead`, `paper`, `road`, `record` and `north`, in that order. The latest stretch's lines are looked at first, in file order, and the first whose `when` holds stands, read live. If none of them holds, the stretch before's are looked at, and so on; a row with none isn't there. It says only what somebody in town could say, and is always `telling` |
| `raid` | one a raid on the road, and one for all the raids on the closed gate since the player last looked in, when somebody next looks in, from the latest stretch with one that holds. Only a line whose `when` says `raid_took=larder` or `raid_took=town` is picked for those two: every other line speaks of a cart. Of several that hold there, it is the one said least often, the first in order. Only the real game has raids, so `play` never speaks these |
| `return` | the coming-home scene: an opener, what was finished while the player was away (`built:<card>`; nothing if nothing was), then what is waiting |

In `chatter`, `nag`, `journal` and `screen` a line is said once whichever of its versions it was, and the same `seq` in two stretches is two lines. A version with no words doesn't count as said, unless it `sets` something: then it does that, shows nothing and is said. If the version picked has a number the game doesn't know yet, the line isn't said that day, and no other version is tried in its place: it is looked at again the next day.
A line is said once it has been on screen, and not before. Where the player leaves with a scene unread, what waited behind it was never said: a finished card's words, those for a question that was left, a note and a `raid` line are kept until they have been on screen, and talk (`chatter`, `nag`) goes with its visit and can be picked again on a later one, if its `when` still holds. What a line of talk `sets` is set once it has been on screen.
For `goal` and `built:`, the latest stretch that has any line for the slot speaks and the earlier ones don't. `return` works by
`seq`: 1 is the opener, 2 what was finished, 3 what is waiting (a line for 2 plays with `{built}` empty if nothing was, and isn't shown if that leaves it no words), and a later stretch replaces only the ones it writes. A person's
records in `people.jsonl` fall back: the latest stretch's are looked at first, in file order, and the first whose `when` holds is the one used.
If none of them holds, the stretch before's are looked at, and so on. Journal lines from earlier stretches can still play,
and so can chatter from earlier stretches of the same act. An act's chatter stops when the next act opens.

## Offers

- An answer that picks a job is not the job: it can wait in Next for days. A record that speaks of the work, draws it or takes its gain or its cost reads `begun:`, `stage:` or `done:` of the job, and never the pick alone.
- An answer has `id`, `card` (its button's line id, then its text's; each names the first version, and every line with the same `in` and `seq` is one more), `cost` and `sets`, and somebody reacts to it. It may have a
  `when`, with `grey` naming the line shown while it can't be picked, or a list of `{"when", "line"}`: the first that holds is
  shown, and with none the answer isn't on screen at all. The game greys an answer the player can't pay for by itself.
- `who` is who asks the question, not everybody who speaks in the replies.
- `left` is what happens if the player goes past it (GA2), and it has its own reaction. It counts from the first time the question was opened. A visit a day or more later still shows it, and if that visit ends with no answer it is left as the next one opens. A visit that is `just_back` doesn't count as going past it, and a question never opened is never left. `"left": null` is for the few that are never left, and then `holds` names the line that says what waits.
  One of these goes from the screen unanswered if its `when` stops holding, as the deer do when the season turns.
- A question whose `when` stops holding leaves the screen unanswered, and its day for `left` starts again when it comes back.
  Another question opening never takes it off: once it's on screen, `open:` in its `when` (or in a state its `when` reads) counts as no.
- `cost` is paid once, when the answer is given. Where it depends on something it is a list of `{"when", "cost"}`, read as a card's `inputs` are. What an answer costs every day or night is a rate that reads how things stand now, so it
  holds for a changed answer and for `left` as well.
- A cost in hand-hours is a line in the mix that is worked off first, by the people it names or else by the town. It takes all that the standing claims leave of their day until it is done. `own_days` claims the player's share for that long. Neither greys an answer, and what the answer does starts at once.
  Both come after the standing claims on the day and before the shares the player sets. What doesn't fit runs on into the next day.
- A cost in `hours_of_your_work` is work of the player's own and never one block of a day. As the answer is given it goes to the top of Next under the answer's name, as an answer's job does (SC81), in as many steps as a stage of that many hours has (SC23), and a tap elsewhere or a rule has its turn between them. What the answer does starts at once, as with any cost.
- `claimed_by` on an answer names the rate of the same sheet that takes its cost. The answer shows the cost and charges nothing.
- Where an answer opens a card that takes the same things, the card is the price and the answer has none.
- `"soon": true` on `left`: left as soon as the player has looked in and gone past it, not a day later. For a question that can't wait for morning.
- `told` is the line with the terms of the question: until when the answer can be changed, or a fact that is the same for every answer. It is null where there are none. It never says that something follows, that it will matter, or how somebody will take it: a scene shows that afterwards (S23). A card is clear when the player can tell its answers apart and say what each costs and does now.
- An answer's card says what the answer costs and does. It doesn't say how somebody will feel about it: a line or a scene after it shows that. A feeling is on the card only as the reason for a price that is on it too.
- `change` lists what the answer can be changed to, in the same shape and with its own `cost`, and `until` is the condition under which it still can be, once the question is answered (GB12): it means *while*. Somebody remarks the first time. `on` in it names the one thing the answer changes, as `{"store": id}`, `{"card": id}`, `{"place": id}` or `{"person": id}`, and the row to change it stands there (SC85). Without `on` it stands with whoever asked.
  A change to what already stands is refused: one whose every plain value in `sets` is so now, with no `"+1"` compared.
- A later stretch shuts an older one's questions and cards with `closes` in its `stretch.json`: a list of `{"when", "offers", "cards", "talk"}`. While
  the `when` holds, those questions aren't asked and their answers can't be changed, and those cards aren't on screen. Whoever is already out on one finishes it, and a card with no stages ends after that trip. Never the older sheet's own `until`, which can't name a later one.
  `talk` is a list of earlier stretches, and none of their chatter, nags, journal pages or screen notes plays while the `when` holds. Use it when a
  season comes round again, or the older talk is no longer true.
- `again` is a condition that asks an answered question once more, with the same answers. If it stops holding first, the question goes from the screen as any other does. The first answer stands until a new one
  is given, and going past the second asking changes nothing.
- `"counts": "no"` marks an answer that turns down what somebody asked for or offered. An answer whose id is `no` counts as one without it, `left` is left, and every other answer is a yes.
- `"pick": true` marks a question that only picks a path. The close's count of answers leaves it out. Each other question counts once, by its last answer.

## Rates

- Anything that stays changed is a record in `rates.jsonl`, true while its `when` holds: a drying wall that is a quarter smaller, an
  hour more in somebody's day, a fire that saves wood, a pack that takes meat each night. `what` is plain words with the unit, and
  `amount` the number. A line or a card may say the number, but this is where the build reads it.
- An answer whose effect isn't in `sets`, `cost`, a card's `pays` or a rate does nothing.
- Everybody's day is 24 hand-hours, the player's too, and so is a day's work wherever a line counts work in days or in people for a day.
- Dawn is at 05:00 on the player's own clock. It is dark for twelve hours, from 17:00 to dawn, in every season. A rate `for` `after_dark` acts in those hours and no others.
- A daily claim in hand-hours is a line of its own in the mix, filled before the shares the player sets. If there aren't the hands for it, nothing happens and nothing is owed.
- A rate `on` a `share` with `op` `set` is where a card's share starts, and no claim: each time its `when` comes to hold it raises the share to `amount`, or takes it back to nothing if that is 0, and the player can move it from there.
  It comes out of idle time first and then out of the last line of the mix, and goes back to idle time. Somebody with no mix gets one with this line alone. If others run the same mix, the player gets a copy of it first, and theirs stays as it was.
- A line whose card only the player can do counts for nobody else who runs the mix: their part of it goes to the rest.
- What burns, pays or makes runs every night. A use that is `per: night` draws its amount evenly over the dark hours. Only a state's `nightly` stones, the feeds of a working and the season's bill are taken in one go. What comes in by the night arrives at dawn.
- Spoiling is taken at dawn, from what the night's use has left and before the night's income arrives. Where two such rates act on the same food the larger is used, and they never add up. One that is `per: season` is taken once in each season its `when` names, at the first dawn it holds.
- What hurts, marks or cracks is rolled once for each dawn after a day the player looked in, and never for days away.
- `after` on a rate that pays once is `{"rate", "days"}`: it pays at that many dawns after the hours of the rate it names, one of the same sheet, are worked off.
- `person` in a rate's `acts` is for one that acts only on a trip that person is on.
- `but` on a rate lists whoever it leaves out, where its `of` is a word for several people.
- A rate on the player's `share` or `hours` that is `per: each` is a claim of every day, its amount times the count, where `for` is something that stands or lasts, such as a lamp or a keeper. Where `for` is something that happens, such as a load, a run, a walk or a fresh hurt, it is owed once each time.
  One that is `per: once` is owed once, as its `when` first holds, a percentage as that much of 24 hand-hours. A part of the day that is gone for good is `per: day`.
- `cards` on a rate `for` a `fresh_hurt` lists the cards whose hurts count. A card that finishes and hurts anybody is one hurt, however many it hurts. `first_waits_for` names a question: the first hurt in the game is owed when that is answered or left, and not at all if it was never asked. Any other is owed as it happens, by how the setting stands, even while the first still waits.
- `in_place_of` on a rate `for` walks is the state that says whose place the player takes. It counts each trip on a card whose people are picked, with `hours_out`, whose `from` names that person. Nothing is owed for one the player is on.
- `hurt` on a rate in days or weeks says that it is one: `bed` for the days off their feet, `work` for those off some work, which are counted from the end of the days in bed, though the player may not look in until later. It is `of` the person, or of a choice whose value is one, never of a flag. `clears` is the state it ends when its days are over. Days in bed that such a rate counts end at a visit. A state that counts with `days:` ends by itself, looked in on or not.
- `head_start` on a rate that is `in` `learning` is the most hand-hours it holds. The player's own hours at that skill past its top fill it. Once the top lifts, each hour of learning at the faster pace uses one up, and the rate ends when none is left. One that never held anything isn't used up, and one partly used fills again at a further top, until it has once run empty. Its `amount` is 2, since each hour held pays for one more.
- A cap that is lowered takes nothing out of the store: what is over it stays until it is used, and nothing more comes in till then.
- `every` in a rate's `acts` is for one that comes round at more than a dawn: `"per": "day", "every": 2` acts at every second dawn. Marian's trips are counted from `seen:charcoal_down` whatever is answered later, and she makes them only while she is at the patch, in town or at the post.
- `days` is for how many days a rate acts from when its `when` first holds, once in the game. Days while the `when` doesn't hold aren't used up.
- `load` on a rate that a cart brings is `{"rate", "worth"}`, where the cart carries something else than it counts for. `rate` is what leaves the store with each cart, as it leaves, and what is there if that is less. It acts in no other way. `worth` is the share that one of it counts for where it arrives.
- `from` on a rate names the store it comes out of, or what supplies an amount that is `game`. `pool` names the rate that says how much this one can move in all, as on a standing card.
- A `floor` is the least a store is drawn down to, by costs, cards, rates and the bill. What a scene `takes` goes under it, and so does a rate with `"past_floor": true`. The working on the wolves is a scene.
- `in` on a cap says what it is the cap of, when that isn't the town's store: `pool` and the rest of its rows in the vocabulary. What such a thing holds is its own, and the store's cap stays as it was. The cellar's cap on meat is shared by meat and smoked strips, one for one, and its roots are two to a meal.
  On a `time` it says which time is meant, when that isn't the trip's own hours: `between`, `flats_again`, `late`, or `work` where it is the hand-hours its jobs want, as on every rate of `road_way`. On a `speed` it is `learning` where the levels come faster and not the work.
- `goes_out` on a store's empty state lists what burns from it, first to stop first: the first list whose `when` holds. While the store is empty, the parts these would each get of what comes in are put together, and the last to stop is fed first, each up to its whole draw. One that gets less than that still burns. One that gets nothing is out, and the state holds only while one is. `fire_of` on a scene record lists the rates whose fire it draws. Once every one of them that holds is out, the record is drawn unlit, and one that is only a light isn't drawn. With none that holds, it's drawn as usual. `out_as` on each is its words in the list of what is out.
- A rate `for` a count, such as `sick_n`, acts once for each that it stands at. One `for` `short_party` acts only on such a job, once.
- `cart_days` is the carts that a need ties up. `unit` is what `amount` is counted in, and it counts: 24 hand-hours are a day's work, and a percentage is of what the rate acts on.
- A rate that is `per: season` on another rate's number acts at each turn after its `when` first held.
- A number that is a fraction and no exact decimal is written as one, `"1/3"` or `"2/3"`, here and in a card's `work_hh` and `odds`, and is worked exactly. Every other number is exact as it stands.
- A store opens with a cap of 36, unless it is a find, and its cap is never less than the largest single cost asked of it while it is open. The cost of changing an answer is asked for as long as it can be changed. All that the season's bill can take from it at one time counts as a single cost.
  `"no_cap": true` on the rate that opens a store means that it has none and holds whatever is put in: Constance's two reserves.

## Cards

- The sheets are sized for a build to put up about one stage every twelve hours. Nothing holds it to that: a stage is done when its inputs are in, its work is done and any `needs` hold. Its card shows what each stage takes, so the order is a bet the player can
  see.
- `inputs` is what each stage takes and `work_hh` the building itself, in hand-hours a stage. Gathering is worked out from the
  inputs at the rates in `numbers/units.md`. Where the price depends on something, `inputs` is a list of `{"when", "inputs"}`: the
  first that holds is used and the last is `always`. `work_hh` and `skill` may be lists of `{"when", "work_hh"}` and `{"when", "skill"}`, read the same way, and a stage with no work and no price is done at once. A stage's price is taken whole as its work starts, once: at the tap, on a card the player taps, in the opening too. Only a standing card takes as it goes. `"stages": null` can be done as often as the player likes, and `brings` says what for. The player can take its people off it between one trip and the next.
- Where two builds want the same store and it can't pay both, the one higher in the mix is paid first. They start in story order, and the player can move them with the handle that every ordered list has (SC23).
- What a party eats is part of the card's price, with whatever a rate adds to it. It is taken as they leave, by the settings of that moment, and a party that can't pay doesn't go.
  A rate that sets what a walk needs from a store stands in place of the card's own price in that store, and rates that add to it come on top.
  A rate with `"as_they_leave": true` takes from its store as the party leaves too, as far as the store has it, but is no price and stops nobody. Any other rate on a store is counted when the thing it is `for` happens.
- `"on_tasks": true` on a card nobody can be put on: it stands on Tasks while its `when` holds, with its text in sight. It is for a card that says why the work the goal asks for has to wait.
- `"after_scene": true` on a line of a card's stage or outcome: it plays after the scenes that stage lands, because it says what they show or settle. Without it the line plays before them. Every version of one `seq` has it or none has. When none of those scenes plays on that visit, the line plays by itself, and isn't said again when the scene comes. It has no `sets`.
- `practice_hh` on a card with a `skill` is hand-hours that count toward the skill beside its `work_hh`, once when the card finishes, for the player if they were on it. It takes no time. It is for a card that is done at once, such as a stand against the wolves.
- `"at_share": true` on a card the player does alone: it runs at the share set for it on the player's bar, the player isn't out, and other one-place jobs over there can take what is left of the day.
- `"at_once": true` on a card with `outcomes`: its people are there already, so nobody is sent. It finishes and rolls as soon as its `when` holds, in file order.
- A card with stages whose `crew` is the player waits for their tap, even with no work and no price.
- `needs` is a list of `{"stage", "until"}`: that stage doesn't start until its condition holds, such as a question being answered. The
  card stays on screen and says so.
- `pays` is a list of `{"what", "amount"}`. An amount nobody has worked out is `null`, with a gap, never a guess.
  An entry may have a `when`, read as `gives` are (every one that holds is paid), and a `stage`, the one stage that pays it.
- `lands: "light"` on a card: nobody works on it. It is done, once, as the first visit after a night has passed opens, after what was left is settled and before that visit's scenes are picked, and reads everything as it stands then.
- `again` on a card is what starts it afresh: `night`, `season:<name>` (each turn into that season), or a condition (each time it comes to hold). Its stages go back to nothing and so do `begun:`, `done:` and `sent:`, but `days:` still counts from the last time it was finished. `night` is one try a night: once the card is done and a dawn has come since somebody was sent, it starts afresh if its `when` holds. If it doesn't, the card stays done and is looked at again at every dawn after, so a hunt that waits for an arm to heal comes back.
  What its marks and outcomes set stays. (`play` does such a card once.)
  A card that is unfinished when its season comes round starts afresh too. What its open stage had been given, goods and hours, counts toward the first stage, and anybody out on it finishes that trip first.
- `takes_over` on a card is a list of `{"when", "card"}`: while the `when` holds, this card closes the older one where it stands, and the same people go on with it at once, with nobody picked.
- `"heat": "full"` marks a smithing card that makes something out of iron. While the working gives the forge only its lesser need, the card doesn't start its next stage, and says why. A stage under way is finished. (`play` doesn't enforce this.)
- `"crosses": true` is on every card whose people go over the flats and back. A walk, a crossing and a job over there all mean a card that has it. Its `hours_out` is only the time over there, and the rates on the crossing add the flats, once for the card. Two walks in IV-1, `city_walk` and `street_walk`, come before iv-2's `r_trip` and hold their own crossing: each has the 12 hours over, and the 12 home are in `city_day` and `street_back`. Either walk is 48 in all. A card for people who are over there already, such as `gate_day`, `nest_again` or an unpicking, doesn't have it. `street` is the warm street that a card's work is in,
  one of `stamp`, `water`, `lens`, `row` and `stacks`.
- A job has `who` as `{"slots": 4, "least": 2, "from": [...], "if_empty": [...]}`. `least` is left out when one person is enough. On a card with no work, price, hours or stages, `who` only says whose card it is: it is there to be read and set, and nobody is ever on it.
  `hours_out` is how long somebody is gone for the whole card, the walk included but not the flats on a card with `crosses`, shared evenly over its stages, and `work_hh` is only the work of one stage. A stage with no work and no price takes none of it, and the others keep their own shares. Where a card's text gives days, the text wins. `hours_out` may be a list of `{"when", "hours"}`, read as `inputs` are, as the job starts. On a card with `hours_out`, that is all the time the work gets, however much `work_hh` asks: `work_hh` then counts only toward the skill.
  Only a party's card, one that names a walker, or a crew's with `crosses` has it: any other crew's card is a line in the mix, however far off the work is. A card that runs at the player's share, such as `lift_long` or `copy_ewer`, has none: nobody is out, and it takes its work divided by the share. A few others are named exceptions, such as `footings` and `walls`, and are read the same way. It is the base, and the live rates on that time add to it: one for each stage goes on that stage, and any other on the whole before it is shared. One that starts or stops while they are out changes only the stages still to come.
  Where the text gives no time, it is the way there and back and `work_hh` shared by those sent, rounded up to 12 hours. A night away is 24 and home by dark is 12, and nobody is gone for less than the nights the card shows.
  `slots` may be a list of `{"when", "slots"}`, read as `inputs` are, where something opens another place. `alone` names whoever may go by themselves where `least` is two.
  `party_of` is a list of cards: the people out on one of them go on with this card as they are, and nobody is picked. The older card waits, and finishes when this one does, with its `pays`, its `marks` and its lines.
  `held` goes with `party_of`, and is a condition: while it holds, the older card that party is on doesn't finish, however long the player is away, and its people stay where they are. A scene that has to play before their question can be asked doesn't wait for them: it uses a version that none of them speaks in.
  `leaves_out` is a list of `{"person", "when"}`: whoever can't go just now. If somebody the player picked can't go when it is time, the party waits, and the card says who is missing until the player changes the pick. Nobody takes the place unasked.
  Somebody who is dead, hollowed or gone is dropped from it, and the place stands empty.
  Nobody who is laid up, standing guard or told to stay off the walks goes on any walk, whichever sheet the card is in: a card's own `leaves_out` adds to that.
  Where everybody sent is staying over the flats already as the job starts, nobody crosses, and no rate on the crossing is added. Whoever holds the mouth for the player doesn't count.
  `fill` names the crew whose people, with no name, take any place that nobody in `if_empty` can, when the crew goes by itself. The player can't pick one.
  Whoever leads is the player if they went, or else the first of those sent, in the order of `from`.
  `waits` is a condition: while it holds, nobody goes until the player sends somebody. After that the town sends `if_empty`,
  as many of them as there are slots, the first named first. With the player in `if_empty` nobody ever goes unsent (SC81), and no `waits` is
  needed for it: it then says only who is picked first on the board.
  A job that takes something from the stores has `waits`, unless an answer of the player's picked it: nobody spends what the player has without being told to. One that was picked, or that takes nothing, has none, and whoever does it goes by themselves.
  A card with `outcomes` waits until the player sends somebody, unless its text says that somebody goes anyway.
  A job somebody has gone on isn't closed when its `when` stops holding. An answer that turns one job into another does close it where it stands, and whoever was on it is free. So does the end of what a job at home was for: its `when` stops holding once work on it has begun. It leaves the hands and Next in that moment, what comes next runs on, what the stage under way was paid comes back whole, past the room if need be, and the work on that stage is lost. What was set aside for a later stage comes back too. An entry of Next that hasn't begun waits on, until its card is shut for good. If the player's own hands were on the job, the strip says so once (`job_over`).
- One person has one job at a time. Whoever is out on an unfinished job can't be sent on another, and somebody a setting names for a job counts as being on it. A state that works out who does something, such as `mouth_by`, passes over whoever is out on a job, and for a job it is read once, as the job starts. A condition such as `john_is=town` still holds while John is out on one. (`play` and `check` don't enforce this.)
  Work in town doesn't put anybody out. A crew does one of its cards at a time too, and the others wait.
- `setting` is something the player sets on the card and can change on any visit: `{"state", "values"}`. It stands at the state's
  `start` until then. `play` leaves it there, and `check`'s random players move it now and then. A card with two things to set has a list of them.
  `values` may be a list of `{"when", "values"}`, read as `slots` are, where something takes a value away. A setting with only one value to offer isn't on the card.
  `"face": true` on one says that it is who does something. It is then no answer but a place on the card's party board (SC27), with the setting's word as its name.
  `"row"` on one says that it speaks of a list on the card, and is no answer either: `last` is whichever of its values stands last in that list, which the player moves by the handle (SC23), and `off` is the one that the player has switched off there. Everything it may name is a row of the list.
  While the card is on screen, a state whose value isn't offered now is set to the first value that is, once the card's own marks are done, and the card says so. It stays there until the player changes it, even if the old value is offered again. A state with no value is left alone, and so is every state whose card isn't on screen.
  A setting is read as the job, the trip or the stage starts, and stays as it was for that one. A change counts from the next.
- `marks` is a list of `{"when", "sets"}`: what the save remembers once the card is done, such as who went and what they carried.
  A card with no stages does its marks each time.
  They are done in the order listed, and each sees what the ones before it set.
- A risk has `outcomes`: `id`, `odds`, `sets`, `worst`, `harms`, and a line for each. Only a card with stages rolls them, when its last is done. `odds` is always a number, because the game has to roll it,
  or a list of `{"when", "odds"}` where the first that holds is used and the last is `always`.
  An outcome may have a `when`: one that can't happen this time is neither rolled nor shown, such as a hurt to somebody who isn't there.
  At least one outcome must always be possible. The odds are weights among those that are: scaled to a hundred, and only then changed by the rates that act on odds, all together.
  `"worst": true` is on every outcome in which somebody is hurt or killed or, where a card has none, on the one in which the job fails. The first listed is the best and never has it. What `r_combat_level` takes comes off
  the worst ones that can happen, in proportion, never leaves them less than 1 in a hundred together, and goes to the first listed that can happen. It counts each level above the one held at the hand-over.
  `"harms": true` is on every outcome that hurts, lays up or kills somebody. A card that has one stops one step short of its end until the player looks in (EN51).
  The odds are fixed as the party leaves, and are the ones its card showed.
  `odds_known` is the condition for showing it (leave it out if the town always knows). Until then the card says that nobody knows.
  Known odds are printed beside the outcome's `id`, so the `id` is a plain word for what happens.
  Where they hang on who goes, or how many, they are printed for each party that could go, before anybody is sent.
- Sizes are starting sizes. `source` names the file each came from.

### Standing cards

A card with `"kind": "standing"` is a line in the mix that goes on for as long as it has a share, with the player there or away. It has no stages and no inputs.

- A share buys hand-hours: a tenth of one person's day is 2.4 of them. `makes` is what each hand-hour brings in, before the rates that act on it, and a rate that sets the same thing replaces it and is never a second income.
- `takes` is per item made of the first thing in `makes`, not per hand-hour. What comes with it, such as the sand in the clay, takes nothing more.
- A room stops what comes in by the hour. What comes only once goes in whole, past the room if need be: what a scene, an answer, a walk or a stage of a card brings, unless the card has `again`, and whatever is handed back, as a pile is. A load that comes again, by a card or a weekly rate, goes in up to the room, but one that is larger than the whole room goes in whole while there is any room at all. A store past its room is full until it is under it again, and keeps what it has.
- A full store loses what won't fit of what comes in by the hour, and a card that takes nothing goes on. What comes out of something that can run out, such as `heap` or `near_trees`, isn't lost: what won't fit is left where it was. A card that `takes` something never makes what won't fit: while the first thing in its `makes` is full, it makes only as much as is being used, takes only what that needs, and the rest of its share goes to the rest of the mix. A store isn't full while an open build still wants some of what it holds: what comes in fills the store first, and what it can't hold goes to the piles of the builds that want it, in equal parts.
- While a store is empty, everything that draws on it lives off what comes in, in equal parts, and what one can't use goes to the others. The rates in a `goes_out` list share out their parts in its order. All go back to their whole draw when it holds an hour of them together.
  A card does only the work its part feeds, and the rest of its share goes to the rest of the mix. With nothing coming in it stops, and it starts again by itself.
  A job in a mix that is finished is the same: its share goes to the rest of the mix, by their shares, for as long as it stands there.
  A mix with nothing else in it stays the running mix. Its hands go to the town's cards, and the player's stay idle.
  Freed hands are handed on once, and only to cards that nothing holds back. A card that is held back keeps its pace even if they feed the store it waits for: what they make builds up there, and the card goes back to its whole draw at the combined hour. If handing on empties or fills another store, the cards on it slow down and what that frees is idle.
  All of this is worked out again from the start whenever a store runs out, fills or reaches the hour, a card ends or a mix changes.
- `needs.jsonl` has what the town as a whole needs, from the hand-over to the end. There is one of each for everybody, never one a person. While a need is on, everybody in town works slower, the player too, on whatever they do, by the percent its `slows` gives. The percents of all that are on are added up, and come to 50 at most. Nothing else happens: nobody leaves their work, and nothing that is built, stored or alive is lost by it.
  `on` is a list, and the last entry that holds is the one that counts. `out` is how many of the rates in `of` have a fire that is out now, and one that hasn't been lit yet isn't out. `empty` is a store with nothing in it and nothing behind it, until it holds an hour of what is eaten. `worked` is the hours of work that each pair of hands in town has in it: every hour worked by anybody takes one from what the whole town has, it comes on when that is gone, and it goes when all of it is back. Whoever is away, hurt or in bed isn't counted meanwhile. Somebody leaving or coming never changes how full it is, as a share: whoever comes is as rested as the town.
  `met_by` is the jobs that end it. A rule on the need can have any of them, in this order. "What helps" shows those whose own store isn't full: for hunger what the next meal lacks first, then the pot, and else in this order.
- `meets` on a standing card stands in place of `makes`: the `need` it is for, and the hours of work that an hour of it gives back, first match first. `lit` holds while the fire of one of the rates it names burns. When the need ends, a round of it that is under way is done there, and leaves Next as a finished one. Others that the player put in Next stay, dimmed, until the need is back. Whoever isn't counted in `worked` takes nothing from it by their own work.
- No mix looks after a need. One that nobody has set does the open everyday work in equal parts, whatever the town is short of: food, the pot, and `rest_town` while the town is tired, are parts like the others. A job that can't run, or whose store is full, gives its part to the rest, as in every mix. The page shows what is short and what helps, and the player ends it by a tap, a mix or a rule.
- A wolf pelt is combed only once its hair fits in the store, all of it. Until then it lies uncombed and nothing is lost, and it is tried again whenever the store goes down, away too. One whose hair is more than the store ever holds is combed into an empty store, and what won't fit is lost.
- A rate that lasts a number of seasons, as `r_jump_5` does, counts them from when it first holds.
- `out_of` on a standing card names the count that the first thing in its `makes` is carried out of, one for one. What won't fit in a full store stays there, and the card goes on. It never carries more than is left. Once there is too little, its own `when` ends it.
- `thins` on a standing card counts something down that it never stops for: one of `near_trees` for every 24 it makes, down to none. A line about it isn't shown once none are left.
  `says_left` beside it is `{"when", "word"}`: while its `when` holds and any are left, the card says how many with that word, an id of the kind `state` in `ui-words.jsonl`.
- `slots` on a standing card's `crew` is the most people who can work on it at once, for each thing `per` names. A `face` is an ore face that its card has opened (`first_face`, then `sump`), lit or dark. The rest of their hands go to the rest of the mix.
- Everybody eats 0.25 meals an hour, a child too, from the first hand-hour on `cook_pot`: from the town's store, or from an outpost's own where it has one. Somebody out on a job whose card takes food eats that. Every rate that gives a number of mouths is `shown`.
- A job takes hands for as long as it runs, or it is background work, which somebody starts and which then goes on alone (`by_itself`). Only work that takes hands can be in a mix, because a mix is how somebody's time is split. A tap or a rule starts either kind. A rule can name a build as well: while it holds it takes step after step, and the price of a stage is paid as its first step starts, since the player set the rule. Once the build is done the rule is greyed (`rule_job_over`).
- A chore with a claim of hours a day (`shovel_roofs`, `warm_beds`) is done an hour at a time, by a tap, a mix or a rule. Every hour counts toward that day's claim, and what the chore keeps is kept once the claim is met.
- `by_itself` is how many it makes an hour with nobody on it, once a load has been laid. `load` is how many of the first thing it takes make a load. The player's tap or a rule lays one, never a mix, because it takes nobody's time, and it stops when its load is done. The next one can be laid only then. Until then its tile has "Add to Next" like every other: each press adds a load, which is laid as soon as the wall is free and the store can pay. Such an entry waits for no hands, and what stands under it doesn't wait for it. A rate that changes the pace changes the load under way too. It leaves in the stores what jobs that have been started still want of them, the first one started first, and takes only what is over.
- `waits` on a flag is the cards that wait while it holds. Such a card does what a job does that is short of a store: its tile stays in its place, dimmed, with `waits_word` as the reason, its share goes to the rest of the mix, and the mix and the rules run on. Whoever is on it finishes the round first, and nobody who is away is called back. When the flag stops holding, all of it is as it was.
- `retired_by` is a condition. It and a `when` in `share_to` are the only ones that may name a later sheet's records. While it holds the card can't be added to a mix, and the card that `share_to` names takes its place: a mix that has the old card in it stops (SC43), and nobody's share is handed on. So the condition of a card with `share_to` comes true only by the player's own answer or by a short card that they tap, never by the end of a long build. A card with `out_of` is the one exception: its share goes to the rest of the mix, which doesn't stop. With no `share_to` the card waits at its place with its reason until the condition is over, and its share goes to the rest meanwhile. People with no mix set go over to the new card by themselves. `share_to` is a card, or a list of `{"when", "card"}`, first match first. Everybody who could work at the old card can work at the new one, even if its `who` is one person: that is whose skill counts.
- `pool` names the rate that says how much the card can make in all. When that is spent, the card ends, unless a rate puts some back: then it makes only what has come back, and the rest of its share goes to the rest of the mix.
- `leaves` in the `acts` of a card's pay is what that pay never takes the pool it draws from below. With no more than that in the pool the card isn't offered (EN112).
- `stage:` of a standing card is 1 from its first hand-hour. `sheets.py play` counts no takes or makes, except a card's `brings`.
- An item in `ui-words.jsonl` that no standing card makes says in `comes_by` what fills it: a `job`, a `scene`, `find`, or `claim` where it is hours, places or carts and no store at all.
- An item that comes by `find` is put by for one use or a few and then gone, whoever brings it. It has no cap, and no rate on it runs by the hour, day, night or week (SC46).
- `"rounds": "up"` on an item in `ui-words.jsonl`: wherever the page says how much of it is held, a part counts as a whole one. Prices, the bars of a need, the levels a rule waits for and percentages go by what is really there.

## Crews and the season's bill

- `crews.jsonl` is read as `people.jsonl` is: the latest stretch's records first, and the first whose `when` holds. A stretch writes a crew only when it changes.
- `members` are person ids, or `{"person", "when"}`. One counts only while in town or at the post, on their feet and on no job. Places `size` has left over are filled, for a crew that has work, from people in no crew that has any, in
  `people.jsonl` order, and never by the player. Only somebody on the first town mix is taken, never one the player has put on another mix or on their own. Whoever fills a place isn't a member: the player can move them as anybody on that mix, and the next in order takes the place, or it stays empty. A state's name as `size` means that many; `null` means as many as go. `party`, `carriers`, `water_office_clerks` and `keepers` are never filled; `keepers` counts the stone keepers and nobody from town.
- The player can move the people of a crew with `open`, except those in `hold`, and no member of any other. Only a crew whose people aren't in town has no `open`. One with a trade, or one that an answer made, has it, and a rate that gives its hours counts the people who are still on it. `stays:<crew>` in `ui-words.jsonl` says why, for every crew without it. A person in two crews is where the player last put them, else in the first of them that has work, the latest stretch's before an older one's and then in file order.
- A person's day is 24 hand-hours. A crew's standing card is a line in the mix, and a build that names the crew takes its hours until its own are spent. When claims pass the
  hands there are, the last in the mix goes short first. The standing cards of a crew that the player has emptied stop, and a build that waits on it is worked by anybody free. Where a crew's people haven't come or are gone by the story, its standing cards are anybody's. A claim on a crew (`acts` with `on: share`) falls on somebody else in town while nobody is in it, since what it pays for goes on: first on those on the first town mix, then on whoever else is there, and on the player last. It goes back to the crew with the first person put back.
- A crew whose mix the player hasn't set gives equal parts to its standing cards and open builds that can run. Somebody with no mix and no crew at work does the same with the town's cards. But somebody who has a job that only they can do, and that waits for a store alone, first works on what makes that store, and does nothing else until the job can start. A job that comes round again (`stages` null) doesn't have this: it waits for its store, and its person works as on any other day. They don't do it either when the player has set the mix they are on: then they do what it says, unless the player's answer picked the job (`queues`). Such a job comes before any mix until it is done, with the making of its store, and no chain of stores behind that. The saved mix stays as it is. Only the player's own spare time stays idle.
- `abilities.jsonl` says by a card's `skill` what a person can't do (`cant`), does slower (`slow`: three quarters of the usual pace) and does faster (`good`: a quarter over it). Where they can't do a line of their mix, their share of it goes to its other lines, for them alone. A second row for a person has a `when`, and stands in place of the first while it holds. A rate that already names the person on that job wins, and the pace isn't added to it. `cant` is about what a mix gives them: a job that a card or an answer gives them by name, or hours they owe, they do. Work that meets a need counts by its pace. `worked` doesn't: an hour tires whoever works it by an hour, however well they do it.
- `bars` on a card: it shows the walkers' bar of everybody who has one, and the player's while they are away from the town.
- `home_between` on a card whose people leave town: they come home after each stage, are free there, and go out again for the next.
- `by_tap` on a card of somebody else's: it waits for the player's tap though it has no price.
- `works` is for a crew that no card names: the ids of the cards for anyone that are its own while the player hasn't set its mix. They count as its standing cards and builds in the rules here, and its people work no others while one of them can run. A crew without a card or `works` has no work of its own.
- A job that ends and whose `crew` is one person other than the player, by name or by a state, comes first in that person's day until it is done, whatever their mix or their crew's says. While it can't run, as for want of a store, they go on with their own day. One that goes round without end is never first. Before it come a job they are out on already and what claims their day.
- A crew has work while a standing card or a build of its own can run. `scribes` have it while there is anything to read, and `causeway` always. A crew with none takes no hours, and its people work the cards for anyone, by their own shares.
- `crew_last=hides` is the `racks` crew, and `crew_last=readers` is `scribes`.
- The bill is taken at the times in `pays`: `turn`, `day_10`, and `weekly` after that. The day of the turn is day 1, so `day_10` is nine dawns later, and `weekly` is every seven dawns from there. `day_10` and `weekly` are taken only if the player has looked in during the seven days before, and one that isn't taken is never owed. It runs in `order`, which the player can change. A line is paid
  whole or not at all, one that can't be paid is passed over for the next, and nobody owes. `causeway_keep` alone is paid by the stretch: for as many as the stores can pay, those that go under last first, and `relay_rule` goes down to that many, with `relay_short` set. A price in hand-hours is a line in the mix until it is worked off.
- `price` names the rates, card or question the amount is read from; a question's is the cost of the answer that would set the state the line is named for to what it is now, read as things are when the bill is taken. It is the cost in the question's `answers`, never the one in its `change`. So a guard that was moved, or that John set, is charged at the price in the question for the road it's on now. Where that cost counts a guard on another line, it counts only one that comes earlier in the order. A rate named there is charged by the bill and by nothing else. A card named there is itself the payment: the line takes nothing, the card starts afresh at each time in the line's `pays`, and what `unpaid` says comes only if the line's season ends with the card not done. While a question named there is on screen to be asked again, the bill passes its line over: the answer's cost is the payment, and if the question is left, the bill takes the line then. `joins` and `leaves` are conditions.
- `sets` is what paying sets. `unpaid` lasts until the line is paid: `sets`, `off` (rates and cards that stop counting), `on` (rates that start) or `holds` (states that hold whatever
  their rule says). `null` means nothing is lost. `back` is `pay` (the next payment, or paid from the list on any day), `answer` (asked again), the cards and rates that build it again, or `null`. `lowers` in `unpaid` names a card's setting, whose values stand from the highest down: the line is paid for as low a value as the stores need, and the setting goes down to it with the `sets`, which end when the player moves the setting or the season ends. Raising it costs what the rates in `back` come to for what that brings back. From the day such a line joins, a store's cap holds the setting's highest value, at the next turn of its season and for raising it today.
- `bill_from` on a scene that turns the season is a condition: that season's bill waits for it, and the first visit it holds on is day 1 for the bill, with `day_10` and `weekly` counted from there. Until then guards stand unpaid and wolf-wards are down. There is no list on screen either, and nothing can be paid by hand. Only `still_turn` has it.
- `after` on a line names cards that come first: while one is open, what it still wants of a store is set aside before the line is paid.
- What `on` starts acts only while the line is unpaid. Where a price has an `each` that counts several things and each has a line of its own, as the wolf-wards have, a line pays for its own one.
- The bill ends at `o_go_on`. Its list goes from the screen with its order and its button, and so does any price in hand-hours still in the mix. Nothing falls due after that, and a guard or a ward that stands then stands for good, with its rates. The hair at the gate and the walkers' cord are no longer drawn (`wards_swept`), but what they saved is still saved.
  Rates that no line of the bill names, such as `r_sink` and the `r_tend_` rates, go on unchanged, and so does the number of raids a season.
  Every line whose `back` is `pay` counts as paid from then on, so what its `unpaid` turned off, held or cleared comes back. A guard that is `none` stays `none`, and piles that have fallen wait for `piles_again`. What `o_go_on` sets does the same for the near runs and the causeway.
- A line's name in `ui-words.jsonl` has its `id` and the kind `bill`. A setting may have the same `id`, and a cause whose word changes later has a row for each word, each later one with a `when` of its own, of which the last that holds is shown. No other two rows do. What a rate is `shown_as` has the kind `cause`. A `floor` may have one too: it stands under the store's rate while the floor holds, with `{n}` for what is kept, and a floor without one is not said.
  A row of the kind `upside` has a card's `id` and says what the card is good for, in at most 40 characters, with no capital and no full stop. It stands on the card's tile (SC23). Every card has one that takes `inputs` and is started from its tile: not a standing card, nor one that asks who goes or has a `setting`, since that opens and says it in full. It tells nothing that the card's own text doesn't. The opening's are in its own files.
  A crew's name is `crew:<id>`, of the kind `crew`. The two with none, `party` and `water_office_clerks`, have no row in the list of days.

## Names on a working's list

- `on_list_<id>` in `ui-words.jsonl` is what a line calls a thing on a working's list, where `<id>` is the `of` of its `r_need_` or `r_join_` rate. What goes short is every thing on the list that gets less than its whole need today, in the list's order, joined with commas and "and". `sixth_takes` is said with the same names: its `pans` and `watch` are whatever `fifth_is` is.
- `laid_<ward>` is a ward's name where a line lists the wards that a bill paid for, in the bill's order.

## Rules for writers

- Copy settled words exactly. New words follow the rules for words on screen, the speaker's entry in `cast/voices.md`
  and the `writing-craft` skill, and are read cold by somebody who didn't write them.
- Every line reads in one pass, and is true in every state it can play in.
- **A speech habit is salt.** In one stretch, a person's signature (Lucy's "Somebody has to", a count that opens Martin's line, Mary's
  "Would you", Edward's "Before") is in at most a quarter of their new lines, and never twice in a scene. Lucy says hers only when she is
  putting a job to somebody. Cold readers counted it in 28 of her 41 lines, then Mary's in 21 of 22, and each read as a tic. The rest
  of a voice is what the person notices and what they leave out.
- The same goes for shapes everybody shares: a "so ..." clause that gives the reason, two flat sentences and a third with ", and".
- **Most lines just say the thing.** At most one line in four ends on a joke, a turn or a neat last sentence, and never two running in a
  scene. People answer, ask for something, tell somebody where a thing is, and stop. A cold reader of I-5 found a quip at the end of
  nearly every line, and every dry speaker sounded like the same one. A joke belongs to the person whose joke it is.
- A scene's lines are read together in every mix of versions. Each answers the one before it, whichever version that was.
- A thing is seen, or somebody says what it is, before anybody leans on it: the shovel, the cot, the pelt.
- One name for one thing: the stone heap holds stones, the scrap pile holds iron.
- Every choice is read again after its first reply, in its own stretch. `check` lists the ones that aren't.
- Every beat and offer names the beat or ruling it serves.
- Art and sound are named by `piece`, and only names and paths go in the repo: never a picture, a sound or anything cut from one, and nothing from a Mana Seed pack. What nobody has yet is `missing: <what is needed>`, with no `piece`.
- Anything that would move the spine stops and goes to the design session.

## Fields the build reads

They have a file of their own, `format-build.md`: the fields beside the plain words that the game reads, and the opening's own files and fields.

## Changing a released stretch

A stretch is released once players can reach it. Their saves hold its ids, and some of its places in lists.

- No id is taken out. What is no longer wanted gets `"when": "!always"`.
- Where a list's entries have no ids, such as a card's `pays` or an answer's costs, an entry keeps its place. New ones go at the end, and the amounts in it can change.
- A card keeps its number of stages. With one more, a card somebody has finished would be open again.
- A new beat, question or card, and a new line of `chatter`, `nag`, `journal` or `screen`, would come months late to somebody long past the stretch. So it says one of two things. `"late": true` says that it is for everybody, whenever they get to it, and that it is true and makes sense then. Otherwise its `when` ends in `& !(...)` with the stretch's own `ends` in the brackets, and only somebody who isn't past the stretch meets it.
- Everything else is free: sizes, new rates, new versions of a line that is there, the lines that speak of now (`goal`, `return`, `raid`), and all that is drawn or heard.

## What a story read can't judge

Waiting, pacing in real hours, the screen, and whether tinkering is fun. Never report those from `sheets.py play`.
