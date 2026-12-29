# The content reset: the design

**Spoilers throughout.** This is the design of the whole game as it will be after the content reset (#949). Nothing here is in the game
yet. Until the build lands, the shipped game still follows `content/spine.md`, `content/beats.yaml` and the bible; where this folder and
those files differ about the new game, this folder wins.

- `path/`: the story in play order, one file a stretch, from `act-1/i-1.md` to `act-5/v-6.md`, then `act-5/the-close.md` and
  `act-5/after-the-ending.md`. Start with `act-1/the-arc-in-one-page.md`; `act-1/words-and-ids.md` explains the ids.
- `cast/`: who everyone is (`roster/`), how they speak (`voices.md`), and what was decided about them (`ledger.md`).
- `numbers/`: the paper calendar and the units the sizes are counted in. Every size marked "starting size" is a sum on paper.
- `sheets/`: the build sheets, one folder a stretch, written from `path/`. `format.md` and `format-build.md` say what each file holds, and
  `tools/reset_sheets/sheets.py` checks them or plays them as a story. Where a sheet and the path differ, the sheet wins.
- `requirements/`: what the build must make true, each with the part of the design it serves: `engine.md` (state, rules, saves, time) and
  `screen.md` (scenes, questions, the stores, the town picture, sound) and `work.md` (cards, places, the mix editor). These replace every older simulation, pacing and engine requirement.
- `rulings/`: the decisions the rest cites. `standing-rulings.md` holds S1 to S23, `r1.md` to `r5.md` the review rounds,
  `lgio.md` the read for odd play (GA, GB), `last-act.md` CL1 on, and `returning-choices.md` which choices come back and where.

Working names used in the text, and where they are now: `path-v1.md` is `path/act-1/`, `act-2.md` to `act-5.md` are the folders of the same
number, `sort.md` is `rulings/standing-rulings.md`, and `math/calendar.md` is `numbers/calendar.md`. Review logs, the paper
math and "Applied" lists are not kept here, so a citation of them is history and leads nowhere.
