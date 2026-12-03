# Adding content: the checklist

Read this before changing anything in a chapter's data (a day toml in `app/ashfall_app/rules/days/`, `content/beats.yaml`,
a store, card, trigger, offer, person, aim, line or scene state). Each item below is something a past change missed and
a later PR had to fix, most-missed first. Where a gate catches it, the gate is named. The rest are on you to check, so
check them.

## Before you push

1. **Docs in the same change.** If you add or change a system, put its `docs/systems.md` row change, its decision-file
   paragraph and any `app/ashfall_app/api/contract/` text in your `doc-delta.txt`; the orchestrator applies it
   before merge. No gate requires the row, and this was the most-missed item (14 follow-up PRs).
2. **The scene shows it.**
   - An outcome that joins, leaves or sets a person doing something carries `whereabouts` (gated:
     `app/tests/scene/test_scene_people.py`).
   - A finishable build has a scene state or a `NO_SCENE` entry (gated: `app/tests/scene/test_scene_shown.py`).
   - A card carries `site`: the scene layer its work is done at, or `no_site` and why (gated, none held, so a card without one fails at once:
     `app/tests/scene/test_scene_sites.py`). A card and its `twin_of` name the same one.
   - A person's lane carries `by_day`: the card of theirs or their crew's whose site they stand at while idle by day,
     or `at_fire` or `off_scene` and why (gated: `app/tests/scene/test_scene_day.py`; a lane with none fails). A card named there needs a layer `site`, and the scene's table (`tools/scene/cast/people_day.py`) names the same
     layer.
   - A hands card worked anywhere but at the camp fire is listed in `AWAY` in `tools/scene/cast/player_away.py`, so the player leaves the fire
     while it runs (gated: `app/tests/scene/test_scene_player_away.py`).
   - **Not gated:** when you remove or rename a card, store or group id, grep `tools/scene/` (poses, layers,
     conditions), lessons, journal subjects and aims for it. A folded crew's card stayed in a pose condition once.
   - Render new scene states headless by day and night and look at them.
   - **Any change that adds or moves a scene layer renders the whole composite** at the affected chapter ends, by day and
     night, and looks at it as a player would: crowding, builds the camp has outgrown, props away from their purpose, idle
     people. The new layer alone looking right has shipped a scene that did not make sense as a whole. Not gated.
   - `front` does not lift a layer over screen-blended lights: `output.composite` stacks the glows over the front pass
     too. A speck that must read dark on a lit window goes in the ungraded pass, after the light, and in `depth.OVERLAY`
     (`tools/scene/audits/depth.py`).
3. **Read the readouts for the chapter you touched** once CI has played it: the largest absence, decide counts, cap
   loss and beat landings in `app/tests/readouts/`. These are readouts that never fail, so only a reader catches a
   week with nothing to decide or four beats landing together (nine past misses).
4. **Every answer keeps a lasting consequence** (a sourced modifier, an unlock something reads, a tally or an `echo`),
   and a one-off store is never set against a lasting change (`docs/decisions/principles.md`). The first half is gated
   (`app/tests/held/answers.json`); the one-off-against-lasting half is not.
5. **A promise is broken only by a choice, never by a clock** (`docs/decisions/principles.md`). An answer that gives
   the player's word over work long enough for a dilemma to show while it runs is marked `promise = true`; a quick job
   the answer queues is not one. Only a marked answer may be named in a dilemma's `tests`, and every marked answer
   not yet tested is held in `app/tests/held/answers.json`.
6. **The next step is on screen with how far along it is.** Whatever holds the next beat, including a hidden store a
   trigger feeding the beat waits on, shows as the goal with its value (`app/tests/rules/content/loading/test_goal_defs.py`). An aim
   whose step is done gives way. A beat waiting on a fight card's `fought` tally that no card outcome also makes is not
   carried on screen: gate it on the card's `card_count` instead (`t_w4`, `t_deep_walked`).
7. **Groups and twins.** A town card says its `kinds` (`[]` when it is not crew work): each crew of one of those kinds takes it, and a crew is never
   listed in `lanes` (`check_crew_work`). A new job of a kind needs no edit to the crews: an outcome that unlocks a person's copy of the card also unlocks each crew's copy that exists in that chapter (`with_crew_unlocks`), so name only the person copies. A crew copy no outcome reaches comes with its crew's join. A trip's town twin adds the
   same to a shared tally (`check_player_only`). Town view rows and crew sizes are a readout
   (`app/tests/readouts/rules/town.txt`): read it. Moving people: rebase a copy of the owner's save under the branch and
   check the hand-over fires once and nothing goes negative (`app/tests/rules/content/loading/test_hand_over_rebase.py`).
8. **Every tapped card has its own upside text.** A missing `upside_key` is gated; two cards sharing one is not.
9. **Nothing is named before it exists.** A line, chip or offer must not mention a thing the player can't have yet on
   some route (stores and actions are gated by `unlock_order_checks`; text is not). A `{<role>}` slot is gated:
   `cast_checks.py` refuses it in any text that is not the casting outcome's own lines, a later label, or an owner gated
   on a feature of that role.
10. **Every line reads alone.** A line, aim, upside or action label can show with nothing written before or after it,
    so a he, she, him or her in it points at someone that same text names: their `{<lane>}` slot, their name, or the
    word the content uses for them before they are named ("the man"). Swap the pronoun for the name; don't add a clause
    of context. A label or card shown beside a person uses no pronoun that points at someone else. Not gated: the
    `pronouns` readout (`app/tests/readouts/rules/pronouns.txt`) lists each such text with a pronoun and no one in it.
    It cannot see a pronoun that points at the wrong one of the people a text names, so read for that yourself.
11. **Spoilers.** Commit messages, PR text, test names and readout text name beats, lines and offers by id, never by
    what happens. A squash merge keeps the branch's commit messages, so they count as PR text. Nothing checks this.

## Mechanical steps

- A loader pass that expands an authored field goes in `app/ashfall_app/rules/expand/expansions.py::with_expansions`, so
  `app/tests/rules/play/variants/edited.py` sees the same content (`app/tests/rules/content/loading/test_edited_merge.py`).
- Regenerate `app/client/fixtures/cases/real_chip_cards.json` when a card, chip or store changes; its test
  (`app/tests/api/cards/test_rule_chip_cases_wire.py`) runs in CI, not in `gates.sh`, so run it.
- A new day goes on the end of `rules/days/order.toml` (or in `IN_WRITING` in `rules/chapter_files.py`), with its
  `content/beats.yaml` ids and `content/decisions/` rows; `CHAPTERS` is `DAYS` then `CLOSING` (prestige and its pays),
  and every older rebased rules build follows from that order (`tests/weektwo/rebased.through`; name the new day with
  `chapter_files.day`, not a new constant). A chapter's file sits in `days/week_<n>/`.
  - Each new day also adds a `chapter-saves-link-<n>` job to `.github/workflows/ci.yml` (its `rank<n>` output, the job,
    and the `needs` and full-run lists that name the last link) and raises `RANKS` in `tools/saves_plan.py` by one:
    `tests/tools/test_saves_plan.py` plans six chapters more than ship, so the plan fails one rank short even while
    today's chains fit.
- Its play is a row at the end of `tests/weektwo/chapters.toml` (its days, its `beats.yaml` blocks, its moves file and
  function, its push routes), and its moves go in a file of their own. Nothing every chapter's play reads changes
  (`routes.py`, `keys.py`, `chapter_files.py`), so every earlier chapter keeps its saved end and the pull request plays
  only the new chapter (`tests/weektwo/saves/test_chapter_added.py`). Moves appended to a week's existing file re-key
  that file's chapters; an edit the new day's toml makes to an earlier entity (a cast pick, a held entry) re-keys from
  the chapter that entity is through.
- Its checks are a row at the end of `tests/weektwo/checks/chapters.toml` (the beats it lands, the report's hours, the
  cures beat, its shards and which of them are nightly-only, where its readouts run, and `edge_told`, the triggers the
  past-edge check reads as its control while the chapter is the last; `day_parts` and `two_am_parts` where its calendar
  count or its 2 AM replay is past one test's timeout whole), and its tests are a module of its own under
  `tests/weektwo/chapters/`. That module reads the fixtures every chapter gets (`<chapter>_route`, `<chapter>_counts`,
  `<chapter>_cures`, `two_am_<chapter>_run`, `rebased_<chapter before>`) and takes its routes from `verdicts.PUSH`, its
  span from `verdicts.CHAPTERS`, the rules before it from `rebased.old_rules` and its play from `routes.from_saved`. Add
  nothing to the conftest, `verdicts.py`, `rebased.py`, `report.py`, `routes.py`, the readouts, the rule-subject walk or
  `tools/weektwo_shards.py`, and leave the chapter before's module alone: the goals, inputs, pacing and past-edge checks
  move to the new last chapter by themselves. The pull request then plays only the new chapter's shards
  (`tests/weektwo/saves/test_chapter_checks_added.py`).
  - A new day's readings row in `tools/ci_costs.json` copies the newest measured or rewritten row, and
    `estimated.basis` says which.
- A trigger that opens a card taking a store some other trigger unlocks must require that store's unlock
  (`subject_kind = "unlocked"`, `unlock_kind = "store"`), even when both triggers wait on the same feature: the
  unlock-order check (`rules/checks/cards/unlock_order_checks.py`) follows a trigger's own waits, not a sibling's.
- An uncapped card that takes a store and is meant to make nothing (a count a later cast reads) is refused as a bare
  sink (`stake_checks.py`) unless its outcome pays something: give it a tally store it adds to, rather than a stake it
  does not have.
- A card's face draws a clock require only as the card's only precondition (`rules/checks/cards/face_checks.py`). When
  the card also waits on a beat, put that beat's feature in the `requires` of the trigger that shows the card, not on
  the card.
- A town card whose `requires` names a cast feature with `{lane}` may list only that role's candidate lanes: a crew or
  an uncast lane has no `<role>_<lane>` feature, and the loader refuses it as unknown. Put those lanes in a second
  `[[town_cards]]` entry with the same id pattern and no such require (`{lane}_go_down` in `day_forty_four.toml`). The
  role's cast entry names those lanes in its own `lanes` field, which is what keeps another person from being cast.
- A pool a card takes and no card makes (one a trigger, a standing action or a fight fills) states `one_time = true` or
  `one_time = false` on its `[[stores]]` entry, and the loader refuses it unset; decide it from what fills it, never
  by default. A pool filled once and never again is `true`: its cards move to Completed
  once it is empty while mixes holding them run on. Never retire such a card by a trigger: a retired card greys every
  hands mix holding it (`app/ashfall_app/rules/checks/world/once_checks.py`).
- A work entry is a rate: "a quarter less time" is `amount_bp = 13333`, never 7500 (7500 is a quarter slower).
- A new working is a `[[workings]]` row in its chapter (its axes; a declared cost must equal the computed one); a new
  kind pair or link is a row in `app/ashfall_app/rules/working_rules.toml`, never a hand-priced card.
- A new gate goes in `app/tools/gates.sh` **and** the "Structural gates" table in `docs/engineering.md` (via
  `doc-delta.txt`).
- A held-list entry that gains its field leaves the list in the same change; a count is never raised.
- A `requires` reads only an unlock, never a card count or a store: read a build's completion through a trigger that
  unlocks a feature once it holds.
- A store granted by a trigger counts as used up only once every trigger granting it has fired (`api/goals/sources.py`),
  so a later `after_time` grant leaves the cards that need it with no shown source until then. Refill a store at a
  turn through a standing on a one-item pool instead.
- A drain that costs a chip store stops for good once that store runs dry (D-221), even if the store fills again. So
  when a season's pool still feeds its chip store at the turn, drain the pool first and start the chip store's drain
  only once the pool is spent (a trigger on the pool at 0 grants the drain's one-item pool and unlocks it). Draining
  both together leaves the chip store stuck above 0 (measured on day forty-three's turn).
- Run the full unit shards (`python -m tools.shards a|b|c|d` from `app/`) and `app/tools/gates.sh`.
- Readouts: never replay locally. A pull request plays the chapters it touches; pull its readouts with
  `python -m tools.readouts_pull <run-id>` and read the diff before committing.
