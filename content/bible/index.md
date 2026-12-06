# The Ostmere bible

Backstory for writers of *The Breaking of Ostmere*: who everyone is, how the world under the beats works, and what
everyday life is like in it. Most of it never reaches the screen. It exists so that lines written by different hands
agree with each other. The canon above it is `content/world.md`, `spine.md`, `cast.md`, `regions.md`, `mysteries.md`,
`creatures.md`, `content/beats.yaml` and `content/canon/`; the day-event ids the files cite (`K5`, `T9`, `X15` and the
like) are defined in `content/beats.yaml`, and the beat, offer, ending, project and region ids (`B20`, `O-tell`, `E-d`,
`P14`, `R4`, `SB-face`) in `spine.md`; where this bible and canon differ, canon wins. Shipped `[text]` in the chapter
tomls is canon too.

Items are marked **[show]** (a writer could put it on screen) or **[under]** (it guides writers and stays off screen).
A quoted line is proposed unless it is marked shipped and cited by its key. Cite a section by its file and heading:
`content/bible/truths/magic.md, "The seal: one keel, one seal"`.

## Truths: [truths/](truths/index.md)

What the world knows that the player never learns, all [under]: the answers canon leaves open for the player.

- [How the magic works underneath](truths/magic.md): the two laws, the seal, where spent memory goes, the binding
  wearing, grey hands.
- [The thing under the land, the burn and the ring](truths/under-the-land.md): what lies under the land and what kind
  of thing it is, the even draw, the Leaners, the dune thing, the ring of keels and past the glow (the heart, the far
  side, the four other holding keels' towns), the breath in the good years.
- [The roll, the reserve and the Warm's crack](truths/the-roll.md): what an entry takes, whose leave, the unburned;
  whether the reserve covers the next Black Drift; the crack, the taboo and "the Hold's".
- [The player before day 1, the four towns and the kept](truths/the-player-and-the-towns.md): the stool, the tallies,
  the crows, the player's life before, how each town read its Drift morning, how many kept, the ledger-hound.
- [Why Sorrel said no](truths/why-sorrel-said-no.md).
- [Money, smaller answers, and shipped lines checked](truths/smaller-answers.md).

## The world

- [The forty years](the-forty-years.md): dates and age bands, the Chequer's world, the Breaking as each kind of
  survivor remembers it, the walking, the Intact, the four towns.
- [The year](the-year.md): the seasons as weather, work, food and mood; telling time under the veil; each region;
  the town week by week, days 1 to 84.
- [Places](places.md): every place a person could name, region by region, and one register of where everyone came
  from, with direction and distance.
- [Living with the burn](living-with-the-burn.md): words, customs, sayings, children and nursing, the body and its
  ailments, mages and the kept as folk see them, who knows what at each act.
- [Making a living](making-a-living.md): work, crews, rations and thin weeks, trade with the Warm, wealth without
  coin.
- [Death, burial and the roll](death-and-the-roll.md): sitting up and burning, the names, the unburned dead by
  household, the roll under E-d.

## The player and the notables

- [The player](the-player.md): the kept one as the town sees them, act by act; the four generations; how the
  notables see each other.
- [Lucy](lucy.md) (N1, n1): the first one.
- [Sorrel](sorrel.md) (N3, n13): the one who says no.
- [The bedesman](bedesman.md) (N4, n23): Old Warmth's words.
- [Thompson](thompson.md) (N6, n26): the stronger mage.
- [Margaret](margaret.md) (N9, n43): the girl you looked after.
- [The risen roles](risen-roles.md): the cook, the tracker, the smith, the scribe and the cellar boss, as roles, and
  how each candidate would carry one.

## The townsfolk: [people/](people/)

A lane is one townsperson's slot in the game's code, keyed `n1` to `n48`; `N1` to `N10` are the notable roles. A tier
(fire, wall, table, forge, books) is the stage of the town that draws an arrival. A card is a task or crew a lane works
in code; names like `n2_watch` or `g_field_reap` are cards.

One file per person with a deep sheet, and group files for thin lanes, in arrival order. Each opens with the lane key
and arrival day, then a soul block of plain fields (traits, habits, fears, wants, complaint, skills, lost, carried,
voice, ties), then life, road, voice, body, work, want and secret, ties, the days they're in, if cast, and lines.

- [Martin](people/martin.md) (n2), [Mary](people/mary.md) (n3, the cook, N2), [Edward](people/edward.md) (n4),
  [Thomasina](people/thomasina.md) (n5, and the household), [Richard](people/richard.md) (n6),
  [John](people/john.md) (n7).
- [The singers](people/groups/the-singers.md): Alice, Elizabeth and Joan (n8 to n10).
- [Robert](people/robert.md) (n11), [Anne](people/anne.md) (n12), [Walter](people/walter.md) (n14),
  [Edith](people/edith.md) (n15).
- [The four who walked toward the light](people/groups/the-four.md) (n16 to n19);
  [the three widowers](people/groups/the-widowers.md) (n20 to n22).
- [Marian](people/marian.md) (n24), [Nicholas](people/nicholas.md) (n25).
- [Sybil](people/sybil.md) (n27), [Ralph](people/ralph.md) (n28).
- [The glazier and the lead-worker](people/groups/the-glazier-and-the-lead-worker.md) (n29, n30).
- [Agnes](people/agnes.md) (n31), [Simon](people/simon.md) (n32), [Jane](people/jane.md) (n33).
- [The four from the next valley](people/groups/the-four-from-the-next-valley.md) (n34 to n37).
- [The scribes' kin, and the school town](people/groups/the-scribes-kin.md) (n38 to n40).
- [The two from the fog road](people/groups/the-two-from-the-fog-road.md) (n41, n42).
- [William](people/william.md) (n44).
- [The two from the Warm](people/groups/the-two-from-the-warm.md): Isabella and James (n45 to n48, one person per pair of
  keys).

## Beyond the keyed cast

- [The arrival pool](arrival-pool.md): sketches by tier for arrivals the game hasn't keyed yet.
- [Factions as people](factions.md): the Hall, the Wall, the Cellar, the Ledger, the Warm and the Faithful; who leads,
  how they talk, what they want; the ranked candidates for the cellar boss. All [under] until the social system is
  built.
