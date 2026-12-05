# Engineering

How the code is built and shipped. habits is an earlier agent-built app by the same owner; each rule below
is something it started the other way and later had to undo, so here it holds from the first line of code. Game
design is in `decisions/`, indexed by `decisions.md`.

## The pipeline

Every change reaches `main` through a pull request (`gh pr create`), and branch protection requires the `ci-ok` job,
which fails unless every job the run was meant to run passed. `.github/workflows/ci.yml` runs on every pull request
and every push to `main`. Its `changes` job sorts the run: a pull request that changes only `docs/`, top-level
Markdown or `LICENSE` runs `docs` (the citation tests and the household-names guard), and anything else runs the
per-PR set: `tests` (four shards, on a `postgres:18.6` container, production's version), `shards-cover`,
`playthrough-smoke` (the opening's representative routes), `engine-bench`, strict `pyright` and
`client`, while `app-image` builds `app/Containerfile` beside them. A pull request also plays the chapters it touches (`slice` decides, `app/tools/pr_plan.py`;
`playthrough-slice` plays): a chapter is touched when its own files changed from the base's (its day toml, the file its
moves live in, week one's own code) or its row of the checks' table did (`app/tests/weektwo/checks/chapters.toml`, which
holds what a chapter's checks, readouts and shards read and its play does not, and is in no key), and each touched
chapter's tests play on from the last nightly's saved end of the chapter before it. A changed week-two test file plays the
shards its tests are in, read from one collection of the checkout (`pr_plan.file_shards`); a changed conftest plays every
shard. `playthrough-slice` runs one job per week-two shard of a touched chapter
(`weektwo_shards.shards_of_chapter`), with a 6-minute timeout: the 10-minute critical path in `tests/tools/test_ci_budget.py` less
`changes`, `slice` and `ci-ok`. `slice` restores the last nightly's saves and plans the smoke instead when a shard's
saved end of the chapter before is missing, saying why in the job summary. Shards whose wall time (the sum of the builds and heavy calls of their longest xdist
loadgroup, not their slowest play), plus setup and 10% margin, is over 6 minutes are named in their chapter's row of the checks' table (`nightly_only`), which
`weektwo_shards.NIGHTLY_ONLY` collects, and play only in the full run; a pull request
touching only those plays nothing of week two. A shard leaves that set by being split or made cheaper, never by a
longer timeout. A new chapter's shards may be placed there by an earlier chapter's measured shape before any run has
measured them; its row says which, and the first nightly gives their wall time. A change to what every chapter reads (the engine, the
opening's loader and shared data, the part of `content/beats.yaml` no chapter's row owns, the shared play code, which is
what `tests/weektwo/routes.py` imports, followed), to week
one, or a base without keys, gets the smoke instead: the day-eight plays of the push routes, from the start
(`@pytest.mark.smoke`); a change every chapter reads, or week one's, also plays the `WHOLE_GAME` shards (`makers-typical`, `makers-sharp`, `makers-whenever`, `tools/weektwo_shards.py`) from the start, so their readouts are read before merge, in `playthrough-whole-game`: one job per shard, each a single route's play, that waits on `changes` alone and decides for itself (`whole_game` in `tools/pr_plan.py`), with 8 minutes, the 10-minute chain less `changes` and `ci-ok`. Played from the start a route's chain plus readout overran the 6 minutes of a job after `slice`, and the three routes in one job reached the 8. A change only the checks read (`keys.checks`: a check, a counter, a
readout) slices every chapter, each test reading the chapter's own saved end under the base's key, which no such change
moves.
 The whole-game playthroughs (`playthrough`, `chapter-saves*`, `playthrough-week-one`,
`playthrough-week-one-saved`, `playthrough-week-two-*`, `publish-ends`) are the full run: nightly on `main`, on a manual
dispatch, and on a pull request labelled `playthroughs`, which is an opt-in and not part of any writer's routine. The label is for a change to the engine or to what every
chapter reads (the loader, shared data, `content/beats.yaml`, the shared play code): a chapter's own toml or moves, a
check, a counter, a readout or a test is played by the default pull request. A chapter's key covers only what its play
imports (`app/tests/weektwo/keys.py`), so a check or readout re-keys nothing; on the full run a kept end is replayed and
held to its save only on the nightly (`ASHFALL_RECHECK`), so a labelled pull request pays only for the chapters whose
key moved. A red
nightly holds the next release: `release` holds only while the last completed nightly on `main` failed or was cancelled
(a failed test or a failed refresh push), and not only on time limits: it saves each failed or cancelled job's log and
annotations, and `app/tools/nightly_verdict.py held` releases when every such job failed only on a pytest-timeout or the
job execution limit. A failed assertion, a failure with no pytest summary, an unreadable log, or a failed run with no
failed job still holds. A readout that differs never fails a job on any event: each readout job records which
readouts changed (`.github/actions/readout-verdict`), `ci-ok` turns those into `drift` (`app/tools/nightly_verdict.py`),
and when the nightly's full run is green and `drift` is true, `refresh-readouts` pulls them and opens one pull request
from a branch named for the run
(`bot/readout-refresh-<run id>`), closing any older refresh pull request: GITHUB_TOKEN may not update a branch in a way
that changes workflow files, so a force-push over an older branch fails once main's workflows have moved. That pull
request is made with GITHUB_TOKEN, so it runs no CI until the orchestrator closes and reopens it. Otherwise dispatch Nightly on
`main` once it is fixed, and re-run the held job when it is green. A pull request builds the
image and pushes nothing. On `main` the image is pushed by
digest alone, and once `ci-ok` is green `release` tags that digest `dev` and `main-<sha8>-<commit ts>`, so the deploy
waits for green; commit timestamps may not go backwards, because the tags are ordered by string, and `release` refuses
a commit older than its parent. Publishing a GitHub release tags the same image `<version>` and `latest`
(`.github/workflows/container-release.yml`). The nightly run (`.github/workflows/nightly.yml`) is the full run plus
`tests-deep`, the deep Hypothesis profile and every route and seed; its reds are real breaks on `main` and are fixed
the next day.

Images go to two registries, `docker.io/<DOCKERHUB_USERNAME>/ostmere` and `ghcr.io/<owner>/ostmere`, named once in the
workflow's `DOCKERHUB_REPO` and `GHCR_REPO`. The repository needs one variable, `DOCKERHUB_USERNAME`, and two secrets:
`DOCKERHUB_TOKEN` (a Docker Hub access token with write access) and `OSTMERE_HOUSEHOLD_NAMES` (for
`app/tests/gates/test_household_names.py`); GHCR uses the workflow's own `GITHUB_TOKEN`.

Flux image automation picks the newest `main-` tag of `ghcr.io/egg82/ostmere`, writes it to the cluster repo, and rolls
the Deployment, whose migrate init container runs `python -m ashfall_app.db migrate` from the same image.
`ostmere.yggdrasil.pub` reaches it through the gateway inside the network and a tunnel outside it. The old host
`ashfall.yggdrasil.pub` still reaches both tiers and gets a 301 to the new one (`app/ashfall_app/old_host.py`).
Secrets live in the deployment's secret store, read by External Secrets, never in either repo.

Scene art is seeded onto the assets volume by hand, so after `release` a push to `main` runs `scene-art-drift`: it
compares the `source` digest in the manifest served live with the one `tools/scene/drift.py` computes from the pushed
sha's generator modules, and shows a warning (never a red run, never a reseed) when they differ or the manifest cannot
be read. `app/tools/seed_assets.sh` seeds every site named in `SITES` (kubeconfig contexts, required) in one run: the
first from `$ASHFALL_ASSETS` (refusing when its volume already holds more files in any kind), each later one by
streaming `tar` from the first site's running `web` pod into the cluster repo's seed Job (`JOB_MANIFEST`, required).
Each site's volume (`art/`, `journal/`, `audio/`, whichever exist) must match the source's file count and bytes per
kind or the run stops there with a non-zero exit; a later site whose namespace does not exist yet is skipped with a
warning. `KUBE_CONTEXT=<site>` seeds one site from the local tree, and `FROM_CONTEXT=<a> KUBE_CONTEXT=<b>` one site from
another's live pod, whose volume is the source of truth. The journal's page marks are made by `tools/pagemarks.py`
from the bought overlays into `$ASHFALL_ASSETS/journal/marks/` and seeded with the `journal` kind. The world map's
stamps are made by `tools/mapstamps.py` from the Widman 2.1 pack into `$ASHFALL_ASSETS/art/map/` and seeded with the
`art` kind.

After merging a pull request that changes a readout, the merging session runs `python -m tools.drift_judge --brief`
(from `app/`, `PYTHONPATH=.`) and gives its output to a fresh subagent as the brief, which judges the movement since
`app/tests/readouts/ANCHOR` against the owner's direction (`docs/design/drift-judge.md`). Nothing in CI runs it or
calls a model.

A readout that differs from its committed text is uploaded as a `readouts-new-*` artifact by the job that played it
(`.github/actions/readout-differs`, `app/tools/nightly_verdict.py report`). On a pull request or a push to `main` the job
stays green: the files and the pull command are listed in the job summary, and the orchestrator reads the diff before
merging. The step lists the readouts and
never fails the job, on every event. A failed test fails the job on every event.
`python -m tools.readouts_pull <run-id>` (from `app/`) copies a run's readouts into `app/tests/readouts/`.
Pull requests do not commit readouts and nothing refreshes them locally: the nightly refreshes main's in its own pull
request, so they lag by up to a day. A default pull request produces the readouts of the chapters it touches; tests that
read a chapter's own readings, rebased save or saved end are the full run's, so the `playthroughs` label (the full run:
every chapter from the last nightly's saves, replaying only the chapters whose key is new) is for a change whose wider
effect must be read before merge, not a routine step.

## Patterns

The aim behind every rule here, as in habits: **make bugs hard to create and easy to find.** That is what KISS,
small functions, narrow interfaces and named systems are for, and why the patterns books exist. This is a real game,
so they apply: Nystrom's *Game Programming Patterns*
(gameprogrammingpatterns.com: read the chapter, not a summary), the Gang of Four, and what has been built on them
since (ECS, data-oriented design). Use a pattern where it earns its place; judging the fit matters more than the
pattern.

- **Fit pass before a new kind of thing.** When an ask adds a system, something placed in the world, new data, or a new
  roll or schedule: what is it an instance of, which row of `docs/systems.md` already does that, and how do games usually
  solve it? Extend or combine; build new only when nothing fits, and say why. Its issue carries a
  "Fits into:" line. Tweaks to lines, art and numbers need no fit pass.
- **`docs/systems.md` is the inventory**: what counts as a system (behind the locator) and what is model, data or
  module, each row's question and pattern, and the engine's contract. Planned before the code; updated in the same
  change that adds, merges or retires a row.
- **The usual shapes here:** a discrete-event engine for the economy (`docs/systems.md`), not a fixed-step loop; Type Object and data files
  for content (a new monster is data, not a class); Command for player actions (replay, undo, a log); Event Queue and
  Observer to decouple systems; Double Buffer where readers must not see a half-written tick; Dirty Flag and caches for
  expensive derived state; Component when entities share behaviour across kinds; seeded randomness from one source.
- **Don't:** Singletons or module globals for shared systems (use the locator); god objects, or one object's fields
  shared across many mixins (habits' page `App` is 21 of them); inheritance trees for content kinds; behaviour
  decided by matching words in natural-language text (put a field where the text is authored).

## How code gets written

Agents write most of this code, and measured evidence says prompting doesn't stop agent code from eroding; only
structural checks hold (`docs/research/agentic-engineering.md`). So:

- **A rule that can be a gate is one.** Boundaries in `docs/systems.md` (the engine imports nothing but itself, no
  caller imports a system's implementation) are import tests in CI, not prose.
- **A gate checks structure, never the wording of prose**: paths, symbols, ids, headings and explicit fields, not a
  phrase found in a doc, which breaks on an unrelated reword.
- **Every defect becomes a permanent guard**: the fix lands with the test or lint rule that would have caught it.
- **Tests come from a different agent than the code**, written from the contract, and are proven able to fail:
  red against a deliberately broken implementation first, then a mutation run against the real one.
- **An interface change that removes or renames a type ports the existing suites in the same stage.** A suite that
  no longer imports is no gate at all, and nothing goes red to say so: its tests simply stop being collected.
- **Structure and behaviour in separate commits**: a refactor lands with identical outputs, a change of behaviour on
  its own.
- **A pull request's description follows the `pr-description`<!--external--> skill's baseline**: a summary line, then
  Why, How and Verified, with Risk, After merge, Rollback or Screenshots only when they apply. Story beats are named
  by id, never by what happens (`CLAUDE.md`, "Never spoil the owner"). Earlier pull requests are not the model.
- **Ceremony scales with the task.** A new system gets interface first, review, then implementer and contract tests in
  parallel; a change you can describe in one sentence just gets made, with its test.
- **Reviewers look for correctness and contract gaps only**, never "anything that could be better": that is how
  abstraction layers, defensive code and tests for impossible cases get added.
- **Locally, run what the change touches**: the targeted tests for it, `app/tools/gates.sh` (every gate in the
  "Structural gates" table, at most 2 workers; `npm test` alone misses the Python-run ones), and pyright on the touched files as CI runs it: `pyright -p app --pythonpath <venv>/bin/python <files>` (run
  from the repo root without `-p app` it skips the strict config and passes what CI refuses). Subagents run only the tests their change touches; the full suite runs in the pull request's
  checks, not on the shared box.
- **Cleanup is a standing pass** over merged code (duplication, drift from `docs/systems.md`), not only review before.
- **The orchestrator edits the shared single-file docs** (`systems.md`, the decisions index, the board's issues,
  `CLAUDE.md`, this file) from the doc deltas its writers report; a writer edits the decision file for its own system.

## Structural gates

A gate with a ledger holds a per-file count, seeded at what the code had when the gate arrived. It fails when a file is
over its held count or new, and when it is under ("stale, lower it"), so the ledger always equals the code. Never raise
a count; split, reduce or report. The ledgers are generated (`--write`) and live apart from hand-edited files: `app/tests/held/`
for the Python-run gates, `app/client/gates/held/` for the client's. `app/tools/gates.sh` runs every row;
`app/tests/gates/test_gates_command.py` fails if a row's path is missing from it.

| Gate | Limit | Ledger |
|---|---|---|
| `app/tests/gates/test_file_size.py` (Python and client source) | 300 lines | `file_size.json` |
| `app/tests/gates/test_text_size.py` (hand-written `.md`, `.txt`, `.css`, and `.jsonl` under `content/`; generated files, fixtures and readouts excluded by path) | 100,000 bytes, not lines, since a prose or CSS line has no length bound; a file past it splits by subject into a directory with an `index.md` (`docs/design/opening-screen/`) | `text_size.json` |
| `app/tests/gates/test_dir_width.py` (tracked files from `git ls-files`, counted directly in each directory; subdirectories do not add) | 20 files per directory; a wider one is grouped into subdirectories by subject, and a directory not in the ledger over 20 fails | `dir_width.json` (per directory; only shrinks) |
| `app/tests/gates/test_function_size.py` (Python) | 80 lines per function | none (its held list is empty and stays empty) |
| `app/client/gates/function-size.mjs` (client, run by `npm test`) | 80 lines | `function_size.json` |
| `app/tests/gates/test_suppressions.py` | counts of `# pyright: ignore`, `# type: ignore`, `# noqa`, `cast(`, `@ts-ignore`, `@ts-expect-error`, `as unknown as`; each names its rule and a ` -- reason` on its line | `suppressions.json` |
| `app/tests/gates/test_save_fields.py` | the fields of `Save`; a new engine part has its own state type (`systems.md`, "The engine") | `save_fields.json` |
| `app/tests/rules/cards/test_requires_shown.py` | every requirement of a tappable card drawn on its face | `card_faces.json` |
| `app/tests/rules/checks/test_player_only.py` | every card on a player's lane (the hands, or a lane not ruled) has a town copy naming it in `twin_of` or an `only_player` tag (`app/ashfall_app/rules/checks/people/player_checks.py` checks both fields point the right way) | `player_only.json` |
| `app/tests/gates/test_boundaries.py` | package-to-package imports of `ashfall_app`: a new edge fails until added to `ALLOWED` | none (the list is in the test) |
| `app/tests/gates/test_doc_citations.py` | backticked paths in this file and `systems.md`, and symbols in `systems.md`, must resolve; `<!--planned-->` after a reference skips it while its target is missing and fails once it exists; `<!--external-->` is never checked | none |
| `app/tests/engine/core/test_design_index.py` | `engine/DESIGN.txt` lists every part in `engine/design/` once and no missing one; every `design/<part>.txt` cited in the repo exists | none |
| `app/tests/gates/test_decision_citations.py` | a decision title quoted after `decisions.md` (or bare, closing a parenthesis) is an index entry or starts exactly one heading or bold lead in `docs/decisions/`; the index and those files' `##` headings agree | none |
| `app/tests/scene/test_scene_depth.py` (and the scene build, `tools/scene/audits/depth.py` `fire_on_walls`) | no layer marked `open_fire` (a fire's ring, kindling, flames, ghosts; set where the layer is defined) meets a wall at any stage; fails too when no layer carries the mark | none |
| `app/tests/scene/test_scene_builds.py` (and the scene build, `tools/scene/audits/builds.py`, run by `output.check_builds`) | no two builds (a build's states, parts and what it carries) share 30 px at any stage; every layer belongs to a build, `NOT_BUILDS`, the figures or an overlay; fails too when no stage shows two builds; every build is retired (`builds.RETIRED`: what supersedes it and its fate, each of its layers taking it as an `until`), kept with a reason (`builds.KEPT`), or held | none (`HELD_CROWDED` and `HELD_UNDECIDED` in `builds.py` only shrink) |
| `app/tests/scene/test_scene_crowd.py` (and the scene build, `tools/scene/audits/crowd.py`, run by `output.check_crowd`) | no two figure layers a stage shows have drawn boxes that meet; the stages include everyone who can be at the watch fire at once; fails too when a held pair no longer meets and when no stage shows two figures | none (`crowd.HELD` only shrinks) |
| `app/tests/scene/test_scene_stores.py` | a scene layer's `store:` condition names only a store the opening unlocks (the page reads it from the ledger, which lists only unlocked stores) | none (its held list is in the test and only shrinks) |
| `app/tests/scene/test_scene_shown.py` (and the scene build, `tools/scene/audits/shown.py`, which rewrites the committed `tools/scene/audits/shown.json`) | every build the player can finish (a craft card with a cap) has a scene state, or is named in `NO_SCENE` (made, but no standing thing in the scene); fails too when a held build has gained a state, and when `shown.json` lists nothing | `HELD_UNSHOWN` in `tools/scene/audits/builds.py` (only shrinks) |
| `app/tests/rules/checks/test_answer_gate.py` (`app/ashfall_app/rules/checks/cards/answer_checks.py`) | the answers of an offer differ by a lasting part (a sourced modifier, an unlock or answer something reads, or a role tally; lane alone does not count), and every role of a kinded offer names a tally; every single answer leaves a lasting part, a join or work it opens (a card or standing action), so a plain store trade never stands beside a lasting answer; and every promise (an answer that queues the player's own work) is tested by a dilemma offer (`app/ashfall_app/rules/checks/cards/promise_checks.py`) | `app/tests/held/answers.json` (per offer, kind or promise; only shrinks) |
| `app/tests/scene/test_scene_people.py` (the field is `whereabouts` on an outcome, `entries.WhereaboutsEntry`; `doings` is `entries.OutcomeEntry.doings`; layer ids come from `layers` in the committed `tools/scene/audits/shown.json`) | every outcome that joins or leaves a person, or lists them in `doings` (an authored list of people the lines show doing something besides joining or leaving; marked in the data, never read off the lines), or is a line no outcome carries and is marked under its key in `[line_doings]` (a chapter file's table, `entries.LineDoingsEntry`: the same `doings` and `whereabouts`, owner `line:<key>`), names, per person, a scene layer that shows it or a `no_scene` reason; every named layer and person exists; fails when a held case gains its entry or names no outcome, and when a scene module names an offer, answer or lane the content lacks (the page reads `answered:<offer>`, `answer:<answer>`, `joined:<lane>` and `left:<lane>` off `view.unlocked`) | `HELD_UNPLACED` and `HELD_LINE_ONLY` in `tools/scene/cast/people.py` (empty) |
| `app/tests/scene/test_scene_lodging.py` (the field is `lodging` on a lane, `lane_entries.LodgingEntry`) | every person's lane says where they sleep: a `build` naming a card, or `elsewhere` and why; the scene sends home at dusk and night (`tools/scene/cast/people_hall.py`) only people the content lodges in the hall; fails when a lodging names neither or both, or the scene's table names a person lodged elsewhere | none |
| `app/tests/scene/test_scene_sites.py` (the field is `site` on a card, `site_entries.SiteEntry`; layer ids from `layers` in the committed `tools/scene/audits/shown.json`) | every card names in `site` the scene layer its work is done at, or `no_site` and why; a site's layer exists; a card and its `twin_of` name the same site (`site_checks.check_sites`); fails too when almost no card has a site | `card_sites.json` (cards without a site, per chapter file; `python -m tests.test_scene_sites --write` from `app/`) |
| `app/tests/scene/test_scene_day.py` (the field is `by_day` on a lane, `lane_entries.ByDayEntry`; the scene is `tools/scene/cast/people_day.py`) | a person's `by_day` names a card of their own lane or their crew's whose `site` is a scene layer, or `at_fire` or `off_scene` and why (exactly one); a crew's member stands at their site by day from their join, giving way to their crew pose; a person with neither an idle pose at the fire nor a crew stands at their site by day from their join, giving way to nothing but the dark; the scene draws by day at a site exactly the people the content sends there, at the layer that card names; fails when the two disagree, when a lane gained a `by_day` or lost its one without the held set following, and when a card is not the lane's own or has no layer site | `people_day.HELD_UNDECIDED` (person lanes with no `by_day`; empty, only shrinks) |
| `app/tests/scene/test_scene_player_away.py` (the scene is `tools/scene/cast/player_away.py`) | the player's idle poses at the camp fire give way while the hands run, tapped or mixed, any card whose `site` is not the fire's (`AT_FIRE`) or that has none: `AWAY` names exactly those hands cards, so a new one fails until it is listed | none |
| `app/tests/rules/checks/test_pool_checks.py` (`app/ashfall_app/rules/checks/text/pool_checks.py`) | a line a source says again and again (a chip's off lines, a fight's won and lost lines, a people band's lines) draws from at least `MIN_POOL` (6) different keys, and an uncapped card says no line; counts keys, never reads them | none |
| `app/tests/gates/test_canon_ids.py` | every `C-<area>-<n>` and `D-<n>` id cited in the repo's text is a row of `content/canon/` or `content/decisions/` (one file per hundred ids); canon rows keep their fields, a status of canon or tentative, and a source (`file#heading`) that resolves; decision rows keep their fields, status, date and by | none |
| `app/tests/tools/test_ci_budget.py` | every job in `ci.yml` is classed pull-request, full-run or main-only, and the longest chain of pull-request jobs at their `timeout-minutes` is at most 10 minutes | none |
| `app/tests/tools/test_saves_plan.py` | every planned `chapter-saves` job is predicted within its cap less the margin; a planted chapter re-splits the plan; the workflow has the jobs and caps the plan assumes | none |
| `app/tools/mutate_suite.py` `--plants` and `--check`, and `app/tests/journal_contract/plant_mutants.py` `--plants` for the journal plants (CI job `mutant-plants`) | every planted mutant's anchor occurs exactly once in the code it mutates, so no mutant is silently skipped, and every mutant row is claimed by a test marked `@kills` | none |

The engine's own import rules (stdlib only, no clock or I/O) stay in `tests/engine_contract/invariants/test_purity.py`.
`app/tests/gates/test_household_names.py` fails when any tracked file names the household that runs the game (its people,
pets, network, towns, hosts); the names are the CI secret `OSTMERE_HOUSEHOLD_NAMES`, so it skips everywhere but CI.
Moving a held string to another file moves its `KEPT` entry with it, read from CI's "stale" and "over" output (paths
and counts, never the names). Test fixtures use neutral site names (`site-a`, `site-b`), never a real one.

## Scope and test budget

A single-player web game with an API, played by its owner. **A pull request's CI takes about 10 minutes of wall clock**
(a docs-only one about a minute), and the nightly full run is where the whole-game simulations live. The yardstick is
an outside one, never the suite's own history: a unit test costs milliseconds, 0.05 s at most. Each job's
`timeout-minutes` in `ci.yml` is its budget, so a job that outgrows it goes red instead of quietly slowing every pull
request. The pull-request jobs' timeouts sum to at most 10 minutes on their longest chain, which `tests/tools/test_ci_budget.py`
checks; a job that needs more is split or moves to the nightly, never given a longer timeout. Locally, and in every subagent, run the tests a change touches plus the structural gates; CI runs the rest.

Test depth follows risk. The engine, saves, catch-up maths, the content loader and its checks, accounts and anything
that can lose a player's progress get behaviour-level tests written first, blind where they are a contract. Routes,
registrations and config plumbing get one smoke test per entry point. The client's look gets render-and-look, never a
snapshot assertion. One-off tools get none.

## Fast from the start

habits' suite grew slow and had to be sped up after the fact; here speed is a gate from the first test, while the
suite still runs in seconds.

- **Every test has a time budget**, held like the function-size gate (`app/tests/time_gate.py`, a plugin
  `app/tests/conftest.py` registers): 4 s of wall clock per test over setup, call and teardown, and 10 s per shared
  (class/module/package/session) fixture, timed on its own by name and taken out of the test's charge. HELD and
  HELD_FIXTURES start and stay empty. Wall clock, because setup and waiting are what a person waits on: the CPU-only gate
  it replaced timed the call alone, and speed commits moved cost into fixtures where nothing measured it. Tests marked
  `playthrough`, and the plays they set up, are budgeted by their CI job's timeout instead. A shared fixture that is
  not a play (not a name a conftest gives `mark_plays`) is still guarded on its own under the hang guard, as it is for a
  timed test, so the content a session's first reader loads is not charged to that playthrough
  (`app/tests/rules/conftest.py`, `the_opening_loaded`). pytest.ini's `timeout = 6`
  is the hang guard above the budget. A test over the 4 s ceiling is timed once more in the same worker
  (`pytest_runtest_protocol` in `time_gate.py`); it fails only if over again, otherwise it passes and the summary
  section "time gate: slow once" names it. Ceilings and held lists are unchanged; a first timing that trips the 6 s
  hang guard still kills the worker.
- **Content loads once per test process** (`app/tests/content_cache.py`, installed by `app/tests/conftest.py`):
  `load_opening` is memoised on path, chapters and a digest of the files' bytes, and each caller gets a deep copy, so
  a test pays one load per distinct set per process, never one per test. The production loader is untouched.
- **An edit test never re-merges every chapter over its edit.** A test that edits the opening loads it alone
  (`alone`, `app/tests/rules/play/opening/test_opening_loader.py`): the loader checks the opening as a whole game, structure
  and content, before any chapter merges. A plant that only adds entries is a test chapter of its own merged onto
  `shipped_opening` (`merge_chapters`), so the whole content is checked with it once. A prefix of the shipped chapters
  is not a whole game (a later chapter may hold what an earlier one's stake needs), so neither form truncates the chain.
- **Time never comes from the wall in a test**: a timeout, lease or retry takes an injected clock
  (`app/tests/fake_clock.py`) or a tiny timeout, and an unreachable dependency is a fake that fails at once. The one
  real wait kept is db/test_failover's silent-host smoke test (libpq times the connect itself), at a 1 s URL timeout.
- **A performance test asserts a count, never a time** (the forecast's instants, `app/tests/dayone/engine/test_dayone_forecast.py`);
  what a unit of work costs is the engine bench's question.
- **Whoever writes a test makes it fast before committing it**: run it under the gate, look at the slowest
  durations, and speed the test up, never the limit. The usual cause: sampling the engine from time zero at every
  point (each `value()`/`advance()` re-simulates from the save's time), which turns a linear check quadratic. Carry
  each sample forward from the last instead; the engine's invariant 1 (engine `DESIGN.txt`, "INVARIANTS") makes the
  two equivalent.
- **The shipped content is loaded once per session** (`shipped_opening`, `app/tests/conftest.py`): `create_app()` loads
  and checks every chapter, ~0.2 s (about 0.8 s on a slow CI node) that every app-booting test would otherwise
  pay, twice in a test that builds two.
- **Property tests run at two depths:** the fast Hypothesis profile on every push, the deep one on a schedule.
- **Scripted playthroughs are played once per test session and shared** (`app/tests/rules/play/routes.py`): a test reads
  a play or a moment of one, never plays its own. Tests that read one are marked `playthrough`. A pull request plays
  only the opening's representative routes (`playthrough-smoke`); the full run plays the rest of the chapters, and the
  nightly deep run every route and seed. Of the bugs that reached `main` in a sample of the old repo's fixes, none
  needed a simulation to catch, while the nightly lane caught balance breaks on `main`; that is why they live there.
- **Week two's chapters play on from saved ends, so its job grows by one chapter per chapter**
  (`app/tests/weektwo/ends.py`): each chapter starts from the saved end of the one before, and the rebased saves are
  read, not replayed from the start. Writing a rebased save does not replay from the start either: it takes typical's
  save at the end of the chapter before (`rebased.CHECKPOINT`), rebases it onto the chapter's old rules (dropping what
  they lack), then replays typical's decisions after it under those rules, so it costs one chapter's decisions however
  deep the chapter. Where later content acts before that checkpoint, its effects on what the old rules share stay in the
  save while its ids go: the save has the old build's shape, not a fresh old-build player's numbers
  (`app/tests/weektwo/rebased.py`). A play on from a saved end runs the route's schedule on to a margin past the new
  chapter's stop beat's target day in `content/beats.yaml` (`DayTwoPlayer.play_on`, `schedules.extended`); schedules are
  seeded and built visit by visit, so running one on only appends visits, and a new chapter needs no horizon edit. The
  saves are not in git: `python tools/chapter_saves.py --write` (from `app/`,
  with `PYTHONPATH=.`, about 11 minutes) writes them under `~/.cache/ashfall/chapter-saves/`, one directory per chapter, named by that
  chapter's key (`app/tests/weektwo/keys.py`): a hash of the shared inputs (the engine, the opening's loader and shared
  data, the code that plays every chapter), the chapter's own inputs and the key of the chapter before, so a change to one
  chapter re-keys it and the ones after it and leaves the ones before alone, and a chapter added at the end re-keys only
  itself. The chapters' order is data, one row per chapter in `app/tests/weektwo/chapters.toml` and one line per day in
  `app/ashfall_app/rules/days/order.toml`, so a new chapter edits no file every chapter reads; its row, its files, its
  moves file, the target days its blocks of `content/beats.yaml` give, and its share of the rules' shape are its own
  inputs. A chapter's share of the shape is the rules with numbers masked, less the ids later chapters add
  (`app/tests/weektwo/keying/shape.py`): a later chapter that changes an earlier entity's structure (a cast pick added to an earlier
  trigger) re-keys from the chapter that entity is through. Each file is hashed in the form play reads it in, so an edit
  play cannot read re-keys nothing: Python as its syntax tree without comments or lone string statements (docstrings), a
  toml as its parsed data in file order, `content/beats.yaml` as what its readers return (`app/tests/weektwo/keying/beats.py`). A pull
  request plays a chapter added at the end only in its own shards, from the base's saved end of the chapter before, while
  it edits no check the week-two tests read: its fixtures, spans, report hours, rebased save, readouts and shards are
  built from its row of `tests/weektwo/chapters.toml` and of `tests/weektwo/checks/chapters.toml`
  (`app/tests/weektwo/saves/test_chapter_checks_added.py`). The checks that read the edge of written content (the goals
  and inputs walks, the pacing readout, the past-edge check) read the last chapter, so they move to a new one with no
  edit. Code that computes keys over a copied tree (the tests that add a chapter) goes through
  `app/tests/weektwo/keying/snapshot.py`, which memoises each file's form and imports, and the ids of the rules through a
  day, on the sha256 of the bytes each reads (`app/tests/memo.py`), and prints what `python -m tests.weektwo.keys` prints; `keys.py` and `shape.py` are play code, so
  an edit to either re-keys every chapter. The typical route's heavy-step readings, minutes each on day twelve, are saved beside them, one file per heavy
  step (`ends.readings_path`), so the counting tests read and do not compute them. CI's `chapter-saves` jobs write them in
  parts that `saves-plan` (`app/tools/saves_plan.py`) plans from each chapter's measured cost (`app/tools/ci_costs.json`):
  a route's chain is cut into links (link k of every route runs in `chapter-saves-link-k`, after link k-1, from the ends
  it uploaded), then typical's rebased saves and the spans of heavy steps start from typical's saved ends
  (`chapter_saves.typical_through`) in `chapter-saves-after-k`, and the week-two shards in `playthrough-week-two-k`.
  A job graph is fixed before the plan exists, so these run in groups, each after a fixed rank k
  (`app/tools/full_run/groups.py`, `GATES`), and each part or shard joins the first group after which everything it reads
  is written: a chapter's readings and shards run while the later links still play, instead of after the last rank. Each chain ends with the newest
  chapter (`routes.UNREAD`), whose ends no later chapter plays on from; its readings are planned apart
  (`readings_unread`) and run in `chapter-saves-readings-unread` after `chapter-saves-unread`, loading typical's end
  from that job's artifact instead of playing the chapter on in every part. An end whose cost, grown by `GROWTH` (1.5,
  about what one sim change has cost), would pass `LONE_MAX_S` is played in pieces over consecutive links
  (`saves_plan.piece_costs`): a piece stops before the first visit at or past its share of the chapter's game time
  (`chapter_saves.boundary`, from the target days of the chapter's first and stop beats), leaves its state under
  `pieces/` for the next link, and the next goes on from that state without re-entering a visit (`play_rest`). The end
  equals the chapter played whole by value (`ends.differs`, what a recheck compares), not byte for byte: equal objects
  the whole play shares are separate copies after the state's round trip. The pieces are costed evenly until a full run
  measures them (`pieces` in the table), then in the measured shape: cost does not fall evenly over game time (one end's
  second half cost 2.2 times its first), so more pieces than were measured are costed as even within each measured share
  (`saves_plan.spread`), never as an even split of the end; `publish-ends` drops `pieces/` before the cache
  is saved. Chapters pack in order into a job until
  its predicted time would pass the 30-minute cap less 18 minutes of margin (`CAP_MIN`, `MARGIN_MIN`), so a new chapter
  re-splits the parts with no list to edit; a job of one chapter (or one reading span), which no packing can shrink, may pass that
  by its own overhead and fails `saves-plan` only past half the cap (`LONE_MAX_S`), which only a rebased save or a
  reading step can now; a chapter with no row in the table is planned at its `unmeasured` figure and
  named in the plan's `estimated`. A chapter's last readings span is open, so it reads the steps content added past the
  table's count; when those would carry its part past `LONE_MAX_S`, the part fails before reading
  (`event=chapter_saves.undercounted`) and names the count the chapter's row needs, instead of reading on until the cap
  cancels it. A plan needing more links than the workflow has ranks (`RANKS`) fails `saves-plan`
  and `tests/tools/test_saves_plan.py` until a `chapter-saves-link-k` job is copied from the last. The table holds the worst
  of the last three full runs' `cpu_s` per route and chapter, rebased chapter and reading step (a full run: every save
  job `saves-plan` planned succeeded, judged by the job list, so a slice run is never read). The nightly refreshes it
  (`app/tools/ci_costs.py` in `refresh-readouts`) and its refresh pull request runs `tests/tools/test_saves_plan.py`, so a
  cost that puts a planned job over its cap is a red pull request. A key only some of the three measured takes their
  max and is named `partial=`; a key none measured keeps its old value and is listed unmeasured; fewer than three full
  runs leave the table alone. A readings row's step count comes from the newest run read, full or not: each readings part
  logs its chapter's heavy-step count before its first reading, so a part that ran past its cap still grows the row. A stale row makes a prediction wrong, not a cap larger. Each job restores the last nightly's
  saves (`publish-ends` caches the merged saves on `main`), writes only the chapters whose key is new (`chapter_saves.py`
  keeps a file present under today's key; `--prune` drops the directories of keys no chapter has), and hands what it
  wrote to the readers as artifacts they merge over the restored saves. `chapter-saves-unread` gathers the ends no
  later chapter reads (`routes.UNREAD`), written or kept by the chains' last links, into the artifact
  `chapter-saves-unread`, uploaded on every full run and kept seven days, for the design reads at a turn; the job also writes `turn-figures` (week eight's turn figures from the newest
  chapter's saved ends, `tools/turn_figures/eight.py`), which the nightly posts as one comment on issue 27, replaced
  each night and never turning the nightly red. Code that reads a saved end but is not part of a chapter's play lives
  outside `tests/weektwo` and `tools/chapter_saves.py`: every file there is in every saved end's key
  (`tests/weektwo/keys.py`, `shared_files`), so an edit there rewrites them all. A chapter added to the chain needs no edit there. A local `--write` is incremental the same way:
  after a change to one chapter, only it and the chapters after it replay. Week two's job runs one shard per chapter, day
  twelve's typical play in one of its own and the makers readouts in another (a test's `weektwo_shard` marker names its
  shard; `app/tools/weektwo_shards.py`), so a play's readers stay in one job; a test takes its play from a route
  fixture, since a play first built in a test's body fails it (`refuse_hidden_play` in `app/tests/weektwo/routes.py`,
  unless the test's `weektwo_shard` marker names the shard that pays), and the fixtures every chapter has are made from
  its name and its row (`chapter_fixtures` in the week-two conftest), so a new chapter adds none; any other new play
  fixture is named in `EIGHT_PLAYS` so the shards place its readers;
  `shards-cover` fails unless the shards select each week-two test exactly once, and the week-two jobs need it;
  `saves-plan` groups the same shards (`weektwo_shards.SHARDS`) into their matrices. A 2 AM replay past one test's timeout when played whole is run in parts, each a setup of its own (`two_am_parts`
  in the chapter's row of the checks' table, `verdicts.two_am_part`); the parts together give the whole replay. A
  readout counts only the calendar days its chapter's own play adds, on from the days saved beside the end it played
  from (`verdicts.chapter_days`). With no saves for today's key the plays run from the start, so a local run needs no step; CI sets
  `ASHFALL_REQUIRE_SAVED=1`, which makes a missing save a failure (a stale one is a missing one: the key names
  what it was played from). A saved end records the ids its saves are aligned to and loads under rules that add ids, each
  save widened to them (`app/tests/weektwo/widen.py`; rules that drop one of its ids refuse it), and a later chapter's
  numbers and new ids reach an earlier play only where later content shows inside an earlier span; the nightly's chain from the
  restored saves does not check that, so a full run with an empty cache is the check. A saved end is held to today's play link
  by link: a chapter played on must end at its own saved end. Week one's first link is `playthrough-week-one-saved`
  (`app/tests/weekone_saved`): week one's job exports its push routes' plays as an artifact and that job compares them
  with the saved ends, so week one's plays wait on nothing.
- **Where the time goes** (2230 tests, 133 s wall on 2026-10-25): setup 28%, call 64%, teardown 4%; each test's setup is
  about 115 ms (create its database 26 ms, drop it 38 ms, boot the app 85 ms). Tried and left out: caching the opening per
  session (7-8%, inside the box's ~20% run-to-run noise) and one reused database truncated between tests (no gain, and
  three tests rename a table).
- **`tests` runs as four parallel shards** (`app/tools/shards.py`), dealt by measured time so each takes about the same:
  shard a is `tests/saves` less `tests/saves/catching_up`, and `tests/accounts`; shard c is `tests/rules` and
  `tests/harness`; shard d is `tests/saves/catching_up`, `tests/api_contract`, `tests/reminders` and `tests/db`; shard b
  is everything else, as an `--ignore` of those paths, so a new test directory lands in b. The `shards-cover` job fails
  unless the four collect exactly what one run does. Each job's pytest should stay under about 5 minutes on a slow runner
  (runner speed varies about 1.65x).
- **Test jobs install from pip's cache**, keyed on `requirements*.txt`, so a job spends seconds, not minutes, on
  `pip install`.
- **The engine's speed gets a budget in CI, as a diff against the merge-base.** `app/tools/bench_ab.py` runs `reading`
  (every rich save) and `steps` (the decisions route replaying the scripted opening) in alternating processes, four
  rounds on the merge-base's tree and on this one, in the one `engine-bench` job, and fails a workload whose fastest
  CPU-second sample is over 1.12x the base's. CPU type and load cancel, which a fixed budget cannot do: the old ratio to
  a reference workload read `steps` 0.42-0.71 on older server CPUs and 0.79-0.97 on a current desktop CPU. The same code
  against itself reads 0.97-1.04 on a quiet box (rare single attempts reach 1.12 on a busy one), a 15% slowdown planted
  in the decisions route reads 1.145, and 30% reads 1.3. A workload over the limit is measured again on fresh rounds
  and fails only if it is over both times, since a busy neighbour spoils one attempt, not two. Each attempt prints both
  sides' fastest samples in CPU seconds, but nothing gates them, so slow drift is the blind spot: each pull request is compared
  with its parent, and slowdowns under 12% add up. When touching the step path, read the printed absolute numbers. If a live step gets slow, look first at `rebuild`'s per-store `net`/`line`/`aimed_stack` and at `events()`.

## Deploys with two builds live

While a deploy rolls, the old and the new pods answer at once, and the gateway balances per request, so one page's
requests reach both builds. What holds:

- Every response, errors included, names the build that answered in `X-Ashfall-Build`
  (`app/ashfall_app/api/contract/overview.txt`).
- The bundle's path names its build, and a page loads only its own (`docs/systems.md`, Page shell). There is no
  unversioned /build/ path. The web pods' probes read `/webz` (the image's bundle, never the assets volume).
- A save is written by one request at a time (its row is locked for the transaction), and only forward. Builds are
  ordered by release, `BUILD_RELEASE` (the CI run number, 0 locally; `saves/ruleset.py`). A pod asked for a
  save last written by a later release answers `save_unavailable` and writes nothing, and the page asks again until a
  newer pod answers (`app/ashfall_app/saves/builds/load.py`). The app does not start while a live save's stored text cannot be
  read (`app/ashfall_app/saves/builds/check.py`): a rebase drops what the rules lack, so only corruption fails it.
- Nothing shared between pods lives in process memory; the only per-pod state is a log-flood guard
  (`client_errors.RateLimit`) and the cap on recovery words hashed at once (`app/ashfall_app/accounts/words.py`), both
  per pod by design.

## Rules from day one

habits is still partway through reworking its code to these rules, so its code mixes the old way and the new. Take
its rules, and the parts its queue and its systems inventory show as done; before copying one of its files as
an example, check which side it is on.

- **Postgres from the first table**, Postgres 18 with C collation (seeded orders depend on byte sort). SQL lives only in
  `db/`, through SQLAlchemy Core into typed records; the first migration is an Alembic revision; tests run against a
  Postgres service, a database per test. habits began on SQLite and is still paying for raw SQL outside `db/`.
- **The schema changes only by a new Alembic revision** in `app/ashfall_app/db/alembic/versions/` or a subdirectory of
  it by subject (migrate reads it recursively), never by editing one that shipped; a test that needs an older build's
  schema uses `tests/pg.py`'s `scripts_before`; `app/ashfall_app/db/tables.py` is the same schema for queries, held equal by `tests/db/test_shape.py`.
  `python -m ashfall_app.db migrate` (the pod's migrate init container) runs every revision in one transaction under an
  advisory lock and refuses a database not in C collation; each revision waits at most 5 s for a table's lock. A
  database already past the build's revisions (a rollback) is left as it is (log `migrate.ahead`, exit 0), and the app
  refuses to start on one behind its newest (`db.behind`). The old pod serves until the new one is ready, so a
  revision is expand-then-contract: the build already running must still work on the new schema.
- **A test that needs a database asks for `pg_url`** (its own, migrated) or `pg_empty`, copied from a template
  migrated once per run (`app/tests/pg.py`). CI's `tests` shards each run a postgres:18.6 service, production's version; locally, run a throwaway
  postgres:18.6 container and pass its URL as ASHFALL_TEST_PG. Without it those tests skip locally and fail in CI.
- **The web process only answers requests.** Background loops are `python -m ashfall_app.jobs <name>` run by a worker
  Deployment or CronJobs; migrations are their own command in an init container. A job claims its work before doing it.
  The `reminders` job's minute run also drains the writer's queued jobs (`jobs/writer.py`) before keeping saves ahead.
  Nothing that must be shared between pods lives in process memory.
- **Typed and checked.** Pyright strict on every package (`ashfall_app`, `tests`, `tools`, `tools/scene`), gating CI, no
  held count; an ignore comment that is no longer needed is itself an error. The client is TypeScript from its
  first file, source in `src/` and output in a gitignored `build/`, bundled; API types are generated from `openapi.json`
  and CI fails when they drift.
- **Measured smooth on a big screen before a client change ships.** A page that is fine in a small headless window
  ran at 3 fps on a 4K monitor: canvases drawn at window size × pixel ratio every frame, a hidden animation
  still running, glows repainting. Every client release records frame rate and main-thread time per frame at
  3840×2160 with a pixel ratio of 2, front page and game screen (Playwright with CDP or rAF sampling), and ships only
  near 60 fps.
- **A long cache only on a URL that changes with its content.** `/assets/` once went out `immutable` for a year
  under fixed names; fixing the header later did nothing for browsers that already held the old files, and a player's
  Firefox kept drawing the first scene. Assets are requested by versioned URLs (a content hash or the build in the
  query), so a new file is a new URL and no cached copy can outlive its build.
- **Generated files never share a directory with hand-edited ones.**
- **Content may change any id or outcome.** There is no release lock and no renames table: a save that held an id the
  rules no longer have loses it at its next load (logged as `save.dropped`, with the save id and a count per kind),
  and never fails to load for it. A change that should carry a save across (a rename worth keeping progress for) is a
  step on the upgrade chain, `engine/savefile/upgrade.py`, as a bump of the save format (`engine.savefile.codec.FORMAT`) is;
  `tests/engine/savefile/test_rebase_impl.py` checks every format has one. A renamed trigger is a new one to a save: if its
  condition already holds it fires again. The golden saves (`app/tools/golden_saves.py`) run each older format through
  the chain. The rebase's rules: engine `DESIGN.txt`, "Rebase".
- **Loading is the whole promise to a save in progress.** A change may move where a running game stands (a card it
  already shows, the order two beats land in), and no code, flag or date check is added to keep one game, or the games
  of one period, as they were (it's an alpha, and habits bloated on exactly those one-offs). Avoid surprising
  changes by design; when one lands in someone's game, tell them.
- **A value the server and the page both need lives in one data file** (or the server serves it). Never a copy on each
  side, never one side reading the other's source.
- **Logs** are logfmt to stdout through one setup used by every entry point (habits' `logs.py`): each run's start,
  finish, counts and failures; ids and counts, never player text or secrets, held by a test that plants values. Anything
  stored outside stdout has a retention limit its writer enforces.
- **One injectable clock**, and a time zone per save; never `now()` in SQL or a hard-coded zone.
- **Small functions in small files**, held by the size gates above.
- **Shared systems sit behind a service locator** with Null Object defaults, from the first one.
- **Bulk assets live on the RWX assets volume, never in git or the image**, licensed or not: audio, sprite
  sheets, tiles, generated art and their manifests, mounted read-only and served at `/assets/`. Git holds the code
  that makes or picks them (a generator, a seed command), never its output. Small UI files (favicon, icons, a web
  font) stay in git. An image nothing references any more is removed, not kept. Only the `web` deployment mounts
  the volume; the API (`app`) does not, so nothing the API runs may read `/assets/`: data it needs ships in the image.
- **Accounts are the app's own** (anonymous cookie sessions and a device transfer code, no external sign-in); tests
  sign in through sessions, never a trusted header.
- **Sums from Postgres are typed explicitly**: `sum()` over bigint comes back as `Decimal`.

## Shared machines

The host, the CI runners and the cluster are shared with whatever other sessions are working:
before a suite, a test container, a pipeline or an API burst, check who else is busy and coordinate only on real
contention (method and limits in the `fanout-craft` skill, `references/shared-resources.md`<!--external-->). Research that lands under `docs/research/` is sent to the habits session too,
the parts that apply to it.

## Where things are

| What | Where |
|---|---|
| Repo, CI, queue | GitHub, Actions ("The pipeline" above); the queue is the Ostmere: Work board, https://github.com/users/egg82/projects/2 |
| Live site | https://ostmere.yggdrasil.pub (deploy: the cluster repo, via Flux) |
| Research downloads (Widman map stamps, Gessner scans) | outside the repo |
| Design canvas (six phone screens) | https://claude.ai/artifact/H6Foqa7diKmwDS1KGKJuxC, source in `docs/design/canvas/` |
| Redesign comparison (six designs and the merge) | https://claude.ai/artifact/3zBFvQDBec1J6UWPqCuc6s, the chosen design in `docs/design/redesign/` |
| Look test canvas | https://claude.ai/artifact/1EDLESML2xgre6iuvonRt1, source in `docs/design/look-test-canvas/` |
| Writing and model tests | https://claude.ai/artifact/WbXhGSQedRy2SnN2gM3rNd, source in `docs/research/writing/writing-test/` |
| Strawman doc (superseded by `decisions.md` where they differ) | https://claude.ai/code/artifact/571817bb-99df-498c-be29-3202fe5ef76e |
