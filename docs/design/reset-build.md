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

- `design.catalogue`: `compile_sheets`, `load_catalogue`.
- `game.api`: `new_save`, `advance`, `visit`, `act`, `view`, `forecast`, `odds`.

Nothing outside the four packages calls anything else in them.

The image is built from `app/`, and `content/` is outside it. Item L1 writes the compiled catalogue under `app/` before
the image build.

## The loop

- `economy.steps.run` goes no further than the next dawn, and stops when a card's stage finishes. It returns `Finished` with
  the roll already made.
- `story.steps.card_done` applies the sets and marks and returns `asks`. `game` hands those to `economy.steps.apply`.
- At a dawn: the calendar, then `story.steps.turn`, then `economy.steps.dawn`.
- A visit calls `story.steps.arrive` until `more` is False, applying the asks between calls.
- `story.steps.shown` takes a scene off `Story.unshown` when its last line has been on screen.

## Three traces

**An answer with a cost.** `GiveAnswer` goes to `act`, which visits first. If the stores are short it gives
`Refusal(SHORT)` and keeps no change. Otherwise `story.answer` returns `Told.asks`, `economy.apply` takes the cost, and `act`
gives `Done`.

**A card with a roll while the page is closed.** The trip has a `back_at`. `run` reaches it, `odds` and `roll` decide the
outcome, and `Finished` goes to `card_done`. `advance` gives `Advanced`; nothing is said until the next `Visit`. A card that
hurts or kills sets `CardState.held` instead and waits for a visit (EN51).

**A visit after ten days.** Ten dawns run. `arrive` gets `Arrival(away=10, just_back=True)` and plays, in order, coming
home, one scene, any `at_once` scenes, then talk.

## Rulings

- **A closed page in the middle of a scene (SC7).** A scene's sets, gives and takes apply when the visit picks it. It is kept
  in `Story.unshown` and replayed in the same versions. Its `seen` day is stamped by `shown`, once the last line has been on
  screen. While anything is unshown, `view` holds back what the scene changed: new questions, stores and the goal show as
  they were until the player reaches the end. An action that depends on them is refused until then.
- **Scope and `of` words reach targets through data, not code.** Each phrase already has a target in the design session's
  scope files (`scopes.jsonl`, with `scopes-final.jsonl` over it, the newer winning). Item L3 brings them into the repo.
- **Dawn is fixed at `new_save`** from the player's time zone, then every 86,400 seconds. Clock changes and a move of time
  zone don't shift it.
- **Amounts are exact.** `Fraction` in records, integer engine units in the save. The sheets are to write an exact third as a
  string such as `"2/3"`, which `Fraction` parses; the compile step must take both that and a number.
- **The economy hands back at every dawn and every finished stage.** Item E11 (issue 1058) measures it against EN79. It
  changes if a late save sixty days away takes more than a few seconds and a profile puts the time in the handing back
  rather than in the events. `run` would then be told which names the story reads, and pass dawns and stages that change
  none of them without returning.

## Open

- **A scene that follows another in one visit.** Many beats name `seen:` of an earlier beat. Under the SC7 ruling that is
  not true until the page reports the end, so the follower is either picked by a later call or the picker counts unshown
  scenes as seen. The item that builds scene picking needs an answer first.
- **What holding back needs.** `Scene` keeps lines, not what its asks moved. A take stops at what is there, so `game` has to
  record what `apply` did for `view` to show stores as they were.
- **`per` on a crew.** Two cards give `slots` for each `face`. `ByCrew.per` carries the word; format.md doesn't define it,
  and it needs a target as `of` and `scope` words do.

## Where each requirement lives

Module names under a package are where the owning item puts the work; most don't exist yet.

| Module | EN |
|---|---|
| design/compile | 1 2 4 6 14 34 36 77 106 154 |
| design/conditions | 7 8 23 |
| design/effects | 3 5 93 95 127 128 |
| game/save | 76 78 |
| game/calendar | 11 |
| economy/loop | 51 79 |
| economy/measures | 13 82 86 155 |
| economy/stores | 35 55 56 57 112 115 116 124 125 |
| economy/mixes | 52 53 81 97 110 136 139 |
| economy/skills | 60 61 62 84 |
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
| story/states | 9 10 40 |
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
