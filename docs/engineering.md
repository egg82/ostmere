# Engineering

How the code is built and shipped. habits is an earlier agent-built app by the same owner; each rule below
is something it started the other way and later had to undo, so here it holds from the first line of code. Game
design is in `decisions/`, indexed by `decisions.md`.

## The pipeline

Every change reaches `main` through a pull request (`gh pr create`), and branch protection requires the `ci-ok` job,
which fails unless every job the run was meant to run passed. `.github/workflows/ci.yml` runs on every pull request,
every push to `main` or `reset` (the branch the new game is built on) and a manual dispatch. Its `changes` job sorts the
run: a pull request that changes only `docs/`, `android/`, top-level Markdown or `LICENSE` runs `docs` (the gates
that read docs, and the household-names guard), and anything else runs the code set: `tests` (ten shards, on a `postgres:18.6`
container, production's version), `shards-cover`, `mutant-plants`, `playthrough-smoke` (the opening's representative
routes), `engine-bench`, `return-times` (a readout), strict `pyright` and `client` (two halves), while `app-image` builds `app/Containerfile` beside them,
with two more build contexts, `reset` (`content/reset`) and `pieces` (`tools/scene/pieces`), so a sheet that doesn't
compile fails that job.
`app/tests/tools/test_workflow_paths.py` fails when a workflow calls a module, path or action that is not tracked.

A pull request, and a push to `reset`, builds the image and pushes nothing. On `main` the image is pushed by digest
alone, and once `ci-ok` is green `release` tags that digest `dev` and `main-<sha8>-<commit ts>`, so the deploy waits for
green; commit timestamps may not go backwards, because the tags are ordered by string, and `release` refuses a commit
older than its parent. Publishing a GitHub release tags the same image `<version>` and `latest`
(`.github/workflows/container-release.yml`).

The nightly run (`.github/workflows/nightly.yml`) is `tests-deep`, the deep Hypothesis profile and every route and seed,
and `ci-health`; its reds are real breaks on `main` and are fixed the next day. A red nightly holds the next release:
`release` holds only while the last completed nightly on `main` failed or was cancelled, and not only on time limits: it
saves each failed or cancelled job's log and annotations, and `app/tools/nightly_verdict.py held` releases when every
such job failed only on a pytest-timeout or the job execution limit. A failed assertion, a failure with no pytest
summary, an unreadable log, or a failed run with no failed job still holds. Dispatch Nightly on `main` once it is fixed,
and re-run the held job when it is green.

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
- **A check is throwaway unless it earns its keep.** Show that the change works, red without it, then delete the check. It is
  kept only where the break would be silent or can't be undone, and goes when its rule does. A fixed bug gets no test of its own.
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
  parallel; a change you can describe in one sentence just gets made, and shown to work.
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
| `app/tests/gates/test_text_size.py` (hand-written `.md`, `.txt`, `.css`, and `.jsonl` under `content/`; generated files and fixtures excluded by path) | 100,000 bytes, not lines, since a prose or CSS line has no length bound; a file past it splits by subject into a directory with an `index.md` (`docs/design/opening-screen/`) | `text_size.json` |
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
| `app/tests/tools/test_ci_budget.py` | every job in `ci.yml` is classed pull-request or main-only and has a `timeout-minutes`, the longest chain of pull-request jobs is at most 10 minutes, and only `main` publishes | none |
| `app/tools/mutate_suite.py` `--plants` and `--check`, and `app/tests/journal_contract/plant_mutants.py` `--plants` for the journal plants (CI job `mutant-plants`) | every planted mutant's anchor occurs exactly once in the code it mutates, so no mutant is silently skipped, and every mutant row is claimed by a test marked `@kills` | none |

The engine's own import rules (stdlib only, no clock or I/O) stay in `tests/engine_contract/invariants/test_purity.py`.
`app/tests/gates/test_household_names.py` fails when any tracked file names the household that runs the game (its people,
pets, network, towns, hosts); the names are the CI secret `OSTMERE_HOUSEHOLD_NAMES`, so it skips everywhere but CI.
Moving a held string to another file moves its `KEPT` entry with it, read from CI's "stale" and "over" output (paths
and counts, never the names). Test fixtures use neutral site names (`site-a`, `site-b`), never a real one.

## Scope and test budget

A single-player web game with an API, played by its owner. **A pull request's CI takes about 10 minutes of wall clock**
(a docs-only one about a minute), and the nightly is where the deep profile runs. The yardstick is
an outside one, never the suite's own history: a unit test costs milliseconds, 0.05 s at most. Each job's
`timeout-minutes` in `ci.yml` is its budget, so a job that outgrows it goes red instead of quietly slowing every pull
request. The pull-request jobs' timeouts sum to at most 10 minutes on their longest chain, which `tests/tools/test_ci_budget.py`
checks; a job that needs more is split or moves to the nightly, never given a longer timeout. Locally, and in every subagent, run the tests a change touches plus the structural gates; CI runs the rest.

Which tests are kept follows risk. The engine, saves, catch-up maths, the content loader and its checks, accounts and anything
that can lose a player's progress keep tests of their rules, over many cases, blind where they are a contract. Routes,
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
- **A performance test asserts a count, never a time** (the forecast's instants); what a unit of work costs is the
  engine bench's question.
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
  only the opening's representative routes (`playthrough-smoke`); the nightly deep run plays every route and seed.
- **Where the time goes** (2230 tests, 133 s wall on 2026-10-25): setup 28%, call 64%, teardown 4%; each test's setup is
  about 115 ms (create its database 26 ms, drop it 38 ms, boot the app 85 ms). Tried and left out: caching the opening per
  session (7-8%, inside the box's ~20% run-to-run noise) and one reused database truncated between tests (no gain, and
  three tests rename a table).
- **No test's set-up compiles the sheets in CI.** Each shard compiles them in a step before pytest (`app/tests/design/once/prebuilt.py`),
  and `compiled()` reads that file only while the sheets and the compiling code are the ones that made it; without it, as on a
  workstation, it compiles. Tests of altered sheets compile their own.
- **`tests` runs as parallel shards**, dealt by measured time so each takes about the same; `app/tools/shards.py` says which
  paths each has. Shard b is everything else, as an `--ignore` of those paths, so a new test directory lands in b. The `shards-cover` job fails
  unless they together collect exactly what one run does. Each job's pytest should stay under about 5 minutes on a slow runner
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
- **The live game's view and action are held to a count of calls**, in the same `engine-bench` job, since the timing
  above runs only the old game. `app/tools/view_calls.py` counts the game's own function calls (Python frames under
  `app/ashfall_app`) in one view and one action of a large town, `app/tests/game/returns/large.save` (the driver's play,
  27 cards), with the caches warm. A count moves about 15 between hash seeds and reads the same on Python 3.13 and 3.14.
  `app/tests/held/view_calls.json` holds `view` 330,000 and `act` 130,000, about 1.3 times what main made when the gate
  arrived (view 248,912, act 99,558). Over the 15 merges before, view read 237,667 to 251,235 and act 99,259 to
  100,000, outside the slowdown it was made for (#2019: view 707,936, act 265,241). Over a held count fails; under 0.6
  of it fails as stale, to be lowered. It sees calls, not the time inside one: a loop that got slower without calling
  anything passes.
- **How long a return takes is a readout** in the summary of its own `return-times` job (`app/tools/return_times.py`): the new game's open
  after 1 and 7 days away, on a town kept of each of i-1, i-2 and i-3 (`app/tests/game/returns/`), the merge-base beside
  this build, in wall seconds and as a ratio. No time fails it; a run that measured nothing does. One run of the same
  code against itself scatters about 0.9 to 1.2. `--away 1,7,60` adds sixty days, minutes a town, and
  `python -m tools.return_times --make` plays the towns anew. They are read as a player's save is, so one that can't be
  read wants a step in `app/ashfall_app/game/versions.py`.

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
  newer pod answers (`app/ashfall_app/saves/builds/load.py`). A town names no release: one that names a card, beat, question
  or effect the pod's catalogue lacks is answered the same way (`app/ashfall_app/saves/towns/stored.py`). The app does
  not start while a live save's stored text cannot be read (`app/ashfall_app/saves/builds/check.py`): a rebase drops
  what the rules lack, so only corruption fails it.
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

## The new game

For the game on the `reset` branch (`docs/design/reset-build.md`):

- **The catalogue.** From `app/`, `python -m tools.compile_sheets` writes the file the game loads, which git ignores. Run
  it again after any change to a sheet or to a catalogue type.
- **The front page's picture.** After that, `python -m tools.front_picture` plays a new game to its first fire and writes the
  picture the front page holds; the image's build runs it. Without the file the page has no picture.
- **The sums in the sheets.** `python tools/reset_sheets/sheets.py sums` checks the sums behind the lines' blanks alone,
  in seconds.
- **The playtest driver.** From `app/`, after compiling the catalogue: `python -m tools.drive run OUT --until i-3`
  plays by the tidy player (`--random SEED` for one that also moves people, writes and drops mixes and rules, reorders
  Next and stays away for any length, each as often as `OFTEN` says; `--policy P.json` for the fields of
  `tools/drive/policy.py`, `--visits`, `--actions` and `--seconds` to stop early). OUT holds `log.jsonl` (a line a
  request: ids, numbers and the save's hash after), `end-<stretch>.save` for each stretch that ended, `last.save`, and
  after an exception `error.txt`<!--external--> and `error.save`<!--external-->. `--from OUT/end-<stretch>.save` begins there with other answers.
  `python -m tools.drive replay OUT` makes every request again and names the first line that differs.
  What looks wrong is a `wrong` line with the save before it (`wrong-<n>.save`<!--external-->), counted at the end:
  a call that raises, an offer the game refuses, a told time that isn't when it happens, a store below nothing or over
  its room, one advance that differs from the same time in steps, and a town where nothing is offered any more. The
  command exits 1 for a raise or a difference.
- **The art of buildings, props, people and effects.** `python tools/scene/pieces/build.py` cuts and makes it from the bought packs into
  `$ASHFALL_ASSETS/art/pieces`, with a manifest of states, sizes and digests; a first argument names another
  directory, and `--only` some pieces. A recipe is a TOML file in `tools/scene/pieces/recipes/`: a state is a stack of
  layers or a small drawing in letters. Colours are in `palette.py`, operations in `ops.py`, and shapes that need a
  function in `tools/scene/pieces/forms/`. `not_made.toml` lists the rows with no recipe, `missing` (the packs can't give it) or `left`
  (still to make), and `app/tests/scene/pieces/` holds that every building and prop row is in exactly one of the three.
  Pictures made for the game because no pack has them are in `~/src/ostmere-made` (`OSTMERE_MADE` names another folder),
  `grounds/` and `pieces/`, with each one's source in its README; they stay out of git like the packs.
- **The first release.** Set `RELEASED = True` in `app/ashfall_app/__init__.py`, then from `app/` run
  `python -m tests.game.kept_saves --write` and commit both files. From then on a change to a saved type needs a step in
  `STEPS` there, its own test, and the same command.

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
