# The reset build: shapes

Item L0 (issue 1029, part of 949). The types are in `app/ashfall_app/{design,economy,story,game}`; this note has what they
can't say. Requirements are `content/reset/requirements/engine.md` (EN) and `screen.md` (SC); field meanings are
`content/reset/sheets/format.md`. Items, cards and people are named by id only.

## Modules and allowed imports

| Package | Holds | May import |
|---|---|---|
| `engine` | what it held before | nothing else in the app |
| `design` | ids, conditions, effects, records, the catalogue and its compile step | `engine` (ids) |
| `economy` | stores, cards, mixes, people's time, danger | `design`, `engine` |
| `story` | states, scenes, questions, marks, lines, seasons | `design`, `engine` |
| `game` | the save, actions, the loop, the view | `design`, `economy`, `story`, `engine` |

`economy` and `story` never import each other. They meet in `game`, and each reads the other only through
`design.conditions.Facts`. Later, `api`, `saves` and `jobs` import `game` and `design` alone.

The four new packages are pure: `app/tests/gates/test_boundaries.py` holds their edges and the list of stdlib modules they
may import, so no clock, disk or unseeded chance gets in.

## What becomes of `engine`

- Used as is: units, segments, ids, `StoreState`, `Pause`, `Mix`, threshold conditions and latches.
- The method is kept and the code is not: event order, the firing cap, rebuild, the modifier stack, the forecast.
- The rest goes when the old game is removed (item Z4).

## Entry points

- `design.compile.build.compile_sheets`: the sheets' text to a `Catalogue`. Only `app/tools/compile_sheets.py` and tests call it.
- `catalogue_file.load_catalogue`: the compiled file to a `Catalogue`. It stands outside the four packages because it reads the
  disk.
- `game.api`: `new_save`, `advance`, `visit`, `act`, `look`, `view`, `forecast`, `party`. What `view` and `party` give is in
  `game.screen`.

Nothing outside the four packages calls anything else in them.

## The catalogue file

`python -m tools.compile_sheets`, from `app/`, compiles `content/reset/sheets` to `ashfall_app/build/catalogue.jsonl`, which git
ignores. `app/Containerfile` does the same in a stage of its own, with the sheets as the build context named `sheets`; the
image holds the file and no sheet, and a sheet that doesn't compile fails the build.

`design.codec` writes and reads it. The first line is a header. After it each distinct record, tuple or mapping is one JSON
row, which points at the rows above it, so a condition that thousands of lines share is written and held once. The header
has a digest of every type the catalogue can hold, taken from the types themselves: a file written under other types is
refused. Raise `CATALOGUE_FORMAT` when a field comes to mean something else and its type stays the same.

## The loop

- `economy.steps.run` goes no further than the next dawn, and stops when a card's stage finishes. It takes the save's seed and
  returns `Finished` with the roll already made.
- `story.steps.card_done` applies the sets and marks and returns `asks`. `game` hands those to `economy.steps.apply`.
- At a dawn: the calendar, then `story.steps.turn`, then `economy.steps.dawn`. What the bill set comes back in `Step.sets`, and
  `game` gives each to `story.steps.put`.
- A visit calls `story.steps.arrive` until `more` is False, applying the asks between calls and handing each call the
  `Progress` that the last one gave. `game` writes what the asks moved, `Step.moved`, on the scene.
- Once the visit is told, `game` sends the economy `RaidsTold`, and `CardsShown` for the cards on screen.
- `story.steps.shown` takes a scene off `Story.unshown` when its last line has been on screen.

## Three traces

**An answer with a cost.** `GiveAnswer` goes to `act`, which visits first. If the stores are short it gives
`Refusal(SHORT)` and keeps no change. Otherwise `story.answer` returns `Told.asks`, `economy.apply` takes the cost, and `act`
gives `Done`.

**A card with a roll while the page is closed.** The trip has a `back_at`. `run` reaches it, `odds` and `roll` decide the
outcome, and `Finished` goes to `card_done` as a `Finish`, kept in `Story.owed`. `advance` gives `Advanced`; nothing is said
until the next `Visit`, which tells it in `ended`. A card that
hurts or kills sets `CardState.held` instead and waits for a visit (EN51).

**A visit after ten days.** Ten dawns run. `arrive` gets `Arrival(away=10, just_back=True)` and plays, in order, coming
home, one scene, any `at_once` scenes, then talk.

## Rulings

- **A closed page in the middle of a scene (SC7).** A scene's sets, gives and takes apply when the visit picks it. It is kept
  in `Story.unshown` and replayed in the same versions. `seen:` holds as soon as the visit picks it, and `shown` stamps its
  day again once the last line has been on screen. While anything is unshown, `view` holds back what the scene changed: new
  questions, stores and the goal show as they were until the player reaches the end. `Scene.moved` says how much to hold back
  in each store, and is what the end of the scene shows (SC14). An action that depends on them is refused until then.
- **A scene opened by another in the same visit waits for the next, unless it is `at_once` (EN15, EN17).** `Progress` holds what
  had been seen, and which scenes could play, as the visit began. It goes through `Told` and back into `arrive` and isn't saved.
  The second set is needed because a scene can open another by setting a state, with no `seen:` in the follower's `when`: 199
  scenes that land on a visit read a state that another scene sets, and name no `seen:`.
  A picked scene's `when` is read again as its turn comes. If it has ended, the scene isn't played and waits on, and nothing takes
  its place (ruling 319). `lands` and the three aren't looked at again, and a scene in `Story.unshown` has happened already.
- **One seed, in the save.** `run` and `dawn` are given it. A card's roll is made from the seed, the card and its try.
- **An effect that fires on something the story does**, such as an answer or a scene, comes back in `Told.asks`. The economy
  fires the rest itself.
- **The sheets' `of`, `scope`, `for` and a crew's `per` words reach targets through data, not code.** Each phrase already has
  a target in the design session's scope files (`scopes.jsonl`, with `scopes-final.jsonl` over it, the newer winning). Item
  L3 brings them into the repo, with the word `face` that two crews' `per` has. Every word comes to one closed set,
  `design.effects.Target`. `of` and `scope` are kept apart, as `reaches` and `within`, because some rates name one person in
  each.
- **Hushes (EN12).** `StateDef.hushes` is the hushing state's stretch. The compile step joins "that state doesn't hold" to the
  `when` of every scene and line of an earlier stretch, by `Stretch.order`, so nothing looks for it at run time.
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
- **What the page keeps is `Save.page`**: what was opened, read or dismissed, and the last visit's words. No rule reads it, it isn't
  an action, and it only adds, so two devices can't undo each other's.
- **Amounts are exact.** `Fraction` in records, integer engine units in the save. The sheets are to write an exact third as a
  string such as `"2/3"`, which `Fraction` parses; the compile step must take both that and a number.
- **The economy hands back at every dawn and every finished stage.** Item E11 (issue 1058) measures it against EN79. It
  changes if a late save sixty days away takes more than a few seconds and a profile puts the time in the handing back
  rather than in the events. `run` would then be told which names the story reads, and pass dawns and stages that change
  none of them without returning.

## Open

- **A scene's own line that prints what the scene gave.** Its numbers are filled as the visit picks it, before anything has
  moved. No type settles which comes first. Items L1 and G4 say whether such a line exists.

## Where each requirement lives

Module names under a package are where the owning item puts the work; most don't exist yet.

| Module | EN |
|---|---|
| design/compile | 1 2 4 6 14 34 36 77 106 154 |
| design/conditions | 7 8 23 |
| design/parse | 7 |
| design/evaluate | 7 |
| design/facts | 8 9 |
| design/sets | 10 |
| design/circles | 8 23 |
| design/effects | 3 5 93 95 127 128 |
| game/save, game/codec, game/versions | 76 |
| game/counts | 78 |
| game/calendar | 11 66 147 |
| economy/loop | 51 79 |
| economy/measures | 13 82 86 155 |
| economy/stores | 35 55 56 57 112 115 116 124 125 |
| economy/mixes | 52 53 81 97 110 136 139 |
| economy/skills | 60 61 62 |
| economy/arcana | 84 |
| economy/cards | 20 37 38 39 50 65 96 105 109 138 |
| economy/people | 41 45 120 121 152 |
| economy/parties | 42 43 44 46 91 92 98 101 102 103 104 |
| economy/odds | 47 48 49 107 108 |
| economy/trade | 88 89 90 94 99 100 111 131 |
| economy/chain | 58 59 113 114 122 |
| economy/fuel | 87 117 118 119 123 126 129 130 |
| economy/carts | 70 132 133 134 135 137 143 144 145 150 151 |
| economy/bill | 64 83 |
| economy/raids | 67 68 69 85 140 141 142 |
| economy/forecast | 54 |
| story/fixed | 9 |
| story/states | 10 40 |
| story/scenes | 12 15 16 17 18 19 21 22 |
| story/returns | 24 25 26 |
| story/questions | 27 28 29 30 31 32 33 |
| story/seasons | 63 66 146 147 148 149 153 |
| story/lines | 71 72 73 74 75 80 156 |
| story/fading | 157 158 |

## Rejected

- New layers inside `engine`: it may import nothing.
- One package for both layers: a scene could move a store with no record of it.
- The story as a callback inside the economy's loop: hides the order of effects.
- Economy state held as story states: about two thousand untyped names.
- Replaying a log: slow returns.
- Conditions compiled to Python: nothing could list what one reads.
- The old game's `Order`, `Card`, `Modifier` and `Save`: most fields would be unused.
- Floats or basis points for amounts: two thirds must be exact.
