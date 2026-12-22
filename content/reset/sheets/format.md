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
| `stretch.json` | the stretch | `id`, `opens`, `ends` (conditions), `hands_per_visit` (hand-hours), `limit` (what stops being good enough), `tinker` (what the player would want to adjust), `closes`, `visits` |
| `states.jsonl` | one thing the save remembers | `id`, `kind` (`flag`, `choice`, `count`), `values`, `start`, `about`; `rule` if it is worked out from other states, and `fixed` if it stops being; `odd`, `nightly`; `read_later` (stretch ids) |
| `beats.jsonl` | one scene, in story order | `id`, `when`, `lands`, `light`, `who`, `where`, `picture`, `sets`, `serves`, `at_once`, `says`, `repeats`, `clears` |
| `offers.jsonl` | one question to the player | `id`, `when`, `who`, `where`, `told`, `answers`, `left`, `change`, `serves` |
| `play.jsonl` | one card | `id`, `who`, `when`, `stages`, `inputs`, `work_hh`, `skill`, `pays`, `outcomes`, `source` |
| `lines.jsonl` | one line of text | `id`, `in`, `seq`, `who`, `when`, `text`, `from`, `fills`, `sets`, `tap`, `struck` |
| `rates.jsonl` | one lasting effect on a rate, a store or somebody's hours | `id`, `when`, `what`, `amount`, `source` |
| `people.jsonl` | one person in one state, the player included | `person`, `when`, `day`, `night`, `job`, `sprite` |
| `crews.jsonl` | one crew, each time it changes | `crew`, `when`, `lead`, `members`, `size`, `hold`, `source` |
| `scene.jsonl` | one building, prop or effect | `id`, `at`, `when`, `until`, `day`, `night`, `art` |
| `screen.jsonl` | one change to the screen, or one sound | `id`, `when`, `lines` (ids) or `sound`, `why` |
| `pages.jsonl` | one place with a page of its own | `place`, `name`, `opens`, `picture` |
| `pictures.jsonl` | one picture the game draws | `picture`, `shows`, `size`, `states`, `art` |
| `spots.jsonl` | one spot in a picture | `id`, `picture`, `at`, `for`, `holds`, `row`, `door`, `box`, `when` |
| `ui-words.jsonl` | one word or line of the page's own | `id`, `kind`, `text`, `plural`, `unit`, `where`, `serves` |
| `acts-vocabulary.jsonl` | one value a rate's `acts` may have | `field`, `value`, `what` |
| `bill.jsonl` | one thing paid for each season, beside the stretches' folders | `id`, `price`, `joins`, `leaves`, `seasons`, `pays`, `order`, `unpaid`, `back`, `sets` |
| `gaps.txt` | what the path leaves open | the question, the proposed answer, and what it touches |

`visits` is how many visits one of `check`'s random players has for the stretch, 30 where it is left out. Give it where that isn't enough to reach `ends`.

The five from `pages.jsonl` to `acts-vocabulary.jsonl` stand beside the stretches' folders and serve them all. `i-1/handover.jsonl` lists what the first two days leave behind.

A long file splits into `lines-1.jsonl`, `lines-2.jsonl` and so on; keep each under 100 KB. `lines-0.jsonl`, where there is one,
is read first, and holds versions that have to be looked at before all the others.

## Conditions

`when`, `until`, `opens` and `ends` share one small language.

| Written | Holds when |
|---|---|
| `always` | always |
| `seen:K1` | that beat has played |
| `waits:K1` | that beat hasn't played and its own `when` holds, so it would play on the next visit it has room on. Never a scene that lands on a card: its `when` can hold for ever |
| `stage:clay_hearth>=2`, `done:clay_hearth` | that many stages are built; all of them are |
| `open:o_bank` | the question is on screen and unanswered |
| `days:B5>=3` | three days have passed since that beat, card or question |
| `visited:K2>=7` | the player has looked in on seven days since. Use this wherever a week nobody visited doesn't count (GA1). `visited:start` counts from the beginning |
| `sent:walk=davy`, `party:walk>=3` | Davy went on that job; three or more did |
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
- `"nightly": {"when", "stones"}` takes that many stones each night while its `when` holds, and the state is whether there were too few.
- `sets` gives a state a value, and `"+1"` adds to a count. `null` leaves a flag or a choice with no value, as it was before anything set it.
- `"hushes": true` is for a state that puts the player where the town's daily talk can't reach them. While it holds, no chatter, nag,
  journal or screen line plays, and the coming-home scene says only `seq` 3. They play later, if they still hold.
  No scene of an earlier stretch plays either. (`play` doesn't enforce this.)
- `season` is a state that only a beat turns, or, after the ending, a card's marks. The beat that reads the sign and the beat that turns it are ordinary beats.
  A scene the turn must wait for is named in the turning beat's `when`.

## Beats

- `lands` is `visit` (the next time the player looks in), `light` (the first visit after a night has passed) or
  `card:<id>@<stage>` (that stage was just finished). A build stops at a stage a beat lands on until the beat has been seen.
- A visit plays every scene its finished cards brought, and up to three that were waiting. A scene that another scene opens
  waits for the next visit, unless it is marked `at_once`. A visit after three days away plays the coming-home scene. If the player is
  `just_back`, it plays one other in all, a finished card's if there is one (GA12). The rest wait, but `at_once` scenes still come on top.
  Somebody who always looks in every few days is only just back the first time, so the story keeps its pace for them.
- A beat with `"at_once": true` plays on the same visit as the scene that opens it: once the visit's other scenes have played, every such
  beat that can play does, one at a time in file order, looking again after each. It counts towards neither the three nor the one.
- `"says": "<state>"` gives a scene the lines whose `in` is that state's value as the scene starts, in place of its own id. Every one of
  the state's `values` needs lines, and with no value the scene is silent. No value may be a beat's id, in any sheet.
- `"repeats": true` is for a scene that plays each time its `when` comes to hold, however often it has played. Its `when` must stop holding once it has.
- `clears` is what a scene starts afresh, so that something can happen again: a list of `{"when", "scene", "states"}`. As the scene starts, before its lines are
  picked, those states are as they were before anything set or `fixed` them, and the scene named counts as played today: `seen:` still holds and `days:` counts from now.
  A question whose own state is cleared is asked again if its `when` holds. `strain_round` in `after-the-ending` is the one that does this.
- A scene waits while somebody who speaks in the version that would play is out on a job. Every scene the player is in waits too, while the player is out on a job. A scene that lands on a card's stage doesn't wait for the people out on that same card. Nor does a scene that a later stage of a card `needs`, for the people on that card: they stop where they are until it has played, so it has to be true there. (`sheets.py play` finishes every job by the next visit, so it never meets this.)
- `waits_for` is a list of people in the beat's `who`. The scene waits while any of them is out on a job, though they don't speak in it.
- `gives` and `takes` are what a scene puts in the stores or takes out: a list of `{"when", "what", "amount"}`, every one that holds,
  with `"all"` for an emptied store or `"half"` for half of one, and `leaves` for the least that is always left. A number takes only what the store has.
  An answer can have `gives` too. `reopens` is a list of `{"when", "card"}`: finished cards the
  scene undoes, which start again from nothing, with nobody sent.
- `light` is how the scene looks: `night`, `morning`, `day` or `dusk`. It follows the story, not the player's clock.
- `who` is everyone there. Nobody else may speak in it. While a scene plays, the people in it are where its `picture` puts them, and
  everybody else is at their own spot in `people.jsonl`.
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
- A line with `"tap": true` waits until the player taps the thing it's about, which the scene's `picture` names. `play` doesn't wait: it shows the scene's lines in order.
- `"struck": true` shows a line struck through, as words somebody wrote and crossed out. `play` prints it plain.
- `from` is `path` (settled, copied exactly), `old:<key>` (from the old game, reworded) or `new`.
- A `{blank}` is filled from the run. `fills` says with what: a state, `stage:<card>`, `input:<card>.<item>`,
  `cost:<offer>.<answer>.<item>`, or `{"from": "what is counted", "example": "six"}` for a number only the real game knows.
  `play` prints the example, except where `from` is `away`, which it counts itself.
  Every price in a line is a blank, so a changed cost never makes a line untrue. Numbers in speech and in the journal come out as words.
  A blank filled from a rate reads its amount whether or not its `when` holds, because a card shows a price before it's paid.
- A journal page keeps the words and numbers it was written with, whatever changes later.

| Slot | Speaks |
|---|---|
| `goal` | the goal line; always one |
| `chatter` | at most two a visit, the latest stretch's first, each once in a game |
| `nag` | one a visit, each once, when a step has waited a week (GA3); its `when` says so with `visited:` |
| `journal` | each once, when it becomes true |
| `screen` | each once, as a note on screen |
| `raid` | one a raid on the road, when somebody next looks in, from the latest stretch with one that holds. Only the real game has raids, so `play` never speaks these |
| `return` | the coming-home scene: an opener, what was finished while the player was away (`built:<card>`; nothing if nothing was), then what is waiting |

For `goal` and `built:`, the latest stretch that has any line for the slot speaks and the earlier ones don't. `return` works by
`seq`: 1 is the opener, 2 what was finished, 3 what is waiting, and a later stretch replaces only the ones it writes. A person's
records in `people.jsonl` fall back: the latest stretch's are looked at first, in file order, and the first whose `when` holds is the one used.
If none of them holds, the stretch before's are looked at, and so on. Journal lines from earlier stretches can still play,
and so can chatter from earlier stretches of the same act. An act's chatter stops when the next act opens.

## Offers

- An answer has `id`, `card` (its button's line id, then its text's), `cost` and `sets`, and somebody reacts to it. It may have a
  `when`, with `grey` naming the line shown while it can't be picked, or a list of `{"when", "line"}`: the first that holds is
  shown, and with none the answer isn't on screen at all. The game greys an answer the player can't pay for by itself.
- `who` is who asks the question, not everybody who speaks in the replies.
- `left` is what happens if the player goes past it a day after its card was on screen (GA2), and it has its own
  reaction. `"left": null` is for the few that are never left, and then `holds` names the line that says what waits.
  One of these goes from the screen unanswered if its `when` stops holding, as the deer do when the season turns.
- A question whose `when` stops holding leaves the screen unanswered, and its day for `left` starts again when it comes back.
  Another question opening never takes it off: once it's on screen, `open:` in its `when` (or in a state its `when` reads) counts as no.
- `cost` is paid once, when the answer is given. Where it depends on something it is a list of `{"when", "cost"}`, read as a card's `inputs` are. What an answer costs every day or night is a rate that reads how things stand now, so it
  holds for a changed answer and for `left` as well.
- `"soon": true` on `left`: left as soon as the player has looked in and gone past it, not a day later. For a question that can't wait for morning.
- `told` is the line that says something follows (S23). It never says what.
- `change` lists what the answer can be changed to, in the same shape and with its own `cost`, and `until` when (GB12). Somebody remarks the first time.
- A later stretch shuts an older one's questions and cards with `closes` in its `stretch.json`: a list of `{"when", "offers", "cards", "talk"}`. While
  the `when` holds, those questions aren't asked and their answers can't be changed, and those cards aren't on screen. Whoever is already out on one finishes it. Never the older sheet's own `until`, which can't name a later one.
  `talk` is a list of earlier stretches, and none of their chatter, nags, journal pages or screen notes plays while the `when` holds. Use it when a
  season comes round again, or the older talk is no longer true.
- `again` is a condition that asks an answered question once more, with the same answers. The first answer stands until a new one
  is given, and going past the second asking changes nothing.

## Rates

- Anything that stays changed is a record in `rates.jsonl`, true while its `when` holds: a drying wall that is a quarter smaller, an
  hour more in somebody's day, a fire that saves wood, a pack that takes meat each night. `what` is plain words with the unit, and
  `amount` the number. A line or a card may say the number, but this is where the build reads it.
- An answer whose effect isn't in `sets`, `cost`, a card's `pays` or a rate does nothing.

## Cards

- A build puts up about one stage every twelve hours, and its card shows what each stage takes, so the order is a bet the player can
  see.
- `inputs` is what each stage takes and `work_hh` the building itself, in hand-hours a stage. Gathering is worked out from the
  inputs at the rates in `numbers/units.md`. Where the price depends on something, `inputs` is a list of `{"when", "inputs"}`: the
  first that holds is used and the last is `always`. `"stages": null` can be done as often as the player likes, and `brings` says what for. The player can take its people off it between one trip and the next.
- `needs` is a list of `{"stage", "until"}`: that stage doesn't start until its condition holds, such as a question being answered. The
  card stays on screen and says so.
- `pays` is a list of `{"what", "amount"}`. An amount nobody has worked out is `null`, with a gap, never a guess.
- A job has `who` as `{"slots": 4, "least": 2, "from": [...], "if_empty": [...]}`. `least` is left out when one person is enough.
  `slots` may be a list of `{"when", "slots"}`, read as `inputs` are, where something opens another place.
  `leaves_out` is a list of `{"person", "when"}`: whoever can't go just now.
  `waits` is a condition: while it holds, nobody goes until the player sends somebody. After that the town sends `if_empty`,
  as many of them as there are slots, the first named first.
  A job somebody has gone on isn't closed when its `when` stops holding. An answer that turns one job into another does close it where it stands, and whoever was on it is free.
- One person has one job at a time. Whoever is out on an unfinished job can't be sent on another, and somebody a setting names for a job counts as being on it. (`play` and `check` don't enforce this.)
- `setting` is something the player sets on the card and can change on any visit: `{"state", "values"}`. It stands at the state's
  `start` until then. `play` leaves it there, and `check`'s random players move it now and then. A card with two things to set has a list of them.
  `values` may be a list of `{"when", "values"}`, read as `slots` are, where something takes a value away.
- `marks` is a list of `{"when", "sets"}`: what the save remembers once the card is done, such as who went and what they carried.
  A card with no stages does its marks each time.
- A risk has `outcomes`: `id`, `odds`, `sets`, and a line for each. Only a card with stages rolls them, when its last is done. `odds` is always a number, because the game has to roll it,
  or a list of `{"when", "odds"}` where the first that holds is used and the last is `always`.
  An outcome may have a `when`: one that can't happen this time is neither rolled nor shown, such as a hurt to somebody who isn't there.
  At least one outcome must always be possible.
  `odds_known` is the condition for showing it (leave it out if the town always knows). Until then the card says that nobody knows.
  Known odds are printed beside the outcome's `id`, so the `id` is a plain word for what happens.
  Where they hang on who goes, or how many, they are printed for each party that could go, before anybody is sent.
- Sizes are starting sizes. `source` names the file each came from.

## Crews and the season's bill

- `crews.jsonl` is read as `people.jsonl` is: the latest stretch's records first, and the first whose `when` holds. A stretch writes a crew only when it changes.
- `members` are person ids, or `{"person", "when"}`. One counts only while in town, on their feet and on no job. Places `size` has left over are filled from people in no crew, in
  `people.jsonl` order. A state's name as `size` means that many; `null` means as many as go. `party`, `carriers` and `water_office_clerks` are never filled.
- The player can move anybody except those in `hold`. A person in two crews is where the player last put them, else in the latest stretch's, then the first in file order.
- A person's day is 24 hand-hours. A crew's standing card is a line in the mix, and a build that names the crew takes its hours until its own are spent. When claims pass the
  hands there are, the last in the mix goes short first. An empty crew's standing card stops, and a build that waits on it is worked by anybody free.
- `crew_last=hides` is the `racks` crew, and `crew_last=readers` is `scribes`.
- The bill is taken at the times in `pays`: `turn`, `day_10`, and `weekly` after that, for weeks the player visited. It runs in `order`, which the player can change. A line is paid
  whole or not at all, one that can't be paid is passed over for the next, and nobody owes. A price in hand-hours is a line in the mix until it is worked off.
- `price` names the rates, card or question the amount is read from; a question's is the cost of the answer that stands. `joins` and `leaves` are conditions.
- `sets` is what paying sets. `unpaid` lasts until the line is paid: `sets`, `off` (rates and cards that stop counting), `on` (rates that start) or `holds` (states that hold whatever
  their rule says). `null` means nothing is lost. `back` is `pay` (the next payment, or paid from the list on any day), `answer` (asked again), the cards and rates that build it again, or `null`.
- The first Still's bill is taken once, on the first visit after `seen:lift_night`; until then guards stand unpaid and wolf-wards are down. An open `wall_stakes` takes its hair before any ward does.
- A line's name in `ui-words.jsonl` has its `id` and the kind `bill`.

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
- Paid art is named by pack and file and never copied. What we don't own is `missing: <what is needed>`.
- Anything that would move the spine stops and goes to the design session.

## Fields the build reads

The plain words (`at`, `where`, `what`, `who`) are for people. Beside each stands a field for the game, and `check` holds it to its list.

- `place` on a beat, an offer and a card is the page it belongs to. `backdrop` on a beat is the picture it plays in, and `picture` still says in words what is there.
- `spot`, in a person's `day` and `night` and on a scene record, is where they stand. It may be a list of `{"when", "spot"}`, first match first.
  `follows` means with whatever the words name, `work` means at the running card's spot, and `none` means nobody is drawn. A row fills in the order of
  `people.jsonl`, whoever is in the scene first, and when a picture's places are gone the rest aren't drawn. With no `day` or `night`, somebody isn't there.
- `acts`, on a rate and on each entry of `pays`: `on` (what kind of thing), `of` (which one), `op` (`add`, `take`, `times`, `divide`, `set`), `per`, and `scope` where it
  isn't the whole town. `amount` is never read with its sign turned. `said` means that something else does the work, and `shown` that a number is only shown.
  An `amount` of `game` comes from the thing `from` names.
- `takes_over` on a rate names the older rates it replaces while its `when` holds.
- `sized_hh` on a skill's top is the work it takes to get there.
- `crew` on a card says who does it where nobody is picked. A card where somebody is picked has its `who` as an object, and `who_words` keeps the sentence.
- `plays` on a sound: `once`, `bed` (while its `when` holds), `music`, `silence` (takes the others away while it holds), or `stop`, which ends the beds in its `ends`.
  At most two beds play at once, the latest stretch's first. `at` is the page a sound belongs to, if it is heard only there.

## What a story read can't judge

Waiting, pacing in real hours, the screen, and whether tinkering is fun. Never report those from `sheets.py play`.
