# Step 1 rulings: what the reset keeps, reworks and drops

The design session's rulings on the six readers' verdicts (`<slice>.jsonl`, `<slice>-notes.txt` beside this file).
A row in a jsonl stands unless a ruling here overrides it. Where these rulings and `docs/decisions/` differ, these win.

## Cross-cutting rulings

**S1. Every stretch names its moving limit.** A stretch of the path (and later its build sheet) states which old
setup stops being good enough and how: a new method that replaces an old one, a new consumer of an old store, a new
demand, a season's demand, a path pick, or a loss. A stretch that adds only new cards and leaves the old best mix best
is rewritten. This is the day-22 fix, and every reader found its absence (systems M-no-drift, story spine-gates and
regions-as-acts, days-22-53 season chores).

**S2. Gates are story points and goals the player can see.** No hour thresholds, arrival counts, save-time floors or
hidden countdowns (drop M-clocks, M-count-gates, M-typical-sharp, ask_wait, the save-time floors). Skill levels still
open things, and the player sees what each level opens ("levels mean something"), but no story beat waits on a level
the player has no reason to be raising.

**S3. The editor names the binding line.** Each open goal shows when it lands at the current mix and which store
limits it (systems M-binding-line). Fixing one names the next. Facts only, never a suggested fix.

**S4. Seasons stay, run on the game clock, and may move the binding line.** The three-week breath (Still, Drift,
Clear) is the bible's best moving limit (bible-world YR-*). The rule "a season adds and raises, never lowers" goes: a
season may lower a yield or add a demand, so a different line binds. It never destroys stores and never kills by
neglect alone. Each return of a season brings a demand its last pass did not (days-22-53 S-still/S-drift2...).
Content is keyed to story point, and may also key to season where it says so.

**S5. Prestige becomes path picks.** At a few big milestones the player picks one of a few ways a skill behaves; the
others close. A pick is an offer (lasting, counted, read by later lines) whose kinds each do something different (the
one-pot rule). A pick applies modifiers and opens or retires cards; a retired card greys every saved mix that holds
it. Candidate moments are the region turns (B17, B26, B37, B45); the path places them. Drop Push past, nodes, the
carry window, the move pick.

**S6. Long absence: levels held at the story's top; practice is a card.** A skill's level stops at the top the
current story uses, and XP past it is not kept. A skill at its top offers a practice card, a card like any other that
the player chooses to put in a mix. Its output is a store with a cap sized to what the next part can use, and when the
next part opens that store pays out as a faster rate, never as instant levels. So a head start comes from a choice
the player made, at the cost of whatever else that share of the mix would have done, and nothing about being away is
special. Being away never beats playing. (Owner, 2026-12-17: "'practice' is just a type of skill ... Same card as any
other". This replaces a hidden store and removes the clash with `pacing.md`'s rejected banked time.)
**S6a. Practice can go into a person instead (design session, 2026-12-17, owner invited the idea).** The practice
card has two targets the player picks between: yourself (the capped head-start store above) or a townsperson who
works that skill. Teaching moves that person along their own track: their crew gains a method or rate the player
can see, they get new lines, and at the top of their track they can take over work that needed the player, which
frees a share of the player's mix. Each skill has one or two authored people who can learn it, so who to teach is a
choice between people, and a person taught far enough changes the town and the story's lines about them. Coming back
from time away then means finding a person changed by what you set going. Teaching uses the crews system (S14) and
the person's authored lines; it is not a new store.

**S7. Every offer has a real, bounded cost on each answer and a reaction to each outcome:** done, declined, left,
lapsed. Overrides `story.md`'s "declining costs nothing". Offers that are a 5-10% modifier answered the same on every
route are cut or folded (days-3-21: the ~22 asks of days 9-12; days-22-53: the five food-or-build arrival offers).
O-price, O-first-iron, O-first-run, O-book and the D-143 ask shape are the model.

**S8. A fixed, authored cast.** Per-save casting, tiers, souls from the seed, risen roles cast by count, ranked pools,
"world's pick" deaths and arrival rates in code all go. The tracker, smith, scribe and cellar boss are named people.
The arrival pool is mined for fixed people (bible-world AP-header list). Each arrival group gets faces or is merged.

**S9. Reveals keep their place and gain a decision beside them.** The pure-reveal beats (B5, B9, B16, B30, B36,
B38-B40, B42, B44, B47, B48, B52) are not cut: each stretch they sit in also carries something to choose. B20 (the
death) becomes a risk the player took with odds shown. B32 becomes a dilemma with both costs shown.

**S10. Cascades get a home.** Economy magic (growth on fields, bindings on walls, light for night work) is where
cascades live, alongside the combat chain (rule 3). Expeditions where who goes matters are built; they are the best
people-and-stakes decision available.

**S11. Joy is added.** The world is all grief and work. Add set pieces: a first proper supper, a birth and a naming,
the Clear morning as a custom, music, a game night. Cozy lines run beside loss lines for every regular.

**S12. Endings answer the player, then stop, and each has two routes.** E-c and E-d each need a second way in. The
close is finale groups plus an epilogue pool (Gotobed's shape). Something stays to tinker with after the ending.

**S13. Readability wins over spare style.** Full sentences, plain referents. The clipped lowercase journal and beat
lines, "fragments" as a motif (C-motif-5), and dialect words that need decoding (smoor, nithered, reek, starved for
frozen, docket, arrears) go. `story.md` and `knowledge.md`'s calls for clipped lines are overruled.

**S14. Town work is crews of named people.** Buildings set what a crew can do (methods, caps); who is in a crew and
how many set the rate. With a fixed cast, a death or a departure is an authored fate the player can see coming.

**S15. Every limit gets numbers in Phase 2.** Fat (food vs light vs medicine), seed held back, the Still's sickness,
fuel for the cold post, and the week table's "what is short" ladder are prose today and become tinkering limits with
costs and rates.

**S16. Length is a result.** The 84-day frame, beats sized to day bands, "four beats a week" and "the same rate in
region five" are dropped as targets.

**S17. New systems are welcome when they make the game more fun** (owner, 2026-12-17: "I'm not opposed to new
systems, if it makes the game more fun", and "if you end up stumbling across more things that look like they could
be fun, engaging systems I'm also down to add those"). The fit pass still runs (what is it an instance of, what
already does that), but "extend rather than add" no longer wins by default: a new system that gives the player a new
kind of decision or tinkering beats stretching an old one to fake it. Every writer and reviewer proposes such systems
when they see one, in a "Systems worth adding" list with what the player decides in it.

**S18. Every choice colours the ending, and leaves marks before it** (owner, 2026-12-17: "an ending but decisions
you made were reflected in it and colored it. Alongside the day-to-day reflections, of course, like gotobeds has").
- **The close is built from the player's run.** Whatever ending plays, its finale groups and epilogue lines read the
  player's choices (offers, picks, who was taught, who lived, how the town was run), so two runs to the same ending
  read differently. Minor variants of an ending scene are cheap and welcome: a scene with a version per state, first
  match wins, base last. Plan the epilogue pool wide (Gotobed's ~14 groups is a floor, not a target).
- **Day-to-day marks.** Every choice the player makes is seen or heard before the ending, in a line, a scene change,
  a person's chatter or a journal entry (Gotobed's principles.md, "Every choice leaves a mark"). Each stretch's
  build sheet keeps a coverage table: choice → the lines and scenes that read it. A choice nothing reads is a gap.
- Every mark line says when it is true, and is true in every state it can play in.

**S19. New systems arrive as the game goes on, each when the story needs it** (owner, 2026-12-17: "introducing
systems as the game progresses could be interesting, if they're actually fun to play"). Late acts get new kinds of
play, not only new cards. The design session's position: fewer, deeper systems beat many thin ones. A system earns
its place if it (1) gives a decision no earlier system gives, (2) changes how an earlier system is played (it feeds
or limits the mix, the crews or the stores), and (3) stays interesting for the rest of the game, not one stretch.
A proposal that fails (2) or (3) folds into an existing system as a feature. Each act introduces at most one or two
that pass, and the fun lens tests every one. Not a quota: an act with none that pass gets none.

**S20. Nothing is kept for the owner's sake** (owner, 2026-12-17 22:54: "we can, if required, rename people I've
met and rework the story from the beginning. No need to keep anything that's not good for my sake"). What the owner
has already played (days 1-2, people met, names, beats up to their save) is no longer a reason to keep something.
The plan's "first two days stay" now means "they are good, so start from them", not "they are fixed": change them
where the new path is better for it. A name, person or beat stays because it is good. Rulings that leaned on "the
owner has seen it" (L12's reversal, Nest's name under R86) are re-judged on merit in round 2.

**S21. Every exploit gets a DM's answer** (owner, 2026-12-17: the economy reviewer is the rules lawyer asking "how
can I abuse this for infinite money?", and the DM then decides "why this couldn't have been, or if there's some sort
of taboo on it, or if it's allowed and the player gets the consequences of crashing the local economy"). Each loop
the rules-lawyer or economy lens finds is ruled one of three ways:
- **Consequences** (the first choice when it can be fun): it works, and the world answers. Prices move, a store
  sours, people notice, a later line reads it. The player chose it; the game shows what it cost.
- **Taboo:** the town won't do it, said by a person, with a reason in their life; breaking it is possible and
  costs trust, lines and help.
- **World reason:** it can't work, and the reason is stated on screen before the player tries (S2's rule that
  facts are shown), never a silent cap.
A quiet number nerf with no reason seen is not an answer.
**This covers every breaking lens, not only the economy** (owner, 22:59: "a lot of the adversarial reviewers are
that same idea with different lenses, but there's a couple outliers like the psychology"). Rules-lawyer, economy,
timeline, who-knows-what, survival-realism and canon-crossdraft are one stance, the player poking the world, aimed
at different targets: the stores, the clock, what people know, what the land allows, what the files say. Each hole
they find is answered the same three ways (it can't, and here's why; nobody does that, and here's who says so; it
happens, and here's what follows). The outliers judge something else and keep their own fixes: grief-psychology and
group-trauma ask whether a person or the town rings true, fun asks whether there is a choice worth coming back
for, cold-reader asks whether a line reads in one pass.

**S22. Design for a player who wants to come back once or twice a day** (owner, 2026-12-17 23:02: "I visit as often
as currently required. I would prefer to *want* visit (and have something to do) around once or twice per day.
Loose 'feel' rule-ish"; 23:03: "three to five times is also fine, that works, too, as long as it's me going 'ooh
yay' rather than 'ugh not again'"). A feel rule, never a quota or a gate. **The axis is pull, not count:** visits
come from wanting to see what happened, never from fear of losing something.
- Most days want about 1-3 visits; a busy day (a story peak, an arrival, a fight) may pull for more, and that's
  welcome (owner, 23:04: "if a day wants more visits I won't say no, I just have a general preference of 1 to 3 ish
  for most days"). Rhythm, not a flat rate: quiet days and busy days both.
- The old game pushed for more visits than that. Judge the design at
  two cadences: B (about 12 h apart), where a visit must feel complete and nothing is lost; and A (3-5 a day), where
  each extra visit should find something worth a look ("ooh yay"), never a chore ("ugh not again").
- Push is out: no cap that fills and wastes between two visits a day, no short clock that lapses, no offer that
  expires in hours, no upkeep that must be tended several times a day. A store that binds binds on what feeds it,
  not on a cap that a 12 h gap overflows.
- Pull is welcome: something finishing, a person changed, a new line, a project crossing a visible mark, a result
  of a mix the player built. Seeing it sooner is the only gain from coming back sooner.
- Upkeep chores are push even when small: a decision that has one right answer every time, asked every visit, is a
  chore. Automate it or make it a real choice.
- Each of those one or two visits finds enough to do and decide that it feels like a visit: a mix to rebuild, a
  choice, something new to read. The day-1 feel (plenty to do, new things to see) is per visit, not per hour.
- Waiting stays felt in effort, not hours (plan): a big thing a few days off is fine if each visit moves it visibly.

**S23. Real choices come back, more than once, and the player can tell it was them** (owner, 2026-12-18: "I especially
like earlier choices coming back to you throughout your play. Players love that, having real choices come back to them
later, sometimes repeatedly, especially when it's clear that it's a choice they did (though ... they also have to know
their choices have consequences, but without spoiling the story; gotobeds does this well, but it's a shorter game)").
Extends S18, which asks for one mark per choice. Over five months one mark is forgotten.
- **Shown, not told** (owner, 2026-12-26: "I would say show-don't-tell", and "there's a balance between "make the choice clear"
  and "shove it down their throat""). The card gives what each answer costs and does now, clearly enough to tell them apart. It never
  says that something will follow or how somebody will take it: a look or an act in a scene shows that. Only the first question of
  the game says, once, that choices come back (`card_stay_told`). Two answers are never the same thing underneath.
- **Echoes have a spread.** A real choice (an offer that changes a person, a place or a price; a pick) is heard soon after,
  again in a later act, and at the finale or close. Small daily answers need only their S18 mark.
- **Some echoes do something.** At least part of them change what is possible: who turns up, what is offered, what a job
  costs, what someone refuses. The rest can be a line.
- **Each names its cause.** The scene says what the player did, in the words of somebody it touched, so it can be
  recognised months later. No "X will remember that" notices. A Book or journal entry keeps the choice findable.
- **Each echo adds something.** A repeat moves on: a person has thought again, a result has grown. Never the same line twice.
- Yes, no and left each have their own. Nothing punishes having been away.
- The spread is a readout for writers, never a count to hit.

## Settled conflicts between files
- B5's gate: no level gate (S2); it lands on a story point.
- N3's name: given in play by the town; which person names them is the path's call.
- F4 overlaps B32: F4 merges into B32's outcome.
- F5's watchtower: drop unless the path needs a watchtower.
- creatures.md vs spine on B38's ledger, C-promise-17 vs mysteries.md on Q6: the path decides; the bible follows.
- The "kept rumour" wording: stories of kept ones travel without a place named.
- Faction members drawn from pool people: they become authored people (S8).
- Week-two asks naming Martin for the hut door against week three's Richard: the cast step settles who lives where.

## Owner questions this step raises (for the step-10 checkpoint)
- None open. (S6 was settled by the owner on 2026-12-17.)
