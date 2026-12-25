# The reset build: shapes

A new game is being built on the `reset` branch, beside the one that is live on `main` and that the other docs describe.
This is the map of its code and the decisions its types can't say. Its content is written as sheets in
`content/reset/sheets`, whose fields `format.md` there explains. Its requirements are numbered: EN for the engine
(`content/reset/requirements/engine.md`), SC for the screen (`screen.md` beside it). A "ruling" or "answer" with a number is
a design decision recorded under `content/reset/`. Items, cards and people are named by id only. Module paths below are
under `app/ashfall_app/`.

## Modules and allowed imports

| Package | Holds | May import |
|---|---|---|
| `engine` | the simulation core of the game on `main` | nothing else in the app |
| `design` | ids, conditions, effects, records, the catalogue and its compile step | `engine` (ids) |
| `economy` | stores, cards, mixes, people's time, danger | `design`, `engine` |
| `story` | states, scenes, questions, marks, lines, seasons | `design`, `engine` |
| `game` | the save, actions, the loop, the view | `design`, `economy`, `story`, `engine` |

`economy` and `story` never import each other. They meet in `game`, and each reads the other only through
`design.conditions.Facts`.

Around the four packages:

- `catalogue_file.py` reads the compiled content from disk.
- `saves/towns/` keeps each account's save in Postgres (rows in `db/towns.py`).
- `api/game/` is the wire contract and the routes under `/api/town`.
- `app/client/src/reset/` is the page, drawn from the view alone. `index.ts` there says how to add and see a screen.

The four new packages are pure: `app/tests/gates/test_boundaries.py` holds their edges and the list of stdlib modules they
may import, so no clock, disk or unseeded chance gets in.

## What becomes of `engine`

- Used as is: units, segments, ids and `Pause`.
- The method is kept and the code is not: event order, the firing cap, rebuild, the modifier stack, the forecast.
- The rest goes when the old game is removed (item Z4).

## Entry points

- `design.compile.build.compile_sheets`: the sheets' text to a `Catalogue`. Only `app/tools/compile_sheets.py`, other tools
  and tests call it.
- `catalogue_file.load_catalogue`: the compiled file to a `Catalogue`. It also runs `economy.measures.check` and
  `economy.owners.check`, so a count or a rate that nothing works out, and no unbuilt item is listed as owing, is refused
  as it loads.
- `game.api`: `new_save`, `advance`, `visit`, `act`, `look`, `view`, `forecast`, `party`. What `view` gives is in
  `game.screen`. Every move of a save goes through these.
- `Towns` (`saves/towns/interface.py`): `begin`, `open`, `act`, `look` for an account. The routes ask it, and draw the save
  it gives back with `game.api.view`.

## Module map

### `design`: the content as types

| Module | What it is | EN |
|---|---|---|
| `catalogue`, `records`, `cards`, `effects`, `ids` | the record types and the `Catalogue` that holds them; `Catalogue.taken_by` is the one home of "another card has taken it over" | 3 4 5 77 128 138 |
| `compile/` | sheets to `Catalogue` and the static checks (`checks.py`, `checks_names.py`); the running game never imports it. `census.py` fails a sheet field that no type carries or drops; `owed.py` lists fields carried that nothing reads | 1 2 6 14 34 36 106 154 |
| `conditions`, `parse`, `evaluate`, `facts`, `sets` | conditions as types, their parser and reading, what a condition may ask, what a set does | 7 8 9 10 |
| `circles` | no state reads itself and no two scenes wait for each other | 8 23 |
| `targets`, `effect_sheets`, `compile_effects` | what a rate, cost or gift reaches and how its record becomes an `Effect` | 93 95 127 |
| `codec` | the `Catalogue` as a file and back | |
| `scenes/` | `moves.py`: what a gift or take comes to in a store; `landing.py`: where in the cards a scene lands | 19 20 21 |
| `saying/` | the sums behind a line's blanks, and the one rounding rule (`words.py`) | |
| `sides` | which pictures are the town and who is drawn before whom, for the compile step and the picture alike | |

A sheet record's field may be a list of cases (a page's `name`): read it with `design.sides.words` and
`design.evaluate.first`, never `str()`. `content/reset/released.jsonl`, the compile step's second input, holds an
`{"id":"<kind>/<id>"}` row for each id a release had, marked `"gone": true` once taken out. Somebody with no
`<person>_is` state is in town while the first record of theirs that holds has them by day at a spot in one of the town's
pictures; a picture draws them wherever their records put them.

### `economy`: stores, cards, people's time

`game` calls `steps.py` (`begin`, `run`, `dawn`, `apply`, `town`, `day_bar`, `users`); the rest is inside.

| Module | What it is | EN |
|---|---|---|
| `steps`, `state` | the entry points and the economy's share of a save | 48 49 |
| `loop`, `live`, `plan` | event by event at constant rates; facts that change while it runs; what is looked up once per catalogue | 51 79 |
| `cards`, `stages`, `again` | a card's life, where it stands, and a card that starts afresh or closes an older one | 37 38 39 50 65 105 |
| `cardlife/` | one part each: `parties.py` (who goes, who can't and why, for how long; `on_it` is who a job keeps), `away.py`, `sick.py` | 41 42 43 46 90 92 96 106 121 |
| `went`, `food` | facts as a party left with them (`acts_on` asks whether a rate acts for a trip), and what it takes with it | 40 |
| `changes`, `orders` | what a visit changes (costs, gifts, takes) and what the player orders (mixes, rules, places, splits) | 21 35 |
| `shares`, `stores` | the one table of what fills and draws on each store, and its caps and piles | 35 56 112 115 116 124 125 |
| `settling/` | how hands and stores settle with each other (`balance.py`), and what each card can do on what the stores feed (`parts.py`) | 55 57 |
| `hands/` | `people.py` (whose hands there are), `mixes.py`, `hours.py` (rates that are hours of somebody's day), `claims.py` (what goes before the shares), `bar.py` (the bar of a day), `first_shares.py`, `gives.py` (what a hand-hour on a card gives) | 52 53 81 97 110 136 139 |
| `night`, `fires`, `limits/` | dusk and dawn; rates that fire once or each time; floors, pools, and `later.py`, the rates that don't act yet | 129 130 |
| `measures`, `owners` | every count the game keeps for itself, and who brings each rate nothing does yet | 13 82 86 155 |
| `saying/` | what the town answers a line that asks for a number | 73 74 |
| `arcana` | the Arcana level a later discount counts from | 84 |

### `story`: states, scenes, questions

`game` calls `steps.py` (`begin`, `settle`, `card_done`, `turn`, `arrive`, `answer`, `shown`, `cards_seen`, `put`).

| Module | What it is | EN |
|---|---|---|
| `steps`, `state` | the entry points and the story's share of a save | |
| `reading`, `fixed` | what the save answers, the one way the story changes, and states whose rule stops for good | 1 9 |
| `scenes`, `returns`, `results` | which scenes a visit plays and what playing does, coming home, finished jobs in words | 12 15 16 17 18 19 22 24 25 26 |
| `dropping` | which waiting scenes go as a stretch with `drops_waiting` opens (ruling 340) | |
| `marks` | what a finished card sets and pays | 40 |
| `questions` | when a question is on screen, what can be picked, when it is left | 27 28 29 30 31 32 33 |
| `lines` | which version of a line plays, and the line as the player sees it | 71 72 73 74 75 80 156 |
| `talk` | where chatter, nags, journal pages, notes and raid lines come from; none are said yet | 68 72 80 |

`Story.dropped` keeps the scenes that were dropped. Whatever asks whether a scene is still to come must read it. A card
that `game/known.py`'s `on_screen` doesn't give is still counted as on screen by `story/dropping.py`, from the card.

### `game`: the two halves as one game

| Module | What it is | EN |
|---|---|---|
| `api` | the entry points above | 28 |
| `save`, `codec`, `versions` | the save document, its text written from its types, and the step for each change of shape | 76 |
| `calendar`, `counts` | dawns, the story's days and visits; the count of actions | 11 63 66 78 147 |
| `going` | time, from one instant to the next | |
| `visits` | looking in: the calendar, then the story a step at a time | |
| `joint`, `known` | how a change in one half reaches the other (`facts_of`, `taken_in`, `settled`); `Seam` is the economy as `game` calls it | |
| `actions`, `doing`, `answers` | everything the player can do and why not; `doing` is the one table of who does which; `answers` gives an answer | 30 32 33 |
| `blanks` | what a line's blanks may ask of a save; `OWED` lists the names nothing answers yet | 73 |
| `page` | what the page keeps in the save: opened, read, dismissed, unheard replies, the last visit's words | |
| `screen`, `drawn`, `told` | the types of a view: the page, its pictures, its words | |
| `show/` | builds the view, one module for each part of the page. `own.py` is the page's own words; `neutral.py` lists what is empty until a later item; `seen.could_start` is the one rule for "could start" | |
| `work` | what a view says of a card, a road and somebody's day | 38 |
| `town/` | who and what is where in a picture: `picture(...)` is the way in, `drawn()` a picture by name, `light_at` the light between scenes, `now.py` what a picture needs of the save | |

A new word for the page goes in `game/show/own.py` and in `app/client/src/reset/shell/words.ts`.

### Planned places for what has no module of its own

A requirement that no module above names goes where the plan put it.

| Module | EN |
|---|---|
| economy/cards | 109 |
| economy/people | 45 120 152 |
| economy/parties | 44 91 98 101 102 103 104 |
| economy/skills | 60 61 62 |
| economy/odds | 47 107 108 |
| economy/trade | 88 89 94 99 100 111 131 |
| economy/chain | 58 59 113 114 122 |
| economy/fuel | 87 117 118 119 123 126 |
| economy/carts | 70 132 133 134 135 137 143 144 145 150 151 |
| economy/bill | 64 83 |
| economy/raids | 67 69 85 140 141 142 |
| economy/forecast | 54 |
| story/seasons | 146 148 149 153 |
| story/fading | 157 158 |

## The catalogue file

`python -m tools.compile_sheets`, from `app/`, compiles `content/reset/sheets` to `ashfall_app/build/catalogue.jsonl`, which git
ignores. Besides the sheets it reads `content/reset/released.jsonl` and `tools/scene/pieces/poses.jsonl`.
`app/Containerfile` does the same in a stage of its own, with the build contexts `reset` (`content/reset`) and `pieces`
(`tools/scene/pieces`); the image holds the file and no sheet, and a sheet that doesn't compile fails the build.

`design.codec` writes and reads it. The first line is a header. After it each distinct record, tuple or mapping is one JSON
row, which points at the rows above it, so a condition that thousands of lines share is written and held once. The header
has a digest of every type the catalogue can hold, taken from the types themselves: a file written under other types is
refused. Raise `CATALOGUE_FORMAT` when a field comes to mean something else and its type stays the same.

## The loop

`game/going.py` runs time. `economy.steps.run` goes no further than the next dawn, and stops (`Step.stopped`) when a card's
stage finishes, a setting's value is taken away, a card starts afresh, a party leaves, or a count in
`Catalogue.settles_by` changes, but for those that only something already over reads (`story/watching.py`: a scene that has
played, a stretch that has opened). It is given that set; without it nobody is listening. `game` takes what happened into the
story and calls `run` again. At one instant the order is what finishes, then the dawn, then what begins.

- A finished card goes to `story.steps.card_done` with `economy/went.py`'s facts. It applies the sets and marks and returns
  `asks`, the card's pays among them, since their `when` can read the marks. `game` hands the asks to
  `economy.steps.apply`. Rates that fire on each finish fire as `run` goes on, after the marks.
- A setting that falls comes back in `Step.sets` with the value it falls to, and `game` puts it with `story.steps.put`.
- At a dawn: the calendar, then `story.steps.turn`, then `economy.steps.dawn`. What the bill sets comes back in `Step.sets`.
- What a night uses runs evenly from dusk to dawn. What it brings comes in at once at the dawn, after what spoils.
  `oil_out` and `oil_low` are read at dusk (`Economy.dusk`) and stand until the next. `run` doesn't return at dusk, so
  whatever the story changes because of them changes when `run` returns.
- After every change of the calendar or the economy, and once as a save is loaded, `game.joint.settled` settles the story.

A visit (`game/visits.py`):

1. If a card waits for dawn and a night has passed, the economy gets `LightCame` and that instant is run.
2. `story.steps.arrive` is called until `more` is False, applying the asks between calls and handing each call the
   `Progress` the last one gave. It is given each store's stock and room, and works out `Scene.moved` itself
   (`design/scenes/moves.py`).
3. The economy gets `RaidsTold` and `CardsShown` for what was told and shown.

`story.steps.shown` takes a scene off `Story.unshown` when its last line has been on screen.

## Three traces

**An answer with a cost.** `GiveAnswer` goes to `game.api.act`, which visits first. `game/answers.py` offers what
`story.questions.choices` offers, then refuses with the sheets' own reason, or with what is short (`Known.due` against
`Known.store`, both from the economy). A refusal keeps no change, and the story is called only when there is none.
Otherwise `story.steps.answer` returns `Told.asks`, the economy takes the cost, and `act` gives `Done`.

**A card with a roll while the page is closed.** The trip has a `back_at`. `run` reaches it, rolls the outcome, and
`Finished` goes to `card_done`, which keeps it in `Story.owed`. `advance` gives `Advanced`; nothing is said until the next
visit. A card that hurts or kills sets `CardState.held` instead and waits for a visit (EN51).

**A visit after ten days.** Ten dawns run. `arrive` gets an `Arrival` with `long_away` and `just_back` set and plays, in
order, coming home, one scene, any `at_once` scenes, then talk.

## Questions

- **Asked.** A visit puts a question on screen once its scenes and talk are done (`Story.asked`).
- **Seen.** The page reports the card (`game.api.look`) and the first time is kept (`Asked.seen`). An unseen question is
  never left, and is held off the page while a scene is unread.
- **Taken off.** When its `when` (or `again`) stops holding it goes unanswered, and can come back with its day starting
  again. Another question opening never takes it off.
- **Left.** An ordinary one can still be answered on the first visit a day or more after it was seen (`Asked.last_visit`),
  and is left as the next visit opens. A visit that is `just_back` counts as neither. A `soon` one is left at the next visit.
  One with no `left` never is.
- **Changed.** A change goes the same way as an answer, and one to what already stands isn't offered. `Story.answered`
  holds the last answer.

The page's list is `story.questions.shown`. Nothing else works out a price or a refusal.

## Rulings

- **A closed page in the middle of a scene (SC7).** A scene's sets, gives and takes apply when the visit picks it. It is kept
  in `Story.unshown` and replayed in the same versions. `seen:` holds as soon as the visit picks it, and `shown` stamps its
  day again once the last line has been on screen. While anything is unshown, `view` holds back what the scene changed: new
  questions, stores and the goal show as they were until the player reaches the end (`game/show/before.py`). `Scene.moved`
  says how much to hold back in each store, and is what the end of the scene shows (SC14). An action that depends on them is
  refused until then.
- **A scene opened by another in the same visit waits for the next, unless it is `at_once` (EN15, EN17).** `Progress` holds
  `picks`, the scenes chosen as the visit began. It goes through `Told` and back into `arrive` and isn't saved. A picked
  scene's `when` is read again as its turn comes. If it has ended, the scene isn't played and waits on, and nothing takes its
  place (ruling 319). `lands` and the limit on waiting scenes aren't looked at again, and a scene in `Story.unshown` has happened already.
- **A scene's line that prints what the scene gave** is filled as the scene starts: its sets apply first, then its gives and
  takes are read, then the words.
- **One seed, in the save.** `run` and `dawn` are given it. A card's roll is made from the seed, the card and its try.
- **An effect that fires on something the story does**, such as an answer or a scene, comes back in `Told.asks`. The economy
  fires the rest itself.
- **The sheets' `of`, `scope`, `for` and a crew's `per` words reach targets through data, not code.** `content/reset/sheets/targets-*.jsonl`
  says what each word stands for, the compile step reads it (`design/targets.py`), and every word comes to one closed set,
  `design.effects.Target`. `of` and `scope` are kept apart, as `reaches` and `within`, because some rates name one person in
  each.
- **Hushes (EN12).** `StateDef.hushes` is the hushing state's stretch. The compile step puts "that state doesn't hold" in
  `Beat.hush` for every scene of an earlier stretch, by `Stretch.order`, apart from `when`, because a result still waits for
  a scene that is only hushed (EN22). `waits:` reads both. A talk line has every hush joined to it.
- **A store over its cap** (`Held.over`, `economy/shares.py`) takes nothing in. A card that takes something to fill it stands
  still while its hands go on, and what comes in goes to the open piles or is lost.
- **A floor stops** costs, card inputs, fired rates and dawn moves. A scene's `Move` goes under it, and so does a rate with
  `past_floor`.
- **A stretch that has opened stays open, and the same goes for its end.** The compile step joins `Fact.OPENED` with the stretch's id
  to what belongs to the stretch, never the `opens` tree. The story tests `Stretch.opens` until it first holds, and the save
  keeps that it has. `closes` is read live.
- **Dawn is fixed at `new_save`** from the player's time zone, then every 86,400 seconds. Clock changes and a move of time
  zone don't shift it.
- **Two counts of days.** `Calendar.dawns` is the real one and says when the next dawn is and how long somebody was away.
  `Calendar.days` is the story's: every `Since` and every `days:` uses it. They differ only after the ending, when `days` waits on
  the day of a turn that nobody has looked in since (EN66, EN147).
- **An open page isn't a visit.** After a dawn, a page that only reads the save begins none. The first action does.
- **The save's text is written from its types**, every field each time, defaults too, and loading refuses a field that is missing or
  unknown. After the release (`game/versions.py`, `RELEASED`) any change to those types needs a numbered step, a new field
  with a default included, and `python -m tests.game.kept_saves --write` keeps a save and the shape of the new format. A default
  that is left out of the text would change old saves when the default changes.
- **An action sent twice is known by its count and a short mark of the last action**, so a page whose answer was lost can send
  it again. It is `Done` and changes nothing. Any other old count is `STALE`, and the page draws the view that comes with it.
- **What the page keeps is `Save.page`**: what was opened, read or dismissed, and the last visit's words. No rule reads it and it
  isn't an action, so two devices can't undo each other's. A reply stays until `look` says it was on screen.
- **The view holds no empty text.** A missing word is `None`, or the thing that would carry it is left out (ruling 387). An
  answer with no line for its button or text is an error (ruling 389).
- **Saving a town takes no lock.** A request reads the row, works with no connection held, and writes only if the row is
  still the one it read; if not, it starts again (`saves/towns/service.py`). The view is made after the commit.
- **Amounts are exact.** `Fraction` in records, integer engine units in the save. The sheets are to write an exact third as a
  string such as `"2/3"`, which `Fraction` parses; the compile step must take both that and a number.
- **The economy hands back at every dawn and every finished stage.** Item E11 (issue 1058) measures it against EN79. It
  changes if a late save sixty days away takes more than a few seconds and a profile puts the time in the handing back
  rather than in the events. `run` would then be told which names the story reads, and pass dawns and stages that change
  none of them without returning.

## Rejected

- New layers inside `engine`: it may import nothing.
- One package for both layers: a scene could move a store with no record of it.
- The story as a callback inside the economy's loop: hides the order of effects.
- Economy state held as story states: about two thousand untyped names.
- Replaying a log: slow returns.
- Conditions compiled to Python: nothing could list what one reads.
- The old game's `Order`, `Card`, `Modifier` and `Save`: most fields would be unused.
- Floats or basis points for amounts: two thirds must be exact.
