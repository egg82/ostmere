"""The town, a scene, a place and the map as drawn pieces, the people in them, and what is heard. Positions are pixels of the
picture, from its top left."""
from ...game.drawn import GroupKind, LampState, Layer, Light, Plays
from .base import At, Id, Thing, Wire, Words


class Loop(Wire):
    """A drawing that moves: frames `<state>_1` to `<state>_<frames>`, and `<state>_still` for a page that shows no movement."""

    frames: int
    ms: int
    """How long each is shown."""


class Piece(Wire):
    """One drawing, the right one for this light and stage."""

    piece: Id
    state: Id | None
    """Which of the piece's drawings. None: nothing says yet, and it is left out."""
    x: int
    y: int
    """Its foot. A piece further down is drawn over one further up in the same layer, but the `ground` layer's are drawn in the order that they are listed in."""
    layer: Layer
    """The layers are drawn in the order that they are listed in. People stand."""
    loop: Loop | None
    """Null: it is one drawing."""


class Figure(Wire):
    person: Id
    name: Words
    sprite: Id
    pose: Id
    x: int
    y: int
    face: Id | None


class Focus(Wire):
    x: int
    y: int


class Box(Wire):
    """A part of a picture, from its top left corner to its bottom right."""

    x0: int
    y0: int
    x1: int
    y1: int


class Picture(Wire):
    drawing: Id
    shows: Words
    """For a screen reader."""
    width: int
    height: int
    light: Light
    pieces: list[Piece]
    figures: list[Figure]
    focus: Focus | None
    """Where something is happening, for a screen that can't show it all. Null: nowhere in particular."""
    ash: list[Box]
    """The parts with ash in the air: the drawing `ash`, repeated from the picture's top left corner. Empty: none."""
    ash_amount: int
    """How many times what falls in the opening. 0 where there is none."""


class Group(Wire):
    """Whom somebody stands with on Town."""

    kind: GroupKind
    owner: Id
    """Whose row of `days` is the group's: the town mix's, the crew's, or their own on a mix of their own. A crew may have no row."""
    name: Words | None
    """Null: on a mix of their own, or in a crew that has no name."""


class Bent(Wire):
    """A job that somebody can't do, or does slower or faster than usual (SC41)."""

    card: Id
    percent: int | None
    """Faster than usual by this much, slower where it is under 0. Null: they can't do it."""
    unset: list[Id]
    """The places of the person's `can_go` where it is worked by the part of the day that nothing is set for."""


class Down(Wire):
    """Somebody off their feet now."""

    person: Id
    bed_until: At | None
    """Null: nobody can say for how long."""


class Person(Wire):
    """Somebody the player has met."""

    person: Id
    name: Words
    face: Id | None
    in_crew: Thing | None
    at_place: Thing | None
    """Null: away from every place with a page."""
    doing: Words | None
    """The whole sentence, shown in place of the name. Null: the name alone."""
    job_name: Words | None
    """What `doing` says, without the name: for where their name stands already."""
    kept: Words | None
    """Why they can't be sent. Null: they can."""
    card: Id | None
    """The card that they are on. Null: on none that may be named."""
    stands_idle: bool
    """Nothing can run in the mix that the player set for them or their crew. False too for one that was emptied."""
    day_off: bool
    """They have a day off."""
    no_work: bool
    """They can be given no work for now: not started yet, hurt, out on a job or at the post. `down`, `kept` or `at_place` says why, or nothing does."""
    short_jobs: list[Id]
    """The cards of the jobs they will go on by themselves once a store can pay. Each card's price says what is short."""
    in_group: Group | None
    """Null: they aren't in town, or are out on a job."""
    can_go: list[Id]
    """The town mixes and crews that `place_people` takes them to, the one they are at among them. While there are any, `run_mix` gives
    them a mix of their own, and a `goes_to` of null a new town mix. Empty: they can't be moved."""
    crews_to_go: list[Thing]
    """The crews of `can_go`, each with its name. One that the sheets have no word for isn't here."""
    stays: Words | None
    """Why they can't be moved. Null: they can, or nothing says why."""
    bent: list[Bent]
    """For somebody who can be moved, of the jobs on screen."""


class Place(Wire):
    """A place with a page. Its cards, stores, people and changeable answers are the view's that name it."""

    place: Id
    name: Words
    new: bool
    picture: Picture | None
    reached: Words | None
    """The line that reaches it. Null: none does."""
    counts: list[Words]
    became: Words | None
    """One line once it is finished: it is folded to this, and its page stays."""
    past: list[Words]
    """What happened there, oldest first."""


class MapMark(Wire):
    place: Id
    name: Words
    x: int
    y: int


class MapName(Wire):
    """Words written on the map. They lead nowhere, so they are no button."""

    text: Words
    x: int
    y: int


class MapPoint(Wire):
    x: int
    y: int


class MapLamp(Wire):
    """A cairn's lamp. It is no button."""

    x: int
    y: int
    lamp: LampState


class MapLine(Wire):
    """One part of the Rim: the line through its points. One point: a part that is one place."""

    points: list[MapPoint]


class MapSheet(Wire):
    sheet: Id
    title: Words
    new: bool
    picture: Picture
    marks: list[MapMark]
    names: list[MapName]
    lamps: list[MapLamp]
    """In order from the city's gate."""
    rim: list[MapLine]
    """The parts of the Rim: the land to 45 pixels each side of each, all of them together."""
    dunes: bool
    """Low dunes run round the outside of the Rim's line."""


class Placed(Wire):
    """The lines a sound is placed on: only those that are in the view."""

    on_line: list[Id]
    """It starts with the first of these that is shown, and no second one starts it again."""
    far_line: list[Id]
    """From this earlier line it is there already, far off."""
    off_line: Id | None
    """It ends at this line. Null: it plays out."""
    cut: bool
    """At `off_line` it is cut, and fades otherwise."""


class Sound(Wire):
    """A sound that should play while it is in the view, in the order given. The page takes the first four beds and the first
    music that belong where it is. One seen in the view before isn't started again."""

    sound: Id
    plays: Plays
    recordings: list[Id]
    """In turn for music, together otherwise. Empty, or a file that is missing: silence."""
    place: Id | None
    """Heard on this place's page alone. Null: everywhere."""
    keeps: list[Id]
    """The sounds a `silence` leaves playing."""
    caption: Words | None
    """Shown with it, when nothing else on screen tells the player this."""
    placed: Placed | None
    """Null: it plays by its condition. Else only with its lines."""


class Press(Wire):
    """The sound of one kind of press (SC87)."""

    press: Id
    """`press`, `refused` or `skill:<skill>` (presses.jsonl's `on`)."""
    recordings: list[Id]
    """Parts of one sound. A file that is missing: silence."""


class Credit(Wire):
    name: Words
    licence: Words | None
    """Null where none asks to be named."""


class Credits(Wire):
    """Whose sounds and music are heard and get a credit: each once, A to Z. It says nothing of any sound."""

    credits: list[Credit]
