# Requirements: the screen, scenes, sound and UI

**Spoilers: beats, questions and cards are named by id, and some ids give things away.**

Written from the build sheets (step 14 of issue 949). Each requirement names what it serves. Paths under "Serves" start at
`content/reset/`, and `format.md` is `sheets/format.md`. Paths under "Carried by" start at `app/client/src/`. "Issue UI" is the part of
issue 949 called "UI: what to fix". Engine, saves and time are in the state requirements.

"The phone" means portrait at 360 pixels wide, the width today's text is measured against (`docs/design/opening-screen/attention.md:17`).
"The late save" means one save from late in Act IV and one from V-5. In one tester's plays those are the visits with the most on screen.

## Today's page is the base

**SC76.** The page is today's, as `docs/design/opening-screen/` describes it: its frame (three columns on a desktop, one on a phone), its picture with the strip of story lines under it, its cards, its stores, its tabs with their names and places, and its text sizes and density. That is where the work starts, not a limit on it: a thing may move, and a whole page may be made new, such as the mix editor, where that makes it better for the player or the new game needs it. A new system that today's page has no good place for gets room of its own in the same look, and is never squeezed in where it doesn't fit. Each such change has a reason that can be said in a sentence. The end result is familiar and not identical: somebody who knows today's page feels at home on it. Without a reason, a thing stays as today's page has it. On a desktop the middle column is the place the player is looking at: its picture, the strip, and its stores. That is the town, until a place's page is opened. The Town tab and a place's page open in the cards' column, so the picture stays in sight, and so does the mix editor. The Book and the Map take the middle as well, as today. On a phone the Town tab has the picture, then the stores, the people and the skills. At 1280 by 800, after the same minutes of play, nothing the player needs often is under a scroll that isn't on today's page. Whatever can be pressed shows it under a mouse, on being pressed and to the keyboard, and nothing else does.
Serves: issue 949 ("Keep the UI, art, accounts and save storage"); the owner, on playing the new page: they expected the original interface with some things moved and even some pages changed entirely, not a completely new one, and found the new one huge, with too much scrolling. Carried by: `css/desktop-frame.css`, `css/phone-frame.css` and what they lay out. Checked by: both pages side by side at 1280 by 800 and at 360 wide, in the first minute, after eight minutes and on the late save.

**SC78.** On a phone the room goes to the work. At 360 by 740, over the cards stand the goal, the camp's level as a thin bar under it, and the strip: about 130 pixels in all. At five minutes into the game at least seven cards are in sight. Over the tabs, by the thumb, is one strip in three parts: what is being done with its bar, which isn't a button, then the mix's name, then Next with its count. The last two each open a sheet upward from the strip. What is being done is what the hands are really on, and while a rule runs it the rule's number stands in place of the mix's name. It shuts on the same button, on the shade and on a choice, and one is open at a time. A line for a store stands under the strip only while one is empty or will be within the hour, and a tap on it opens that store. "Something new" is under the last card. There is a picture on Town, on a place's page and in a longer scene, and nowhere else.
Serves: the owner: "Never enough room on mobile", and other idle games manage it because they have no picture on every screen and no bars with several handles to drag; Issue UI ("mostly on a phone"). Carried by: `css/phone-frame.css`, `ui/hands/hands.ts`. Checked by: a count of the cards in sight at five minutes and on the late save, at 360 by 740, and the first minutes played with one thumb.

## Finding your way

| Going to | Most taps from the home screen | Today, read from the code |
|---|---|---|
| The newest question | 0 to see that it's there, 1 to answer it | 1, a sheet (`ui/asks/asks.ts`) |
| Your own mix, open for editing | 1 | Edit, in a row that scrolls away on a phone (`ui/hands/hands.ts`) |
| Another person's day | 2 | Town, then Change (`ui/town/personpage.ts`) |
| The stores | 1 | Town, then a scroll past the people (`ui/partseat.ts`) |
| The place you were last at, or one a card or question names | 1; 2 from a question, which is opened first, and on a phone 2 from a card, by its mark | Map, then a scroll through its list (`ui/map/mappage.ts`) |
| Any other place | 2 | the same |
| A new page in the Book | 2, and it opens on that page | Book opens on the Chronicle, whatever is new (`ui/book/book.ts`) |
| The season card, the goal | 0 for the short form, 1 for the whole | the goal is in the head; there is no season card |

**SC1.** No place takes more taps than the table gives, on the phone and on a desktop.
Serves: Issue UI ("Too many taps to reach a place"). Carried by: `ui/tabs.ts`, `ui/panelnav.ts`, `ui/partseat.ts`. Checked by: a scripted tap to each row on the late save, which counts them.

**SC2.** A goal, a note and each thing that waits in the coming-home scene leads to one place, card, question or store, and a tap on it goes there (format.md, `leads`). Names inside any other text are plain, and never look as if they could be pressed. Back returns to where the player was, at the same scroll.
Serves: Issue UI; the sheets send the player to pages by name, as in `ii-5:line_page`, `iii-5:nights_left` and `iii-4:wall_page`. Carried by: `ui/back.ts`; the links are new. Checked by: following one of each and going back.

**SC3.** A tab, store, skill page or board isn't shown until the record that opens it holds. Its first showing is marked until the player opens it. Town's tab has no record: it is there once its page has something on it besides its title, and from then on. On a phone that is the first minute, since the picture is there. On a desktop it is the first person other than the player. Until then its slot is empty, and no other tab moves when it comes. A skill's page is its row on the town's page, under the stores: its name, its level, a bar to the next level and what that level brings. Under the bar are the cards on screen that raise it. At its top the row is the name, the level and `skill_top` on one line, with no bar and no cards. A skill that no record opens has its row from the first card on screen that trains it or asks for a level of it, and keeps it. Tapping the level a card asks for goes to that row.
Serves: `i-6/screen.jsonl`, `spellcraft_opens`, `i-7/screen.jsonl`, `map_opens`, `iii-1/screen.jsonl`, `store_ore`. Carried by: Unlocks, `ui/feedback/fresh.ts`. Checked by: one table of screen ids against what the page draws.

**SC4.** The page reports which screen opened, from which one, and which Book page was read, as ids only.
Serves: Issue UI ("Add screen changes to it (ids only)"). Carried by: `telemetry.ts`. Checked by: a client test that the payload holds only ids and counts.

## How a scene plays

**SC5.** A short scene is said in the strip under the picture, as today's page says its lines: no screen of its own, no tap to go on. Short means one or two lines that fit in the strip together, none marked `tap`, told where the picture on screen already is. Any other scene plays in the picture's column, with its own picture above and who is speaking and the line under it, where the strip and the stores are. The rest of the page stays around it. On a phone it plays over the page, and is no taller than what it holds: there is never an empty half screen.
Serves: the owner, who took one short line on a screen of its own for a fault; for long scenes `iii-9/beats.jsonl`, `wedding_eel`, `iv-3/lines-6.jsonl`, `B40.8`, since lines run to 490 characters and scenes to 45 lines. Carried by: `ui/story/story.ts`, `game/story/arrivals.ts`; the long form is new. Checked by: a one-line scene, a two-line one and `wedding_eel`, at 1280 by 800 and on the phone.

**SC6.** The player moves a scene that has the picture's column (SC5) on by tapping anywhere in it, and a line never goes by itself. The scenes of one visit that play there are one run: after a scene's last line the next tap brings the next scene's first, with its own picture, at the top of the column. The button says Next at every step, and Close (`scene_close`) after the last line of the last scene. Only that button leaves; a tap anywhere else does nothing there. Lines already shown stay readable by scrolling up. "Show the rest" puts the whole of the scene that is on, and not of the run, on screen at once, stopping at the next thing to tap (SC8).
Serves: the 45-line scene above, and issue 949's rule that every line reads in one pass. Carried by: `ui/feedback/reveal.ts`, reworked. Checked by: playing `wedding_eel` by single taps and by "Show the rest".

**SC7.** A visit plays its scenes in the format's order. A new picture shows where one ends and the next begins, and there is no press between them (SC6). A short scene comes in the strip after the run. Closing the page in the middle loses nothing: the scene starts again from its first line, in the same versions, and counts as seen only once its last line has shown. A short scene has shown once its lines have stood in the strip.
Serves: format.md, Beats and "All of a scene's versions are picked before its first line plays". Carried by: Story; the resume is new. Checked by: reloading halfway through a scene that sets something.

**SC8.** A line marked `tap` waits for the thing it's about. That thing is marked in the picture by more than colour, and a button with its name does the same job.
Serves: `v-3/lines-2.jsonl`, `in_lamps.first`. Carried by: new. Checked by: finishing `in_lamps` by touch, then by keyboard.

**SC9.** A line marked `struck` is drawn struck through, and a screen reader is told it was crossed out.
Serves: `v-3/lines-2.jsonl`, `road_read.page1`. Carried by: new, a line style. Checked by: a look at `road_read`.

**SC10.** The three voices look different without relying on colour: a person has a face and a name, `telling` has neither, and `journal` is in the journal's hand.
Serves: format.md, Lines (`who`). Carried by: `ui/asks/asknode.ts` (faces), `css/tokens.css` (the hand). Checked by: a look at one scene that has all three, in greyscale.

**SC11.** Somebody who hasn't given a name is shown by the `name` in `people.jsonl`, everywhere on screen. An id is never shown. The name changes at the line where they give it.
Serves: iv-4 gap 42. Carried by: People; the change in mid-scene is new. Checked by: `watson_comes`, before and after its ninth line.

**SC12.** While a scene plays, the people in its `who` stand where its picture puts them and everybody else is at their own spot. The scene's `light` grades the picture as night, morning, day or dusk.
Serves: format.md, Beats (`light`, `who`). Carried by: `scene/scene.ts`, `scene/light.ts`. Checked by: the stills, one for each light.

**SC13.** A scene whose `where` is "nowhere" and which has no lines shows nothing and takes no tap.
Serves: `after-the-ending/beats.jsonl`, `strain_pass_1`. Carried by: Story. Checked by: a count of scenes opened with no line, which must be none.

**SC14.** What a scene puts in the stores or takes out is shown by name and amount under its last line, in the same step, with no press of its own. What comes to nothing isn't shown.
Serves: `i-2/beats.jsonl`, `B7`, `i-3/beats.jsonl`, `WA2`. Carried by: Stores, `ui/ledger/`. Checked by: the stores before and after `WA2` against what was shown.

**SC15.** The close plays through as one sitting, one scene after another, and ends on its own screen with a button that goes on.
Serves: `the-close/beats.jsonl`, `fin_fog` onward, `close_hush`. Carried by: `ui/story/end.ts`, reworked. Checked by: a look at the whole close on the phone.

## Questions

**SC16.** Every open question can be reached from the home screen, newest first there and oldest first on the Book's page "Waiting". Both say who asks, and the page is always complete. On Tasks the newest question stands over the cards, and on no other tab: a new one marks the Tasks tab instead. On a desktop it is a box with its text. On a phone it is one row, as tall as a card's: the asker's face, who asks, and the start of the text on one line. With more than one open, the box or the row has their count at its right end, 44 pixels wide, which opens the page.
Serves: `ii-3/screen.jsonl`, `waiting_page` (GA41), `path/act-3/iii-8.md`, "III-8. From Bridget to the Warm folk's price (B34 → B35, path pick 4)". Carried by: `ui/asks/asks.ts`; the page is new. Checked by: the two lists against the save's open questions.

**SC17.** A question shows its text, then each answer with its cost and what the player has of it, then `told`. An answer that takes nothing as it is given has no cost line, since its text may name a price that runs on. Nothing is paid or settled until the player confirms an answer. What it took is shown where the question was answered, on Tasks or in the Book, and once.
Serves: format.md, Offers; `i-1/offers.jsonl`, `o_bank`; S7 and S23. Carried by: Offers and quests, `ui/asks/asknode.ts`. Checked by: a look at `o_bank` on the phone.

**SC18.** An answer that can't be picked is greyed with its written reason. One that can't be paid for is greyed by the game, which names what is short and by how much. An answer with neither a reason nor a true `when` isn't on screen at all.
Serves: format.md, Offers (`grey`). Carried by: `ui/cards/cardneeds.ts`; the hidden case is new. Checked by: a table test over the three cases. A tester was once shown a hidden answer (`Davy`), so test that case by name.

**SC19.** A question that is never left shows its `holds` line. A question that can be left goes only after it has been on screen, a day has passed and the player has gone past it again, or on the next visit where it is marked `soon`.
Serves: `i-5/offers.jsonl`, `o_deer`; GA2. Carried by: Offers and quests. Checked by: closing the page with a question open for a month, which must leave it open.

**SC20.** An answer that can still be changed isn't listed with the open questions. It is on the page of the thing or person it's about, in a list that opens on closed rows: the question on one line (`row:<offer>`, or else the first line of its card), cut where the line ends, and under it the answer that stands. A tap opens the row to the whole question as its card asked it, with `told` where the card has no other line, and its answers, the chosen one marked, with a price only beside one that takes something to change to. Being in the list is what says that it can be changed, so no sentence does. It never says what ends the chance, since that can give away what is coming.
Serves: format.md, Offers (`change`); the playtest finding that old questions bury new ones. Carried by: new, on the place and person pages. Checked by: the late save's home screen, which lists no answered question except one that `again` has asked once more.

**SC21.** `o_final` can be read side by side, one row for each heading in its text, and one answer at a time on the phone. The settled words are not cut.
Serves: `v-5/offers.jsonl`, `o_final`; its text is the longest of any card and is marked up with headings. Carried by: new. Checked by: a look on the phone and on a desktop.

## The cards

This section and the next answer two playtest findings. In one tester's saved plays from Act IV on, the reader printed 20 to 33 cards on most visits. About nine in ten were word for word the same as on the visit before, and they were most of the words on the page.

**SC22.** The cards are rows in one column at every width, and what is new among them is easy to find. A card's first showing, a new stage, a need met and a changed price all count as a change: the card is marked, and so is the part that changed. In the opening they stand in today's order, under no heading of ours. After it they stand in three groups, in this order: what is new or changed since the player last looked, what is under way, and what could be started. While the player stays on the page, no card already on it changes group or order, in the opening or after it: what changed is marked where it stands. The groups are made afresh each time the page is opened or come back to. A new card comes in, and one that is over goes, only with no finger down and at least 1.5 seconds after the last press on something that can be pressed. One that has waited 8 seconds comes or goes at the next moment no finger is down. What changed while a scene was told is in place when it ends. If the page is scrolled, what is on screen then stays where it is. The page says it is empty (`work_empty`) only when no place's row on it has work that goes on.
Serves: a playtest finding, that long cards of old jobs bury what is new. Carried by: `ui/cards/cardgroups.ts`, `ui/feedback/fresh.ts`. Checked by: the late save after one visit with one new card, which must be first and be the only one marked. And a card low on the open page whose need is met: it is marked, and no card has moved until the page is opened again.

**SC77.** What was said last stands in the strip under the picture, on every tab that leaves the picture in sight: the words of finished cards, short scenes, and the last line of a longer one, with whoever says it. It holds as many of the newest lines as fit whole, the newest at the bottom and the older ones dimmer. A line goes only when newer ones push it out, and then it doesn't come back. It has more room than today's. On a desktop it takes all the height that the picture and the stores leave between them, and never less than today's. On a phone it is three rows, pinned over the cards while the head above it scrolls away. What it says never changes its height, so no line moves a card. A finished card whose words don't fit there is told as a longer scene is. The strip isn't a target: a tap on it does nothing, and the Book is the way to the chronicle (SC52).
Serves: format.md, "A line is said once it has been on screen"; the owner, who missed the story's first lines, and who says that today's page doesn't give story lines enough room. Carried by: `ui/story/story.ts`, `game/story/arrivals.ts`. Checked by: the opening's first minute at a person's pace, after which the lines of `stand_up` can still be read.

**SC23.** A closed card is a row about 52 pixels tall. It has the card's name and count of stages. Under them is what it takes, with what is held of anything short, and then what it gives, with "full" where that store is full, or its `upside` line where it has one. At the right is the time. Which of three it is shows by its shape. A raised row is one button, and a tap starts it. A row being done is filled as far as the work has come, with a bar along its foot. It is a button only while a press on it would change something. A flat row can't start, and its only button is "When ready", which puts it in the list under Next. The button then says its place there, and a press takes it out again. How many times a card has been done is in its details. One that asks for something first, such as who goes or a setting, opens on the tap. What a card asks for is all on its tile, as today, up to four things. With more, the tile has the ones that are short first and says how many others there are. Under the name of a card that takes something from the stores stands one short line of what it is good for, always and not only the first time: its row of the kind `upside`. The opening's are in its own files. A card whose name says it already, such as one that gathers, has none. What else a card has to say opens from the mark at the row's right end, 44 pixels wide in a cell of its own with a thin line before it, and never pushes the other cards away. A tile names its place only while the cards in sight are at more than one. A job of the mix's that waits is flat like any other. So is a job that uses something up and can make nothing, because all it makes is full. A card that is under way with nobody on it keeps its bar, still, at the share that is done, and has no fill. It is raised if a tap can take it up again and flat if not. Nothing that can be pressed lies on another thing that can, and only what is pressed lights up. Where a tap takes the player's hands off the mix to one job, a job that the mix is doing can be tapped as any other. Where it doesn't, that row is no button.
The list under Next has what the player's hands do after this, in order. A tap on a row shows the numbers of the places, and a tap on a number moves it there. Each row has Out, and "Next mix" stands at the foot from two mixes on. On a wide screen the list is under the mix, one line when closed.
Serves: the same finding; the words `ready_in` and `waiting_for`. Carried by: `ui/cards/cardrow.ts`. Checked by: the late save's cards on the phone, and at 1280 by 800 with no fewer closed cards in sight than today's page has.

**SC24.** A card is kept at its place. The Tasks tab shows only cards that can be acted on now or that somebody is out on. A standing card, one that only holds a setting or that shows a count, is on its place's page. The one exception is a card with `on_tasks`, which says why the goal's work is waiting: it stands on Tasks beside the goal's own work, as a card that waits, with its reason in full. It isn't counted among the cards that can be started, and "new" on it is only the mark. A job that leaves with parts undone isn't finished, and no row shows it as finished.
Serves: the playtest finding that a finished place's cards should stand at that place; iv-2 gap 16. Carried by: `ui/map/mappage.ts`, which already takes walks off the Tasks page. Checked by: a list of every card id by page on the late save.

**SC25.** A build's card shows every stage in order, what each takes, which are done, and what the next one waits for in words. A time left that rests on a mix says how much work a day goes into it now, since it moves with the mix.
Serves: format.md, Cards ("a bet the player can see") and `needs`; `ii-7/play.jsonl`, `lift`. Carried by: Cards, `game/cards/needwords.ts`. Checked by: a look at `lift` waiting and not waiting.

**SC26.** Every price is the one that will be charged. Where it depends on something, the card shows the one that holds now, and shows both when the player's next tap would change it.
Serves: format.md, Cards (`inputs`); iv-6 gap 14. Carried by: Cards. Checked by: comparing price shown with price paid for every card a played save meets.

**SC27.** A card that needs people lists everybody who could go. Somebody who can't is greyed with the reason, and the card says the least and most it takes, and who goes if the player sends nobody. Somebody the player hasn't met isn't listed, and is counted without a name among those who go by themselves. Whoever goes along by the card's `with` is named among those too, after the ones who fill its places: people the player has met by name, and the player last, as "you". The rule for jobs with one place (EN44) has a row of its own, with its three parts, at the head of the party board of a card with one place, once it opens. That board shows which rule fills the card, and the card can be given its own there, and have it taken off again (`order_none`, or `order_none_waits` on a card that waits for the player). While the card waits for the player to send somebody, the rule for every job never fills it and isn't shown: the board has the button that gives the card its own, and says that nobody goes unless they are sent, until a rule of its own picks. A job the rule can't fill says why in one line where the people are listed.
Serves: `iv-1/play.jsonl`, `city_walk`; format.md (`leaves_out`, `least`, `if_empty`). Carried by: new, the party board. Checked by: `city_walk` with one person hurt and one away.

**SC28.** The odds shown are for the party as it's picked now. Beside each other name are the odds with that person along. All of it is on screen before anybody is sent.
Serves: `ii-2/screen.jsonl`, `party_board`; format.md (odds printed for each party). Carried by: Combat's odds, with a new layout. Checked by: the numbers against the reader's `chances` for `stand_wolves` and `city_walk`.

**SC29.** Until `odds_known` holds the card says that nobody knows. After that, a chance above nothing is never shown as 0%, and one short of certain is never shown as 100%.
Serves: `i-2/play.jsonl`, `hunt_wolf`; the exception that numbers on screen are true. Carried by: Knowledge. Checked by: a table test with a 2% chance and with chances that don't round to 100.

**SC30.** A setting is changed on its own card at any time, counts from the next job, trip or stage to start, and shows what the choice changes. Where a card has a setting for each place, each is set on that place's row.
Serves: `iv-7/play.jsonl`, `road_1`, and `rim_carts` in `after-the-ending/play.jsonl`, `rim_carts`. Carried by: new. Checked by: a look at `rim_carts` on the phone.

**SC31.** When a job ends, the player sees which outcome came, its line, who was hurt and for how long, before the card goes or starts again. The words are said in the strip (SC77) and stand in the chronicle, and not on the card. The finished card keeps its tile or row until the page is next opened, and its one line says how it went and who is hurt, for how long.
Serves: format.md, Cards (`outcomes`); `iv-1/screen.jsonl`, `scr_bed_walk`. Carried by: `ui/story/story.ts`. Checked by: one job forced to each of its outcomes.

## Places

**SC32.** Every outpost and every place with standing cards has one page: its picture, who is there, its own stores and counts, its cards, its changeable answers, and the line that reaches it.
Serves: `iii-5/screen.jsonl`, `nights_left`, `ii-5/screen.jsonl`, `line_page`, `iii-3/screen.jsonl`, `map_stair`. Carried by: `ui/map/mappage.ts`, extended. Checked by: a look at the Ashwood post's page in III-5 and V-5.

**SC33.** A place that is finished or shut folds to one line saying what it became (`became`), and unfolds if it is opened again. Its page still holds what happened there: the names of the jobs finished there, oldest first, each once however often it was done. The city's streets have no pages of their own, and the jobs done in them stand on the watch's.
Serves: a playtest finding, about streets already finished with. Carried by: `ui/book/completed.ts`, by place. Checked by: a street, before and after its last job.

**SC34.** The map shows only what the sheets have opened, and draws new ground, sheets and lines when they come. `maps.jsonl` has its sheets, one row each: what is drawn on it and when, the places that can be pressed, and the names that can't. A name that leads nowhere is plain writing and never looks like a button. What was read once stays drawn.
Serves: `maps.jsonl`, `ii-7/screen.jsonl`, `map_sheets`, `iv-7/screen.jsonl`, `scr_map_cold`, `v-6/screen.jsonl`, `map_rim`. Carried by: Town map and world map. Checked by: stills of the map at the end of each act.

**SC35.** A road's page shows where the next raid would go, what it would take, what guards it and what each guard costs. Where something would turn it away, that stands in place of what it would take. A guard that has used its turn, or turns none away just now, isn't shown as guarding. A raid on the camp takes nothing of the town's, and the page says only where it goes. After `o_go_on` it leaves the cost out.
Serves: `ii-5/screen.jsonl`, `line_page`, `ii-6/screen.jsonl`, `cart_sizes`, `iii-4/screen.jsonl`, `post_quiet_line`. Carried by: Combat (supply), with a new page. Checked by: the page's forecast against the next raid with nothing changed.

**SC36.** The Rim screen has a bar for each place, with what has arrived and what is on the road counted separately, and says which place goes short first. Its words stand on that screen and aren't repeated as notes.
Serves: `v-5/screen.jsonl`, `scr_rim_open`, v-5 gap 58. Carried by: new, reached from the map. Checked by: a look in V-5 and after the ending.

## The mix editor

**SC37.** There is one list of mixes, and it opens from the hands' strip, from the head of the Tasks page on a wide screen, and from the mix's name in the editor. Each mix has its name, its split as a thin bar, its jobs with their percents, and whether it is on now, which rule runs it, whether it is a draft or who else has it. A tap on a mix puts it to work. Edit is a button of its own beside it.
On the phone the editor has the whole screen, with the head, the strip and the tabs away. The bar, the cards in the mix, and what the edit does to stores and goals are readable together, without scrolling between a change and its effect. The largest mix in the late save is the case to fit.
Serves: Issue UI ("it should be the best screen in the game"); `sheets/i-1/stretch.json` (`tinker`). Carried by: `ui/mixes/editor.ts`, laid out again. Checked by: a look at that mix at 360 wide.

**SC38.** Each job has a row, and one row is open at a time, the last one tuned when the editor opens. The open row has minus, the percent, plus, and under what the job does a line of keys: Out, 10, 25, 33, 50 and 75. The percent is typed by a tap on it. A tap on a job's part of the bar opens its row. On a desktop the bar can be dragged too. On a phone the bar only shows, and nothing is dragged. A tap on plus or minus goes to the next whole 5 in a hundred, and holding it repeats. Plus takes from idle time first and then from the job with the largest share. Minus gives to idle time, which has a row while there is any. More has the name, the button that shares the day out evenly, "Save as new" and "Delete mix". "Add job" opens the other jobs over the foot, and they stay for a second pick. No change needs a precise finger. Primary controls are at least 44 pixels, as `docs/decisions/feedback.md` already asks.
Serves: Issue UI ("precise fingers"). Carried by: `ui/mixes/sharebar.ts`. Checked by: setting an exact share for each card by buttons alone.

**SC39.** The effect of an edit shows as the player makes it, before saving, on the row of the job that causes it: its store's rate and when that is full or empty, then the skill it raises with its next level and when that lands, each as it was and as it will be. A number that isn't worked out yet stands as an ellipsis after what it was, and never as the old one or an earlier edit's. A closed row has the first store alone. A store that falls and that no row makes has a line after the jobs, and the other changed ones open from one button there. A goal has a line under the bar when its time moves (SC40). What doesn't change isn't listed, and a skill at its top has no line. Undo and Save are there only once something has changed. Undo steps back through the edits, and leaving keeps them as a draft. "New mix" is last in every list of mixes, and opens the editor empty. Saving goes back to where the player came from, and from a rule it comes back to that rule with the new mix picked and all else in it kept. Saving only saves: it never puts a mix to work, except the first of a day that has none. When the mix being edited isn't the one on now, the head says which is.
Serves: Issue UI (one mix saved 27 times in about 12 minutes, which I take to mean saving was how the player saw the effect). Carried by: `ui/mixes/mixpreview.ts`, `ui/mixes/editordrafts.ts`; undo is new. Checked by: one tuning session in the telemetry, counting saves.

**SC40.** For each open goal the editor says when it lands at this mix and which store limits it, and tapping that store shows the cards that make it. The goal line's own card comes first, then the soonest. A job that waits for a tap or a party isn't listed, and of several stores that are short the one that fills last is named. It states facts and never suggests a fix. Where that lies past what the preview could look at, it says "over" and the time it reached, and never "never".
Serves: S3; the words `ready_in` and `waiting_for`. Carried by: `ui/mixes/goaltimes.ts`; the tap is new. Checked by: the time shown against the time it lands with nothing changed.

**SC41.** The player can move between people inside the editor: their own day, then each person or crew with a row.
Serves: `i-1/screen.jsonl`, `martins_row`, `i-2/screen.jsonl`, `marys_row`, `i-6/screen.jsonl`, `pair_row`. Carried by: `ui/town/personmix.ts` and the editor, made one screen. Checked by: changing three people's days without leaving it.

**SC42.** The bar shows every claim on the player's day against the whole of it, and what fails first when it is over. From IV-2 it also shows people free against jobs that need somebody.
Serves: `ii-3/screen.jsonl`, `share_bar`, `iii-4/screen.jsonl`, `claim_bar`, `iv-2/screen.jsonl`, `scr_share`; Q16. Carried by: `ui/mixes/sharebar.ts`; claims are new. Checked by: a save with claims over the whole day.

**SC43.** A row says that its store is full and what is being wasted when the first thing in its card's `makes` has no room. What else the card makes is a by-product, and a full store of that is no alarm. A waste under 0.05 an hour isn't said. The hands' row on Tasks says once that somebody is working for a full store. A mix holding a retired card is greyed and names the card. A job that is finished doesn't stop its mix: its row keeps its name and its share, greyed, and says that the share goes to the others, until the player takes it out. Where nothing in the mix can take it, the hands' row shows that part of the bar empty, with "idle" and how much.
Serves: the words `store_full` and `wasted` (GA8); S5. Carried by: `game/cards/wasted.ts`, `ui/hands/hands.ts`. Checked by: a look at both.

**SC75.** Rules have their tab, as today. It opens with the `screen` record `keeps_going`, as does every other way to them, and until then its slot is empty. The page is one day's list, in order, with the mix for otherwise last and "New rule" under it. What a rule can wait for is a need, a season or a store. Of the seasons it offers the one it is now, the next one once the head has named it, and any that a rule of the player's already names. It opens on the player's own day. Once somebody else has a day the player can set, the names stand in a row at its top, as in the mix editor, and one list shows at a time: the order only means something within a day. The mix bar and the editor have a button that opens the page on the day being looked at, and back returns there. The list itself is nowhere else.
A rule at rest is one row with nothing to set in it: its number, what it waits on with its two marks under that, and what it runs, with one short reason under that. The reason is that it is on now, that an earlier rule comes first, what the store holds, or that it can't run. A tap on the name of a mix opens that mix, and a tap anywhere else opens the rule in its place, where the words turn into their controls and nothing is said twice. One rule is open at a time. There are the two lists, When and Use, the side, the two marks, Delete, and up and down. What is set is kept at once. A new rule is the same row with Add and Back. It opens When by itself and then Use, and goes in last, before otherwise. Nothing in either list is marked as picked until the player picks it, and Add waits for both. On a store it starts at under 1 until 100%, or at or over 100% until 50%.
A rule says when it holds and what it runs, and the first in the list that holds is the one that runs, here or away. It can wait on three things: how much a store holds, the season, or a need while the needs last. When lists the needs first, then the seasons, then the stores. Use lists the mixes, with "New mix" last, and then the jobs, the same for all three kinds. Above them, under a heading of their own (`rule_fit`), stand the jobs that fit what the rule waits on: those that meet the need, or those that make the store when the rule starts under a mark. A need filled by something that burns a store, as cold is by the fire, is met by the jobs that make that store, one step back and no further. While the fire is out for want of it, the need says so and leads to that job. They stand there and not among the jobs too, and look like any other row, so only a picked one has the mark for picked. A rule on a season or on a store that is at or over a mark has no such heading, nor has one with no job that fits, and no mix ever stands under it. When has none. A rule on a need starts and ends at the need's own levels and has no marks. It goes when the needs do. A rule already in the list that is set to wait on something else keeps what it runs where it can, and only a job that was there to meet another need gives way to one that meets this.
A rule on a store has two marks: where it starts and where it lets go. Each is a number or a percent of what the store can hold, by itself, and shows both, side by side with a ring on each. The one tapped is the one kept, and a tap on the kept one types it. A number stays as it is when the store grows, and a percent grows with it. − and + move a number by 1 and a percent by 5, running while held, and the marks can't be set across each other. A rule lets go at its "until", or one whole thing past the mark where it starts when "until" is nearer than that or growth has put it on the wrong side, so no rule goes on and off by the second. A number past what the store can hold counts as full. The row at rest shows only what is kept. A store with no limit has numbers alone.
Under them all is the mix for otherwise. Only stores on screen can be picked, and only the seasons named above. The game never makes a rule, offers a whole one or changes the order. A rule that can't run is passed over. One that comes to hold takes over at once, in the middle of a card's work too, and what that card has been given and what is done of it are kept.
Serves: issue 949, playing at the player's own pace; EN79. Carried by: the rules page. Checked by: a week away over a store that empties and fills, which changes mix at the two levels and nowhere else.

## The goal, the season and the stores

**SC44.** One goal line is always on screen. On a phone it scrolls away with the head, as today, and is back at the top of the page. It is the first that holds from the latest stretch that has any, and it opens in full on a tap if it doesn't fit. A phone shows about the first 50 letters, so the job and its count stand first and the reason after them. Where it leads somewhere (format.md, `leads`), a tap on it goes there, and it has an arrow. One that leads nowhere has none, and a tap only opens it.
Serves: format.md, the slots table (`goal`); #945. Carried by: `ui/story/aim.ts`. Checked by: the page against the reader's goal on one saved play.

**SC45.** The season has a card in the head: its name, what it changes, and, from the sign on, what comes next and the days left at most. When nothing is counting it says so.
Serves: `i-3/screen.jsonl`, `drift_card`, `iii-3/screen.jsonl`, `card_sign`, `v-6/screen.jsonl`, `season_held`; GA1. Carried by: new; the head is `ui/story/headseat.ts`. Checked by: stills at a sign, a turn and the held season.

**SC46.** On a wide screen the stores have a tab, Stores, next after Tasks. It opens in the cards' column, as Town does, with the column's whole height, and everything below about a store's row and what opens under it is about that page. Under the picture, on every tab that leaves the picture in sight and beside the mix editor, stands only a glance at them: for each store its name, what it holds and its limit on one line, and a bar along its foot, in as many columns as fit with room between them. The bar and the number are red where the row would be. Nothing opens there and nothing else is said, and a tap on a store opens the tab at its row. What the glance leaves free goes to the strip. On a phone there is no such tab, and the rows are on Town as before.
Whatever moves a store says so where the player decides it, so that nobody has to look away to the stores. A mix does it on the rows of its jobs (SC39). A card's tile and an answer that has a cost say what each store holds now and what it will hold after, such as 12 → 6. An answer says it for its cost alone, and never hints that something else will follow.
Every store shows what it holds and its limit. One that something changes is a row, and the whole row is one button. It also has its rate an hour and when it is empty or full, and its lower edge shows how full it is. A store that nothing changes is only its name and its numbers, two across under the rows, and no button. On a phone more than twelve of those fold into one line.
The rows stand in this order: empty with something drawing on it, falling with the soonest first, wasting, rising, the rest. The order is taken when the page opens or is come back to, and when the player saves a mix or a rule, and never by itself. A store that starts to move in between keeps its place and becomes a button there. Only two things are marked in red: an empty store that something draws on, and a full one that is still being filled, which says what is wasted an hour in place of its rate.
A press opens the row to everything that changes the store, each source with its own rate, adding up to the row's. A job has its percent and leads to that job in the mix. Under them are the rules that name the store, each leading to the rule, any written line, and "New rule" with the store filled in, once rules are open. The town's stores and each outpost's stand apart, under their names.
Serves: `rates.jsonl` in every stretch, such as `i-1/rates.jsonl`, `r_camp_fire`; the words `empties` and `wood_out`; `iii-3/screen.jsonl`, `count_row`. Carried by: Stores and caps; Modifiers. Checked by: the list adding up to the rate, for every store in the late save.

**SC47.** Every number the player sees is read from the game when it's drawn, including numbers inside written lines. A count nobody has taken is left out and never shown as nought.
Serves: format.md, Lines (`fills`); the exception that numbers on screen are true. Carried by: `game/page/text.ts`. Checked by: a script that finds any `{` or any example value left in the page's text.

## Talk, the journal and notes

**SC48.** Daily talk is at most two lines a visit, and leaves one of `chatter` for the next (EN72), each once in a game, said in the strip (SC77) with the speaker's face, and never in front of a scene or a question. It has no block of its own on any page. Daily talk is `nag`, then `chatter`. Each line comes at a press of the player's once the newest line has been on screen for at least 4 seconds, and it may push out story lines, which have been read by then and are in the chronicle. A press that comes sooner brings no talk and loses none. A reply to an answer and a `raid` line aren't talk, and are always said: the reply at once, at the press that gives the answer, and the raid among the visit's news, in the order it happened (EN22). In the chronicle the speaker's name leads to their page, as every name does.
Serves: format.md, the slots table (`chatter`). Carried by: Living world, `ui/story/story.ts`. Checked by: one saved play, counted.

**SC49.** A nag is one a visit, once each, and looks like talk, with no badge and no colour of alarm. One raid line plays for each raid when somebody next looks in.
Serves: format.md (`nag`, `raid`); GA3; S22 ("Push is out"). Carried by: Story. Checked by: a save with a build left for a week of visits.

**SC50.** While a hushing state holds, no talk, nag, journal page or note appears, and the coming-home scene says only what is waiting. What was held back appears later if it is still true.
Serves: format.md, States (`hushes`). Carried by: Gates. Checked by: a visit during `mourning` and the one after it.

**SC51.** The Book marks every new page by name. How many there are stands as a number on the tab's mark and on the button of each part that has some, and nowhere else. The mark on the tab leads straight to the first one, with the row of the Book's pages over it, so that the player sees where it is. With nothing new, the Book opens on the chronicle, as today. Each mark clears when its page has been shown. While a page is new, "Next new" stands in every part and opens the next one, the oldest of a part first and the parts in their order. With nothing new, nothing says so. Only pages are counted, never notes.
Serves: Issue UI ("The Book doesn't mark new pages well"). Carried by: `ui/book/book.ts`, `ui/book/journalnav.ts`. Checked by: a visit that brings two journal pages, a person's page and a question.

**SC52.** The Book has six parts: Chronicle, Journal, People, Notes, Waiting and Done. On a phone all six fit in one row at 360, and on a wide screen they are a column beside what the part holds. Each is there from when it has something in it, and Waiting only while a question is open. Done has the names of the finished cards and, from B33, the town's long work over them. On a phone the goal, the needs and the camp's level step aside in the Book. A person's page changes when the story changes what is known of them, and says when something has gone from it. It opens once the player has met them: a scene they are in has been seen, a line of theirs has been said, the player has opened a question they ask, or the town's picture has shown them. Once met, they stay met. Nobody is named anywhere before that. It holds what is known of them (the slot `person:<person>`), the questions they asked with what was answered under `decided_here` in SC20's closed rows, and the days they spoke, by number. A press on a day opens what they said on it there, with a way to the whole day in the chronicle. On a wide screen no page of a person opens unasked. Somebody with none of these has no page, and no link leads to one. A thing known that comes or changes marks the page new, and an answer never does. The chronicle is what happened: today's running page, with a heading for each day, and everything said on screen but the journal and the notes, as it was said. Under each line stands what brought it, where that is a card or an answer. It opens at the newest day, and older days load as the player scrolls up to them, none of them closed. From eight days on there is a sheet of the days by number, which marks the day in sight, and arrows to the day before and after. It is never marked new. The journal is today's parchment spread, in the journal's hand, and holds what the player writes and nothing else. The words of a finished card are on it as a scene's lines are, and it opens at its end, where the newest is. It is there from the Book's first opening.
Serves: `ii-3/screen.jsonl`, `waiting_page`, `iii-6/lines-3.jsonl`, `B33.8`, `after-the-ending/screen.jsonl`, `scr_fade`. Carried by: Knowledge; Chronicle and unwrap. Checked by: a look at each page in the late save.

**SC53.** A note on screen shows once, in a small box beside the thing it's about, with a pointer to it, and the thing glows. That light is a soft one outside the thing's edge, one for the whole of it, that swells and fades slowly, or holds still under reduced motion. It is never a line, because a line is the mark of what is picked. The card to tap next in the opening has the same light, and while a note is up only the note's thing has it. The box moves with its thing and moves nothing on the page. It never lies over the strip, the tabs, the bar over the tabs or its own thing. It takes a clear gap where there is one, and where there is none it may cover other things that can be tapped, as few as it can. It is as tall as its words, which are never cut. It comes in only with no finger down and at least 1.5 seconds after the last press, and never over a scene or an open sheet. Where its thing is on this page but off the screen, the box stands at the edge the thing lies beyond, and a tap on it scrolls there. Where its thing is on another tab, it stands by that tab's button, which glows, and goes on to its thing once the tab is open. A thing inside something closed, or on another place's page, waits until it is in sight. There is never more than one: the next waits until the player has dismissed this one or used its thing. It can be read again on the Book's page of notes, the newest first, and leads to its thing from there too for as long as that can be opened. These notes are all the teaching the page does, and none of it is in the strip: no lesson walks the player through steps, and nothing is locked while one is up.
Serves: `i-1/screen.jsonl`, `heap_count`, `iii-5/screen.jsonl`, `two_buttons`. Carried by: `ui/lessons/lessonspot.ts`. Checked by: a look at three notes on the phone.

## Coming home

**SC54.** After three days away, the first thing on screen is the coming-home scene: the opener, what was finished if anything was, then what is waiting, each of those last a link where it leads somewhere (SC2). One other scene plays, and the rest wait for the next visit.
Serves: format.md (`return`, `built:`); GA12. Carried by: Chronicle and unwrap, `game/book/awaylines.ts`. Checked by: returns after 3, 21 and 60 days.

**SC55.** The town is drawn from the save at once, and says it is catching up until it has. No number is shown as current before then, and nothing can be tapped that depends on one.
Serves: issue 949, "coming back must be fast", and the exception that the game opens quickly. Carried by: `ui/story/catchingup.ts`. Checked by: a return after a day on a slowed connection.

**SC56.** Being away is never shown as a failing: no streak, no count of visits missed, no red total. What was lost and why is stated once.
Serves: S22; S6. Carried by: Chronicle and unwrap. Checked by: a look at the 60-day return.

## The town picture

**SC57.** Every building, prop and effect shows from its `when` until its `until`, by the same conditions the story uses. A build shows each of its stages.
Serves: `i-1/scene.jsonl`, `frost`, `i-2/scene.jsonl`, `fog`. Carried by: `scene/conditions.ts`, given the sheets' language. Checked by: the stills, compared with the reader's list of what holds.

**SC58.** Day and night each have their own drawing where the sheet gives one. The town's day and night follow the story's clock and not the player's.
Serves: `scene.jsonl` (`day`, `night`); `docs/decisions/clock.md`. Carried by: Clock, `scene/light.ts`. Checked by: one still for each, in each act.

**SC59.** Everybody in town is at the spot, in the pose and with the sprite of their first record that holds, by day and by night, each side by itself: whoever works elsewhere by day and sleeps in town is drawn there at night. Somebody who is away isn't drawn. A spot holds as many as it says. Whoever is in the scene is placed first, and when a picture's places are gone the rest aren't drawn.
Serves: `people.jsonl`. Carried by: Living world. Checked by: a script over random players that lists everybody who shares a spot or has none, which must come back empty.

**SC60.** Tapping a person in the picture says who they are, the card they are on by its name if they are on one, and why they can't be sent, and links to their page in the Book (SC52). Where people stand close together, the press is for the one whose middle is nearest.
Serves: `play.jsonl` (a card's label; `job` in `people.jsonl` is a writer's note); Issue UI. Carried by: `ui/town/personpage.ts`; the tap is new. Checked by: tapping five people on the phone, including two who stand close together.

**SC61.** On the phone the picture shows the part of town where something is happening, and can be dragged to the rest. That is the newest open question or scene, else the newest finished build, else where the player is drawn. It never pushes the question or the goal off the first screen.
Serves: `scene.jsonl` (`at`), whose places spread over the whole town; Issue UI ("mostly on a phone"). Carried by: `scene/crop.ts`, `scene/focus.ts`. Checked by: the late save on the phone.
**SC71.** The town's heading, everywhere it shows, uses the name the story has given the town by then.
Serves: `pages.jsonl` (`name`), which changes at B14; #38. Carried by: Living world. Checked by: the heading before and after that beat.

**SC72.** The town page can group its people, search them and pin some, and stays quick to read with everybody the sheets bring. A person's row leads to their day where the player sets it, and only then has an arrow, the mix's name and its split. The stars for pinning show while "Pin" is pressed. The pinned stand first either way.
Serves: the cast at the end of the story; #86. Carried by: `ui/town/`. Checked by: finding one person by name in the late save, on the phone.

**SC73.** A journal page may carry a sketch. A page without one looks finished, and no page waits for one. It may carry stains too, at most two, clear of the words and the sketch, as in the old game. The `mark` of each line on it is drawn at these odds: blood always, soot, mud and water nine times in ten. A page with no `mark` has one of its own three times in ten: a charcoal smudge until `seen:reading_on`, and an ink blot from then on. The roll is seeded, so a page never changes once it's drawn.
Serves: issue 949 (the art stays); #30. Carried by: `ui/book/`. Checked by: a look at a page of each kind.

## Sound

**SC62.** Each sound plays for its own condition, in the way its `plays` says: once, as a bed, as music, as a silence that takes the others away except those it `keeps`, or as a stop that ends the beds in its `ends`. A sound with `same_as` plays the earlier sound's recording by its own condition. At most two beds play at once, the latest stretch's first. One piece of music plays at a time, the latest stretch's, and one with several takes them in turn, each to its end.
Serves: `ii-5/screen.jsonl`, `snd_dust_room`, `i-2/screen.jsonl`, `music_b7`, `v-6/screen.jsonl`, `snd_hand`. Carried by: `audio/slots.ts`, `audio/bed.ts`, `audio/piece.ts`, `audio/cues.ts`. Checked by: a list of what would play for each beat, with no sound files needed.

**SC63.** A sound that belongs to a place plays only while that place is on screen.
Serves: `iii-4/screen.jsonl`, `snd_post_quiet`. Carried by: `audio/bed.ts`. Checked by: opening and closing the post's page while `quiet_on` holds.

**SC64.** Whatever a sound tells the player is also on screen in words or in the picture. If no line or drawing already says it, a short caption does.
Serves: `i-4/screen.jsonl`, `snd_crows`, whose count can be heard before anybody says it. Carried by: new, a caption. Checked by: playing I-4 muted and being able to give the count.

**SC65.** One tap on "Sound" mutes everything, and the choice is kept on that device. On a phone it is the last row of the sheet under "More", below Credits, and on a wide screen a button at the foot of the left column. Nothing plays while the page is hidden. A sound whose file is missing is silent and breaks nothing.
Serves: every `missing:` sound, and every one with no `asset`; `docs/design/sound.md`. Carried by: `audio/mute.ts`, `audio/locator.ts`. Checked by: a run with no sound files at all.
**SC74.** The owner picks every sound and piece of music by ear, from candidates screened by machine and put in the listening room.
Serves: every `sound` in the sheets and the cues in `docs/design/sound.md`; #80, #259. Carried by: the listening room. Checked by: a list of sounds with no pick, which play as silence (SC65).

## For every player and every screen

**SC66.** Every screen works at 360 pixels wide in portrait with no sideways scroll. Fixed bars clear the phone's own edges, and the longest real names and lines wrap and are never cut.
Serves: Issue UI ("mostly on a phone"). Carried by: `css/phone-frame.css`. Checked by: screenshots of every screen on the late save, with the longest line from the sheets.

**SC67.** Colour never carries a meaning alone. New, short, greyed, full and running each have a word, a mark or a shape as well, and text meets the contrast the tests already hold.
Serves: SC18, SC22 and SC43. Carried by: `css/tokens.css`, `app/tests/client/test_client_contrast.py`. Checked by: the same screenshots in greyscale.

**SC68.** With reduced motion set, everything that moves has a still form that says the same thing. Nothing flashes more than three times a second.
Serves: scenes, fades and season turns; `docs/decisions/feedback.md`. Carried by: `reducedMotion` in `ui/dom.ts`. Checked by: one scene and one turn with it set.

**SC69.** Everything can be reached and used by keyboard and read by a screen reader, in the order it's drawn. A new scene line is announced once. Nothing needs hover, and nothing needs a drag.
Serves: SC6, SC8, SC38. Carried by: `ui/dom.ts`, `ui/back.ts`. Checked by: one scene, one question and one mix edit by keyboard alone.

**SC70.** Text can be made larger without anything overlapping, and no reading is timed.
Serves: a story told in this many words. Carried by: the root text size in `css/tokens.css`. Checked by: the late save at twice the text size.

**SC79.** Feedback, Notifications, Another device, Credits and Sound have one place. On a phone it is "More", the last button of the row of tabs, which opens a sheet over them and closes it again. Its rows open in place, one at a time. On a wide screen the five are buttons at the foot of the left column, and each opens beside itself. Nothing of them stands under a tab's page. Feedback left unsent keeps its words, and its row says "Draft". Credits is `credits_lead` and then every name in the `credit` of a sound or a piece of music under CC BY, once each, A to Z, with its licence. It never says what the sound is or where it plays. Removing a device or replacing the recovery words asks once more in its own row, with "Keep" where the finger already is.
Notifications are off until the player turns one on there, with today's choices. The row for an absence is one strip from "Off" to "A week", and the hours under the rows are for every kind. There are three kinds, as today: after an absence the player picks, when the hands are free, and when something new happens. Only the kinds that work are listed, and the switch waits for the first alone. A device that had a kind on in the old game keeps it, and one that isn't built yet stays quiet until it is. What a notification says is true at any point of the story and tells nothing from the save. One note, `reminders_mention`, points at the setting. It is shown once to an account, and never to one that saw today's mention or has a notification on.
Serves: `reminders_mention`. Carried by: `app/ashfall_app/reminders/`, the settings. Checked by: one device through off, on, one absence and back, with one notification sent.

## What the sheets left open, and the ruling

1. **Which place is each card at?** Questions and scenes have a `where`; cards have nothing. SC24, SC32 and SC33 depend on it.
   Ruled: `place` on every card, scene and question, from one short list of places with pages. A card for a job anywhere in town says `town` and stays on the Tasks tab. The free-text `where` stays, because the reader prints it.
2. **How does each sound play?** `sound` is prose, so once, bed, music and silence can't be told apart except by reading it.
   Ruled: `plays` (`once`, `bed`, `music`, `silence`), `at` for one that belongs to a place, and `asset` once the owner has picked it by ear.
3. **Is the player warned that a question will be settled without them?** `told` says something follows, not that going past it counts as an answer.
   Ruled: yes, on every question that can be left, in one general line that doesn't say what happens. A clock the player can't see is unfair, and most of all for the `soon` ones. The line is in the file of UI words.
4. **Who writes the UI's own words?** Builders write none (issue 949, step 21), and the sheets don't have them all. Eleven screen records have no line, among them `store_ore`, `store_clay`, `store_iron`, `skill_smithing` and `skill_scribing`. Items and outcomes have ids (`charwood`, `percent_of_your_day`) and no written name.
   Ruled: one file of UI words from the design session: every store, item, skill, outcome, setting value, button and state. Today's words stay where they're still true.
5. **What do the many silent lines with text mean?** Thousands of lines have both `"silent": true` and words.
   Ruled: they play when their `when` holds, as the reader plays them now, and `silent` only means that no other version is needed (`tools/reset_sheets/sheet_check.py:118`). format.md should say so, because it reads as though they never speak.
6. **Which light is the town in between scenes?** Scenes have four lights; people and buildings have day and night.
   Ruled: the town follows the story's clock. Morning and day use the day records, dusk and night use the night ones, and only the grade differs between the two in each pair. In the opening, people at dusk use the day ones: nobody has gone to bed yet.
7. **Does "Show the rest" (SC6) spoil the scenes that depend on a pause?** Ruled: no. It is the player's choice, and it stops at each thing to tap.
8. **Do Rules keep a tab of their own on the phone?** With a mix bar pinned and the stores one tap away, the bottom bar is full.
   Ruled: yes, as on today's page: Tasks, Town, Rules, Map and Book, each from when it opens.
