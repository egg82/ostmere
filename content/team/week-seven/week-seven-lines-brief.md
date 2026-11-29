# Week seven: the writers' brief

Spoilers: under `content/`, never shown to the owner. The spec is `week-seven.md` (beats, side layer, canon ids); the data
will be `day_forty_three.toml`, `day_forty_four.toml`, `day_forty_five.toml` and `day_forty_six.toml`, where every key
below reads UNWRITTEN. The states below are the design's expectation. **Before the writers start**, regenerate them with
the simulator's `--lines` (`docs/design/weeks/week-seven-plan.md`, item 12) and replace this file's "States" notes with the
generated lists; a line written against the expectation alone is a draft.

## How the lines get written

As weeks one to six, unchanged: three blind proposers (Sonnet), one lens each (below), every key plus one alternate per key
marked H; a critic scores the drafts blind on `../rubric.md` plus *true in every listed state?* and *reads alone?*; the lead
picks line by line; code checks length, the must-nots as a scan, and three-word echoes against content prose and every
shipped line before them; a fresh agent's voice pass reads every picked line and label in player order after night 42's
last lines, and writes the labels. One batch per chapter, in chapter order; the journal's notes are a fifth batch.

Each proposer's input is this file, its lens, and nothing else from `content/`. Facts are given as attributes, not phrases.

**This week's risk is B30, B31, B33 and W14.** Model drafts of B30 will explain the room ("your old cell", "where you
slept", "you remember", "a shiver of recognition"); the beat is objects: a door, a mark like the wrist's, a cot, a cup,
marks in groups, the last group unfinished, and nothing said about them. B31's drafts will make the old man a sage
("ancient wisdom", "the price of power", "magic demands"); he is an old man who doesn't want to teach, saying plain things
about holding and carrying, and "what you remember" once. B33's drafts will translate ("it names you as...", "keeper",
"guardian"); the scribe sounds out a word nobody knows, and Sorrel's wrist gives the same word. W14's drafts will grieve
for the reader ("tragically", "the cold took him", "if only"); the facts are a cart, a burning at first light, the words
and his name, and nobody saying anything. The critic reads "Says the feeling?" first, then "Too neat?" for B30 and B33,
then "Brighter than planned?" for W16.

## Rules for every line

- **Voice:** the shipped lines'. Second person, present tense, lowercase, plain. One or two short sentences. A turn the
  reader completes, never stated; no feeling named, no moral. Dry about the player's own choices only.
- **Every line reads alone** (`docs/adding-content.md`): the game can show any one line with nothing round it. A he, she,
  him, his or her points at a person named in the same line; otherwise name the person (the slot) or use the word the
  content already uses for them ("the old man", "a walker", "the girl"). Sorrel and the tracker are "they", and a "they"
  with no one named in the line is rewritten.
- **Length:** median 45 characters or fewer, 90th percentile 75 or fewer, per chapter.
- **True in every state.** Most of this plays on return. Never say when, in real time, anything happened, or how long it
  took. B30 to B33 name no hour (each step can be tapped any time from its morning).
- **People:** Lucy by name; the shipped slots `{n2}` (Martin), `{n3}` (Mary), `{n4}` (Edward), `{n13}` (Sorrel), `{n14}`
  (the fiddler), `{n15}` (his wife), `{n23}` or "the bedesman", `{n24}` (Marian), `{n25}` (Nicholas), `{n26}` (the old man,
  named since O-first-iron's answer); the tracker `{tracker}`; the smith `{smith}`; the scribes `{n31}` (Agnes), `{n32}`
  (Simon), `{n33}` (Jane) once W8's last line has named them, "a woman with ink in her fingers", "an older man", "a girl"
  before; the scribe `{scribe}` from B33's last line on, never a lane slot, because the scribe is whoever the save cast;
  O-hammer's and O-fog's people "four from the next valley", "two from the fog road", never named. What each does, in active
  voice. Lucy never grateful, never sweet, never says much. The old man is short with everyone.
- **Fights:** plain, one short line, won or lost, never gory. A long absence folds into one count line. The deep walk's
  lines never name who was sent (the lanes vary); "the walkers", "whoever went with you".
- **Must-nots (all lines):**
  - no "magic", "spell", "mage", "arcana", "spellcraft", "wayfinding", "ward", "anchor", "tithe", "rule", Chequer, keels,
    holders, seal, faith, the burn, Drift, Clear, Still or any season name; the weather is described, never named;
  - the Still (W1, SL47, SL50): no wind, fog in the low ground, the steam flat over the hill, the drum heard; never "eerie",
    "silence like", "holding its breath";
  - the lamp line (W2, W3): lamps and rope; the lamp found inside the mouth, set down square, still lit; never that the stone
    things moved it on purpose, wanted anything, or "accepted" anyone;
  - the room (B30): a low door, a mark over it the same as on your wrist, a cot, a cup on the floor, marks in groups by the
    cot, the last unfinished; never "cell", "chamber", "bed you slept in", "yours", "remember", "home", "before"; never a
    count of the marks; never the cellar's board named (the player completes it); the stone things step round, nothing more;
  - the salamanders (W4): glowing at the gills, in hot vents, a lamp going out cold with oil still in it, a bite frosting
    skin white; never "lizard", never "fire", never that they eat heat in words;
  - the irons (W5-W7): the smith's charcoal joke; red for a breath, black all at once, frost on the anvil; the cold up the
    arm, the palm white; "not like that", once; never that the player did it wrong in any other words;
  - the old man (B31, SL48): reluctant, short; the plain sayings (a thing that keeps going needs something to hold it, and
    what holds it carries its weight; stone holds small things, if you feed it; only a mind holds big ones; what you
    remember is the dearest coin; nobody knows where it goes); never "power", "price", "ancient", "secret", never his age,
    never where he learned it, never a word that connects the coin to the player's own forgetting;
  - the scribes (W8, W12): the box in oilcloth, a few books, food and a roof; can't read the pages; the girl asks; never
    "scholars", "monks", never where they came from beyond "the north road";
  - the forge floor and the crack (W9, W10, B32): hot floor, hissing water, the anvil in a ring of dry ash; the fire white,
    a steaming crack from the forge to the wall, too hot to stand on; the old man says it can be held; the player's hands on
    the hot stone, the crack closing, staying closed, a seam of dry ash; never "seam", "surge", "vent" as a power, never that
    it costs the player, never that the post is on it (W10 says only that the post's road runs over the same line);
  - the post (W11, W13, W14): the fire won't draw, smoke along the ground, Marian banks it; sacks frozen stiff; Nicholas
    slept at the post's fire and didn't wake; the cart; sitting up with him; the burning at first light; the words and his
    name; the player tells Lucy and the bedesman what they did at the crack; neither says anything; never "froze to death",
    "the cold took", "because", "your fault", never Marian speaking, never a feeling named;
  - the reading (B33): the room roofed and lit; the scribes read the old letters slowly now; the scribe reads your wrist:
    "the Hollow" and a word they sound out that nobody knows (the lines brief leaves the word to the lead: it is the
    Chequer word, written as sounded, and appears in B33's lines only); Sorrel watches, asks for the old letters, copies
    theirs off their own wrist: a place nobody knows and the same word; never translated, never "keel" explained, never
    that the words mean the same thing about the two of you;
  - the owl (W15, W16): a low call in two notes, nearer; the hunters won't go out; an owl the height of a man on the hall's
    ridge, a face like a dish, looking down; lifts off without a sound; bones on the line, picked clean; never "omen",
    "watching you", "knows";
  - no line judges any answer to O-hammer, O-fog or any job's yes or no;
  - no proper noun but Lucy, the name slots and "the Hollow" (B33 only).

## Voice exemplars (shipped)

Read the exemplar tables in `../day-two-lines-brief.md`, week four's I1 set in `day_twenty_two.toml` (the second Still's
turn, which W1 answers), and week six's shipped lines in the four `week_six/` chapter files. Reuse no phrase from them;
three-word echoes are checked in code.

## Lenses

`python3 content/team/tools/draw_lenses.py week-seven-lines --writers 3`:

| Writer | Lens |
|---|---|
| writer-1 | the rule someone keeps breaking |
| writer-2 | the oldest thing in it |
| writer-3 | what is traded for it, and who sets the price |

A lens is a way into the line, not a topic; a line that cannot take it plainly ignores it.

## The lines

Each entry: the moment, the beat or side beat, the facts as attributes, the expected states, anything special.

### Day forty-three (43a-43d)

**l_w1_1 to l_w1_3** (W1, H each). Fields: down · dread · none. Facts: in the night the wind drops and doesn't come back;
in the morning fog in the low ground; over the far hill the steam from the shaft spreads flat under the fog, a lid; from
the yard, in the quiet, the drum in the shaft turning. States: on return on every route; the babysitter present. Special:
answers week four's I1 without echoing it; the last fact is the drum.

**l_fish_again** (SL47). Facts: on the warm stream the fog flat on the water; the pale fish rise under it and hang there.
Special: "again" may appear once here, plainly; nothing else of week four is quoted.

**l_w2_1, l_w2_2** (W2, H). Fields: up · wry · opens the near question. Facts: Lucy says it at the fire, out loud: the
stone things went for everyone but you; she sends the walkers with lamps and a coil of rope to the gallery's mouth; "so you
can find your way back". Special: the joke is that she says the thing everyone was not saying.

**l_way_shown** (`lamp_way`'s card shows). Facts: lamps, rope, stakes for the rail; Lucy to the walkers.

**l_w3** (W3). Fields: up · wry. Facts: the last lamp left at the mouth; in the morning just inside, set down square, still
lit; the stone things where they stood. Special: the joke nobody laughs at is "square".

**l_b30_1 to l_b30_5** (B30 ★, H each). Fields: down · yes_but · dread · time · pays the near question; canon C-beat-30,
C-beat-209. Facts: you walk in alone past the lamps; the stone things step round you; at the gallery's end a low door;
over it a mark cut in the stone, the same as the one on your wrist; inside a small room: a cot; a cup on the floor by it;
by the cot, scratched in the wall, marks in groups, the last group unfinished. States: on return or present. Special: the
mark and the wrist are one line (l_b30_3); the last line is the unfinished group; no line after it.

**The chip**: `ashed`'s words are shipped.

### Day forty-four (43e-45b)

**l_go_down_shown** (B30's outcome: the deep walk and the go-down cards). Facts: Lucy: past the spring is no place to walk
alone; take someone. Special: names no lane.

**l_w5_1, l_w5_2** (W5, H). Fields: up · wry · opens the near question. Facts: `{smith}` holds up a bar of iron in the
tongs; the forge eats charcoal like a horse eats hay; you put heat in the forge's stone, why not in iron, so it stays hot
off the fire. Special: "they" needs `{smith}` in the line.

**l_w4_1, l_w4_2** (W4, H). Fields: down · dread. Facts: past the Warm's spring the galleries go down; the rock hot to lean
on; salamanders glowing at the gills in the vents; a walker's lamp dims and goes out, cold, the oil still in it; a bite on
a walker's arm, the skin round it white with frost. Special: "his" needs "the walker" in the same line.

**l_w6** (W6). Fields: up · wonder. Facts: you put heat in the bar; off the fire it stays red for a breath, longer than iron
should; `{smith}` whistles; it goes black all at once; frost on the anvil under it.

**l_w7_1, l_w7_2** (W7, H). Fields: down · grim. Facts: the third bar snaps back; the cold runs up your arm; your palm comes
up white; the old man at the forge's door takes your hand and turns it over; "not like that"; back to the fire; asked how,
nothing. Special: "not like that" is the line's only speech.

**l_hammer_1, l_hammer_2** (O-hammer). Facts: four from the next valley, who heard the hammer in the still air and walked
toward it; Lucy asks where they'll be most use. Each answer's line plain (the food, the building).

**l_stew_salt** (SL48). Facts: the old man eats Lucy's stew at the fire; says it's too salty; Lucy says nobody asked; he has
a second bowl. Special: "he" needs "the old man" or `{n26}`.

**l_j_deep_rope, l_j_forge_hood** (the jobs; each with its no line). Facts as `week-seven.md`, "Lucy's jobs".

**l_b31_1 to l_b31_6** (B31, H each). Fields: up · yes_but · grim · trust · pays the near question; canon C-beat-31,
C-beat-210, C-magic-20. Facts: in the morning the old man sits you down by the forge; he doesn't want to; a thing that has
to keep going needs something to hold it, and what holds it carries its weight; stone holds small things, if you feed it;
only a mind holds big ones; the dearest coin there is, is what you remember: it buys more than a forge-load of coal and
leaves almost no ash; you ask what happens to what's spent; he doesn't know; nobody does. States: on return or present.
Special: one saying a line; "nobody does" is the last line; no line after it explains.

**The chip** (the voice pass's, UI register): chip_foul_air ("bad air below" or the pass's) and its hint dot.

### Day forty-five (45c-46b)

**l_w8_1 to l_w8_3** (W8, H). Fields: up · warm. Facts: three in from the north road; a box wrapped in oilcloth they won't
put down; a woman with ink in her fingers, an older man who carried the box, a girl who asks what everything is; books, a
few; food and a roof; shown the deep pages, they turn them over and can't read them; the girl asks if they can keep
looking; Lucy says the hall's end is dry. Special: the last line names `{n31}`, `{n32}` and `{n33}`.

**l_p8_shown** (P8's card shows). Facts: a dry room at the hall's end with good light, shelves, a table; Lucy.

**l_w9_1, l_w9_2** (W9, H). Fields: down · dread. Facts: the forge floor hot through a boot; water thrown on it hisses; the
anvil in a ring of dry ash on wet ground; `{smith}` won't stand in one place.

**l_bedesman_floor** (SL49). Facts: the bedesman lays his hands flat on the forge floor, the way he does on warm stones;
takes them off quick; says nothing; doesn't come to supper.

**l_w10_1, l_w10_2** (W10, H). Fields: up · dread. Facts: in the night the forge fire goes white; a crack opens across the
yard from the forge to the wall, steaming; the ground along it too hot to stand on; past the wall the post's road runs over
the same line; the old man at the crack says it can be held, and looks at you.

**l_b32_1 to l_b32_5** (B32, H each). Fields: down · no_and · grim · people · pays the near question; canon C-beat-32,
C-beat-211. Facts: you kneel at the crack's lip; your hands on the hot stone; you hold it, the way the old man said; the
crack closes along its length; the steam stops; it stays closed; in the morning a seam of dry ash across the wet yard.
States: on return or present. Special: the last line is the ash; nothing about the post.

**l_j_page_shelf** (the job; with its no line).

### Day forty-six (46c-49d)

**l_w11** (W11). Fields: down · grim. Facts: at the post the burners' fire won't draw; the smoke lies along the ground; `{n24}`
banks it twice and it sulks.

**l_j_post_wall** (the last job; with its no line).

**l_cloths** (SL50). Facts: the children hang cloths on the racks overnight in the fog; in the morning they wring them out
into a pot; clean water, a cupful a cloth.

**l_w12_1, l_w12_2** (W12, H). Fields: up · wonder · opens the near question. Facts: in the half-roofed room the scribes lay
one of the deep pages flat beside your wrist; three of its marks the same as three on your wrist; `{n33}` puts her finger on
each.

**l_w13** (W13). Fields: down · grim. Facts: the carts back from the post; its stores frozen solid in the sacks; the sacks
stiff as boards.

**l_w14_1 to l_w14_4** (W14, H each). Fields: down · grim · people. Facts: `{n25}`, the burners' son, slept at the post's
fire and didn't wake; `{n24}` brings him in on the cart; the town sits up with him by the fire; burns him at first light;
the bedesman says the words and `{n25}`'s name; afterwards you tell Lucy and the bedesman what you did at the crack;
neither says anything. Special: "slept and didn't wake" once; the last line is "neither says anything" or the lead's
equivalent; `{n24}` never speaks.

**l_b33_1 to l_b33_6** (B33, H each). Fields: up · yes · warm · stores · pays the near question; canon C-beat-33,
C-beat-212. Facts: the room roofed and lit; the scribes reading the old letters off the deep pages, slowly; `{scribe}`
reads your wrist: "the Hollow", and a word they sound out that nobody knows; `{n13}` watches; asks to be taught the old
letters; copies the only ones they have, off their own wrist: a place nobody knows, and the same word. States: on return
or present. Special: `{scribe}` may appear only from the line after the cast (B33's outcome lines come after its parts, so
every B33 line may use it); "they" for Sorrel needs `{n13}` in the line; the last line is the same word.

**l_fog_1, l_fog_2** (O-fog). Facts: two from the fog road, who walked toward the forge's glow and the lamps; Lucy asks
where they'll be most use.

**l_w15** (W15). Fields: down · dread · opens the night's question. Facts: at night, from the low ground under the fog, a
call, low, two notes; again, nearer; the hunters won't go out.

**l_night_49, l_w16_1, l_w16_2** (W16, night 49, H). Fields: up · wonder · pays. Facts: dusk on the last night of the fog;
an owl the height of a man on the hall's ridge; a face like a dish; looking down into the yard; nobody moves; it lifts off
without a sound; in the morning bones on the line, a mourner's, picked clean. Special: the bones are the turn; nobody
says anything.

**The chip** (the voice pass's): chip_post_frozen ("the post is half frozen" or the pass's) and its hint dot.

## The journal (fifth batch)

Notes, each a line or two in the journal's voice (the shipped notes' register, third person, past tense): `n_salamander_1`,
`n_chamber_1`, `n_holding_1`, `n_holding_2`, `n_seal_1`, the days notes for B30 to B33 (`e_days_11`), and six of Sorrel's
pages (`s_sorrel_book`, still pages 1-6: each a day's plain note in Sorrel's own words, each a little at odds with the day
before, none about letters, a wrist, the scribes, the post or the old man). Facts per note as `week-seven.md`, "The journal
(week seven)". Must-nots as above.

## Labels: the voice pass's, not the writers'

Cards (`lamp_way`, `go_in_alone`, `walk_deep`, `{lane}_go_down`, `forge_iron`, `iron_tyres`, `try_hold`, `ask_old_man`,
`bind_heat`, `scriptorium`, `hold_shut`, `read_the_mark`, `fire_shaft`, `warm_post`, `carry_irons`, `{lane}_sort_pages`,
the town twins, the jobs' one-offs), stores (`ruddle`, `pages`, `iron`, `warm_stones`, `damp`, `post_ice`), chips
(`foul_air`, `post_frozen`), the walk's fight and side (`salamander`, `party`), the pages' titles (`e_salamander`,
`e_chamber`, `e_holding`, `e_seal`), the aims (aim_way, aim_deep, aim_books, aim_post), the scribe's later label, and each
card's upside text. `{lane}_go_down`'s face says the lane walks with you and holds the walk's side while it runs, and that
it does nothing while nobody walks. `try_hold`'s face says the heat won't stay. The pass reads them beside the lines in
player order. A label shown beside a person uses no pronoun that points at someone else.
