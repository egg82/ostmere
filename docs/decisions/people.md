# People and the town

Who arrives and why, the town, its souls and its deaths.

## Nothing appears; everything is made

Slowly and painstakingly at first, faster as you get better: the early slowness is the "just a guy" feel, the later
speed the power fantasy. People are the one exception, they arrive, but always for a reason you made: you built a
campfire, someone needed to warm themselves, saw you had food to spare, and stayed. What you build decides who comes
(a tavern stops travellers, a forge draws a smith), and what they become (guard, scribe, smith) is made by you
equipping and housing them.

**The town climbs Maslow's hierarchy** (in a brutal world people get their safety needs met before anything
else). Who arrives follows which needs the town meets: survival (warmth, food) draws the desperate; safety (walls,
guards, shelter) draws families; belonging (a hall, shared meals) draws people seeking community; esteem (workshops,
trades) draws the skilled; self-actualization (learning, art, magic) is when a scholar finally has a reason to come.
Each tier met is a milestone, and growth reads as a civilisation recovering, not a list of buildings. **People also
rise into roles:** a scholar can be made like a guard, from someone who came for food and shelter but is sharp and
passionate, once the town has climbed high enough to let them. The hierarchy governs who arrives and who rises, and
rising is a natural path from the light tier to notable. Even unlocks are worked out, never handed over.

## The town

A pillar, not a side system: the town builder is the genre this game leans on most. **It starts from nothing:** you begin
alone, and the town is founded from your camp when the first person arrives (the first big beat, around the end of
day one or day two), because building it from the ground up is the bigger payoff. Banished got basically everything
right, except that it is far too hard. So: **gritty in tone and stakes, never spiral-shaped in mechanics.** The world
is harsh and the story dark, but nothing compounds into collapse and nothing is lost while you're away; pressure
shapes what you build next, it never punishes not watching. Frostpunk, likewise "perfect" and lost to spirals.
"Nothing lost while you're away" means nothing lost *because* you were away: a story moment may
take a little of what is stored when it plays the same whether the player watched or not. A small optional step may be
on offer for a stretch and then go, when nothing depends on it.

**You lead with a vision; the people carry it.** Frostpunk's twist landed: you set direction and hope the people
follow. Here standing orders are that vision at town scale, and the people's response shapes who comes, what they
say and which mini-stories happen. Unlike Frostpunk, a decree can be revised, and the response colours the story
without driving a meter toward collapse.

**The people have souls,** as habits' villagers do: Claude-written personality, memories and chatter, reacting
in their own voices to what happened. They are a main source of mini-stories, unseen until they happen. habits'
rules carry over: rates decided in code, never by a frequency word in a prompt; output validated; everything works
with Claude off.

**People have social lives, and those make quests.** They fight over food, dislike each other, make friends, and a
clique can harden into a gang. Quests come from two places: authored (a faction event tied to a beat, in `content/`)
and emergent (Claude reads days of the town's real history and, once a pattern has truly formed, offers it as a quest:
"break up the mafia before it becomes the mafia"), so each save's version differs. Code decides when an emergent quest
may be offered, Claude only what it says; declining or ignoring one changes the story (the gang grows, people talk)
and has a real, bounded cost, as an undone chore does: the light tier, a store, a slower arrival, never a spiral; with Claude off, authored versions stand in.

**Death is expected, and fairly frequent** (unlike habits): it makes impact land and lets people rotate through.
- A death is a story event, never a spiral: the role refills as someone new arrives, so nothing compounds.
- Nobody dies because you weren't watching. Deaths come from the world, the story, and the player's own choices in a
  dilemma they faced while present (`principles.md`, "The game doesn't pull its punches, and never cheats"), never
  from inattention or time away.
- **Groups arrive broken:** families, or parts of families, often missing a few or about to be. Preparation and
  healing can avert a few, on the light tier only; the rest are decided when they walk in, so they are never the
  player's fault, and they are strangers not yet loved. Healing matters elsewhere; it is not a promise the world keeps.
  Almost every group arrives broken. The rare intact few are of two kinds, those who know the horrors and were spared,
  and those who have no idea; the dynamics they bring to a town of the bereaved are mini-story ground (specifics in
  `content/`).
- Attachment is tiered: most townsfolk are light (a name, a trait, a line now and then) and carry the deaths; a few
  become notable through what happens to them, stay, and somehow avoid dying, if narrowly. A narrow escape is fine
  as long as it never becomes obvious that only those people keep escaping (owner, 2026-11-25): close calls are
  marked in the content data and counted per person in a readout that someone reads, never a limit that fails a
  build: how many is too many is a feel, "a couple narrow escapes per person" by the owner's reckoning. **A close call
  changes the person, so the story never has to keep rescuing them**: scared, they make a safe place for themselves
  or stop doing what nearly killed them (owner, 2026-11-25). The change shows in play: work they now refuse leaves
  their lane, the time goes into the safe place, the fear stays in their lines. The danger they step away from
  doesn't vanish; it passes to someone else, often the light tier, which is where deaths belong and where a choice of
  whom to send gets its stakes. A second close call, if one comes, comes to them where they are (the town raided,
  danger reaching the safe place), since they no longer go looking for it, and lands well after the first: around a
  real month of play by the owner's feel, about where it stops reading as "wow, they're *extremely* lucky". The
  readout shows the spacing at the owner's pace; the spacing is judged there, never enforced.
- **Off-limits: heavy investment in anything that can be taken** (the line for everyone who plays). Your
  character, the town, the notables and the story are safe; losses land only on the light tier. Notables never die.
- **Your own death may be a mechanic, never a punishment** (many games use death as progression, and it
  might tie into the story, as Grim Dawn balanced it). Guardrails: it costs no progress, levels or stores (Grim Dawn's
  return-to-the-last-safe-spot is the ceiling); it never comes from absence, only from a fight you chose or a story
  beat; and if it gives progression, that comes from the story, once, never from each death, or dying on purpose
  becomes the optimal route. Whether and how it happens, and what it means, is in `content/`. Nobody in town finding it
  remarkable keeps it "just a guy".

**Take habits' living world whole**, its spatial layer as well as its social one. The long bored
wait and replay variety tipped it: souls, memories, chatter, events, chronicle and storyteller, and also the day
planner, routines, visitors, scenes and pathing, so the town builds itself around daily lives and every save grows
differently. It is taken as modules once habits' cleanup lands, never as a copy of the tangle.

**Manage a whole town, expand its land, upgrade its places, never fiddly.**
- Every choice only adds: no build depends on current goals, nothing needs tearing down and re-placing. (Melvor's
  Township was fiddly because the best layout changed with what you wanted to do.)
- Upgrades feed the skill web (Idle Fantasy's buildings: a better forge makes smithing better), never replace it
  (Melvor's resource boxes made 5–7 skills pointless).
- **The town grows in place; the regions get outposts** (one town spreading over regions was the
  rejected alternative). The town clears its surroundings and pushes its walls out; expeditions open outpost sites in the regions
  (a mining camp past the pass, a logging post, a watchtower). An outpost is a building far away, its upkeep a line
  in the town's ledger (food and tools out, ore back): no new system. Under-supplied, it slows, never collapses;
  standing orders run the supply. Each new site is a story beat.
- **Supply lines are things to improve and to defend.** Roads, carts, waystations and escorts make a line faster and
  safer. Attacks and disruptions are the threat system extended outward (random timing, preparation decides), and
  farther outposts are more exposed; a raided line slows its outpost and loses some cargo, never collapses, and orders
  reroute or wait it out without the player. Outposts grow their own character and people, small stages for
  mini-stories (WoW's outposts carried much of its worldbuilding).
- You choose what to build; the town decides where, on a map generated per save that fills in as it grows.

## People, as built

How people stand today, moved from their row in `systems.md`. Arrival policy is the A/B target. Notables never die. A
person's name is content beside their lane (`name_key`), which the page fills into any text's `{<lane>}` slot
(`app/ashfall_app/rules/checks/text/name_checks.py`; contract/wire/text-and-numbers.txt, "Text and numbers"); one name per person in every save for
now, the per-save draw from a pool still planned.

**A person who matters is written into the story when they join or leave; the rest are a daily mention.** A journal
of daily life writes up the first stranger at the fire, and stops writing up each of the five who came today; at most
it mentions them (owner, 2026-11-13). Which a person gets is authored on their lane (`told`, `line` or `mention`,
required of every ruled lane), never a count threshold: a late arrival can matter and an early one may not. A `line`
person is told by the story lines of the outcome that joins or leaves them, kind story so they reach the strip and the
chronicle's Story; the loader refuses one whose joining or leaving writes no story line of its own, a counted join
aside, since that person came earlier and was told then (`app/ashfall_app/rules/checks/people/people_checks.py`). A `mention`
person writes no line of their own: the loader gives each outcome that moves one a mention line with no text, so it
lands in the save's log at the second it happened, and the page words each game day's mentions of a way as one line,
from the `[people]` bands for how many came or went, drawn by a shuffle bag keyed by the save, the way and the band
(`app/ashfall_app/rules/people.py`, `app/client/src/game/town/people.ts`; contract/town/people.txt, "PEOPLE"). The bands are words,
never a count, after A Dark Room, whose arrivals read as a stranger, a family, a group or a convoy by their size. The
mention is decided in code and written by authored lines: no frequency word anywhere. Every person in the shipped
chapters is `line`, since each joining so far is a beat with lines of its own. Rejected: a per-person line for everyone, which
buries the people who matter under a roll call once groups arrive; a count threshold (the first N get lines), which
the owner ruled out; and wording the mention on the page from the view's joined unlocks, which carry no time, so a
return spanning days would collapse into one line at the wrong second.

**The mark: who keeps their own split.** A person's lane carries a second authored field beside `told`: whether they run
their own split or are handed to their group (`LaneBar.own_split`; a group is a pooled lane their lane names, so each
person is in one group). The story sets and clears it, on the join and in a later outcome, never by arrival order or a
headcount, and the page never sets it. It is not the notable tier: notables never die, a promise to the player, while the
mark is given and taken by the story, so fusing them would make losing a mark expose a person to death. Content will often
mark notables; the two fields stay separate. **A marked person with one card to run has nothing to tune** (#933): unused
share idles and never moves to another card, so lowering a lone card's share only wastes the person's time. The engine
holds that card at all of their time (a save, a retire or a rebase that leaves it lower raises it, and a retired card's
share passes to the one left), and their row and page read "working" and the card in place of a split; a second card to
run brings the split back on its own. The player can still take the card off, which idles them. Until a cast that counts
that card resolves, the person keeps their split: working the card or idling it steers who the cast picks, so it is a
choice, and they count among the things to tune. **A cast changes nobody's work; the player's share takes the role
up**: the cast only offers the role's cards, those whose `requires` name the cast feature, and the person keeps
their crew or split until the player gives one of them a share (or face-taps it). From then they leave their crew and
their split runs only the role's cards, so one role card takes all of their time; a share set back to 0 returns them
(`app/ashfall_app/api/contract/town/casting.txt`, "The pick"). A story moment that rewrote a split the player set was
the rejected shape. Staying in the crew beside the role's cards was the preferred shape; it waits on a crew member
counted in part (the groups design's known gaps). The Town view draws a
row per marked person and per group (`docs/design/opening-screen/town-and-book.md`, "The Town view"); a group's page may name a person tied to it from an authored field when
content has one.

How many things the Town view asks the player to tune (a person keeping their own split with a choice in it, more than
one card to run or one a pending cast counts, or a group with a joined member who does not; a station such as the pot is neither) is a feel, "five-ish" by the owner's reckoning (2026-11-25), with six already "a bit much" (2026-11-26), so it is
a readout and never a check: `app/tests/readouts/rules/town.txt` lists, at each chapter's end, who keeps their own split with more than one card to run, or one a cast still to come counts (an
approximation from what the content declares, said in its module) and each group with its members, by id, and beside each crew its size, its multiplier and the spread between the
largest and the smallest, a readout like the rows, never a check. Notables keep their own split: the story is written around them as individuals. A
newcomer the story does not single out is handed to a group at the moment they join, by the join or by a trigger of
their arrival's answer that clears the mark and writes the line that says why, so a save already past the join gets the
same change at its next load. A crew's copy of a town card unlocks with the card's person copies: the chapter merge adds it
to any outcome that unlocks a person copy, for the crews that chapter declares (`rules/groups.py`, `with_crew_unlocks`);
the join fallback (`with_group_unlocks`) hands a crew only the copies no outcome unlocks.

**Groups follow the kind of work** (#337, #569; owner, 2026-11-27). A crew does one kind of work and holds every job of that kind. There are
two crews from the first family's day, split by kind so two different jobs run at once, each under its own split: the
field crew and the hearth crew, which share the staples; the road crew keeps its own kind. A job says its kinds once, in
its town card's `kinds` (`[]` when it is not crew work), and each crew declares its `kind` on its lane: the loader fans
the card out to every crew whose kind it names. A crew is never listed in a town card's `lanes`, and a card any crew
member can do must say its kinds, or `kinds = []` (`check_crew_work` in `app/ashfall_app/rules/groups.py`), so a new job
cannot silently miss its crew. A person's own limits shape their own list and never their crew's: a member who cannot do
a job leaves it on the crew all the same. The early companions join the crew whose work suits them; where a person already
has a hand-written card for a job the crew's list names, a town card's `own` lanes say so rather than expand a second one.
A newcomer goes to the smallest crew they can join: a lane lists `crews`, and the loader sets its group to the smallest of
them by arrival order, a tie to the first listed; a person only one crew can take lists that one, and a person the story
places in a crew names `group`. Never by names.

**A crew's size is its multiplier.** A crew card runs at its share times the crew's free members, linear and uncapped
(engine `crewed`), whoever of them could do the job alone, so the spread between crews is a balance readout, kept even by
the smallest-crew rule.

**Who can do which job.** Everyday work (cooking a stew, digging clay, weaving wattle) goes to most people by default,
withheld only where the story gives a reason someone could not (a child, an injury, a role that rules it out); skilled
or story-bound work goes to whoever the story fits (owner, 2026-11-14). Every card on a player's lane has a town copy
naming it in `twin_of`, or an `only_player` tag saying why not (alone, story, self, fight, magic, station, project), checked by
`app/ashfall_app/rules/checks/people/player_checks.py` and `app/tests/rules/checks/test_player_only.py`. No person's list holds a job another beats
outright (the same outcome, at least as fast, at no extra cost), checked by `app/ashfall_app/rules/checks/cards/choice_checks.py`.
Balance follows these: wide access is retuned in costs and rates, never withheld to save a number.

- **A new job is said once.** A job offered to someone nobody has set to it is told in the story strip once, in the page's
  own words; the owner missed that a villager could take a new craft among the Town tab's many dots.
  - The job is the unit, not the lane: one town-card definition fans out over many lanes, so cards sharing a label key on
    lanes of the town are one job. One line names the job and the person when one person has it, the job alone when it
    fans over several, and a person's several jobs or the town's several name no job. Never a line per lane or card.
  - One line per step, so a step offering many jobs reads as one line, with no count and no "!".
  - Not an offer: a card that arrives at work (a mix, rule, queue entry or run holds it), a card of someone who joins in the
    same step (the arrival's own lines say it), the player's own cards, and the first view of a page.
  - The dot follows: a person's Change and the Town tab wear the quiet dot while a task of theirs is unseen, kept across
    reloads; the tab dots again whenever a task arrives that the last draw did not hold. The tab's dot comes only after
    the first view, so a reload leaves Change as the marker.
  - Fit: the page already words some lines itself from `ui.*` templates (a skill's top, a fight tally); this is one more,
    off the card's label and the lane's name, with no authored line per card.
