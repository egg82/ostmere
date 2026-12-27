# The Breaking of Ostmere (Ostmere)

A single-player idle game, *The Breaking of Ostmere* (`ostmere.yggdrasil.pub`), made for its owner and played by them. The package
and cluster names still say ashfall.
Read the index `docs/decisions.md`, then the files in `docs/decisions/` for the systems a change touches, before designing
anything. How code is built and shipped, and where the design canvas and tests live: `docs/engineering.md`. The inventory of
systems: `docs/systems.md`. Before changing a chapter's data: `docs/adding-content.md`.
The queue is the Ostmere: Work board (https://github.com/users/egg82/projects/2): issues, top first; a PR that finishes one says
`Closes #n`.
**Load the `agentic-engineering` skill before changing code here**, and name it in every writer's brief.
Every change goes through a pull request (`gh pr create`) and merges once its `ci-ok` check is green. A push to `main` deploys: it
releases the image `ghcr.io/egg82/ostmere` (and `egg82/ostmere` on Docker Hub), and Flux takes it from the registry.

## The same in every repo

<!-- From agentic-engineering's templates/project-docs/CLAUDE.md. Change a line here only where this repo really differs;
a change that holds everywhere goes there first. -->
- **A new kind of thing starts with a fit pass, not a design** (a system, new data, a new schedule): what is it an instance
  of, what in `docs/systems.md` already does that, and which known pattern solves it? Extend or combine; build new only when
  nothing fits, and say why. Its issue has a "Fits into:" line. Tweaks need none.
- **Never raise a held count or loosen a check to get a change through**: fix the cause, or report it.
- **A refactor, port or move lands first and changes nothing**; a change in behaviour is its own commit after it.
- **Run the tests your change touches plus the structural gates**; CI runs the rest. A skipped test is not a pass.
- **A test is kept only where the break would be silent or can't be undone.** Any other test you write is throwaway: see it
  fail without the change, then delete it. A fixed bug's case joins the rule's one test, or there is none. A rule's tests go
  when the rule does. Ask of a slow test whether to keep it; never split it to fit. A removal says why (`docs/engineering.md`).
- **Behaviour keys on fields, never on words in text.**
- **Logs carry ids and counts, never people's content.** Household names are never committed.
- **A secret comes from the environment or the secret store**, never from a file in git or a command line; print that it is
  set, never its value.
- **Small files, each doing one thing**; the limits are in `docs/engineering.md`.

## Only here

- **Something placed in the world and a new roll are new kinds of things too**, so they start with a fit pass. How games
  usually solve it: Nystrom's Game Programming Patterns (gameprogrammingpatterns.com: the chapter, not a summary) and the Gang
  of Four. The dos and don'ts: `docs/engineering.md`, "Patterns".
- **The structural gates run with `app/tools/gates.sh`**; their ledgers are in `docs/engineering.md`, "Structural gates".

## Never spoil the owner

The owner plays this game, so story content must stay a surprise to them, as much as can reasonably be done. The owner gives
direction at the level of a CEO (tone, vague ideas, what to feel); everything more specific is below the line.
- Story specifics (beats, clues, twists, mini-stories, exact costs and numbers, the map past the next hill) live
  under `content/`, or, where the game reads them at run time, in the shipped data beside the code that reads them
  (chapter tomls, `writer/kinds.json`). Never quote, summarise or paraphrase them to the owner, and never put them in `docs/`.
- Commit messages, PR text, reports and simulation output name beats by id or number ("beat 7 lands day 41"), never
  by what happens.
- When content needs the owner's judgment, ask in spoiler-free terms ("is a betrayal by an ally fair game?") or say
  a spoiler is behind the question and let the owner choose to look.
- The owner's own requests to see something override this for that one thing.
