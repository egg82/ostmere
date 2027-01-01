"""The pictures of a view: the town, a scene, a place and the map, with who stands where and what is heard. The records' conditions
are already read, so only what is drawn or heard now is here. Positions are pixels of the picture, from its top left."""
from dataclasses import dataclass
from enum import Enum

from ..design.ids import CrewId, PersonId, PlaceId
from ..engine.core.ids import CardId


class Light(Enum):
    DARK = "dark"
    """The dark that the player first wakes in, whatever the hour."""
    COLD = "cold"
    """The story's day before the fire is lit: a colder colour, and by day in all else."""
    NIGHT = "night"
    MORNING = "morning"
    DAY = "day"
    DUSK = "dusk"


class Layer(Enum):
    """What a drawing is laid with. The order here is the order they are drawn in, and the foot only orders one with another in
    the same layer (people are with STANDING). What lies in GROUND is in its records' order, the oldest lowest."""

    GROUND = "ground"
    """It lies flat."""
    LAID = "laid"
    """It lies flat among the ground's, and x, y is its middle."""
    GROUND_LIGHT = "ground_light"
    """Light in the ground, which brightens what it falls on."""
    STANDING = "standing"
    COVER = "cover"
    """It lies over the whole picture and all that stands in it, such as fog, so it is there however little of the picture
    shows."""
    FLAME = "flame"
    """What burns, over all that stands: the night doesn't dim it."""
    LIGHT = "light"
    """Light over everything, which the night doesn't dim."""


@dataclass(frozen=True)
class Loop:
    """A drawing that moves: its frames are the file's name with _1, _2 and on, and with _still for one that doesn't."""

    frames: int
    ms: int
    """How long each is shown."""


@dataclass(frozen=True)
class PieceView:
    """One drawing. The day's or the night's is already picked, and a build's is the stage it is at (SC57, SC58)."""

    piece: str
    state: str | None
    """The file of the piece that is shown. None: the art's table has no row for the record yet, and the page leaves it out."""
    x: int
    y: int
    """Its foot: a piece further down is drawn over one further up."""
    loop: Loop | None = None
    layer: Layer = Layer.STANDING


@dataclass(frozen=True)
class FigureView:
    """Somebody in the picture, at a spot with room for them (SC59)."""

    person: PersonId
    sprite: str
    pose: str
    x: int
    y: int
    face: str | None = None
    """The piece whose face a tap on them shows, by `town.figures.face_of`. None: no drawing."""


@dataclass(frozen=True)
class FocusView:
    x: int
    y: int


@dataclass(frozen=True)
class BoxView:
    """A part of a picture, from its top left corner to its bottom right."""

    x0: int
    y0: int
    x1: int
    y1: int


@dataclass(frozen=True)
class Picture:
    picture: str
    shows: str
    """What it shows, in words, for a screen reader."""
    width: int
    height: int
    light: Light
    pieces: tuple[PieceView, ...]
    figures: tuple[FigureView, ...]
    focus: FocusView | None
    """Where something is happening. None: nowhere in particular (SC61)."""
    ash: tuple[BoxView, ...] = ()
    """The parts with ash in the air. Empty: none."""
    ash_amount: int = 0
    """How many times what falls in the opening. 0 where there is none."""
    from_post: frozenset[PersonId] = frozenset()
    """Who lives at the post and is in town now, drawn here or indoors. Their tile goes by it (SC72)."""


class GroupKind(Enum):
    TOWN_MIX = "town_mix"
    CREW = "crew"
    OWN_MIX = "own_mix"


@dataclass(frozen=True)
class Group:
    kind: GroupKind
    who: str
    """Whose day is the group's: the town mix, the crew, or the person themselves."""


@dataclass(frozen=True)
class BentView:
    """A job that somebody can't do, or does slower or faster than usual (SC41)."""

    card: CardId
    percent: int | None
    """Faster than usual by this much, slower where it is under 0. None: they can't do it."""
    unset: tuple[CrewId, ...]
    """Where they can be put and it is worked by the part of the day that nothing is set for."""


@dataclass(frozen=True)
class PersonView:
    """Somebody the player has met (SC60, SC72)."""

    person: PersonId
    face: str | None
    crew: CrewId | None
    place: PlaceId | None
    """Where they are now. None: away from every place with a page."""
    doing: str | None
    """The whole sentence, their name in it. None: on no card that is on screen."""
    kept: str | None
    """Why they can't be sent, in words. None: they can."""
    card: CardId | None = None
    """The card on screen that they are on. None: on none that may be named."""
    idle: bool = False
    """Nothing in the mix that the player set for them can run (SC72)."""
    short_jobs: tuple[CardId, ...] = ()
    """The jobs they will go on by themselves that wait for a store (SC24). The card says what it lacks."""
    group: Group | None = None
    """None: they aren't in town, or are out on a job."""
    goes_to: tuple[CrewId, ...] = ()
    """The town mixes and crews that PlacePeople takes them to, the one they are at among them. Empty: they can't be moved."""
    stays: str | None = None
    """Why the player can't move them, in their crew's words (SC41). None: they can be moved, or the sheets don't say."""
    job_name: str | None = None
    """What `doing` says they are doing, without their name: their sheet has that over it (SC72)."""
    bent: tuple[BentView, ...] = ()
    """For somebody who can be moved."""
    day_off: bool = False
    """They have a day off (SC72)."""
    no_work: bool = False
    """They can be given no work for now: not started yet, hurt, away on a job or living at the post (1159). `kept` or `place` may say why."""


@dataclass(frozen=True)
class PlaceView:
    """A place with a page of its own (SC32). Its cards, stores, people and changeable answers are those that name it."""

    place: PlaceId
    new: bool
    picture: Picture | None
    reached: str | None
    """The line that reaches it, in words."""
    counts: tuple[str, ...]
    became: str | None
    """One line, once it is finished (SC33)."""
    past: tuple[str, ...]
    """What happened there, oldest first, in words: the page keeps it once the place is finished (SC33)."""


@dataclass(frozen=True)
class MarkView:
    """A place on the map that can be tapped."""

    place: PlaceId
    x: int
    y: int


@dataclass(frozen=True)
class NameView:
    """Words written on the map, which lead nowhere."""

    text: str
    x: int
    y: int


class LampState(Enum):
    """How a cairn's lamp stands. No code knows one yet (E9)."""

    UNLIT = "unlit"


@dataclass(frozen=True)
class LampView:
    """A cairn's lamp on the map."""

    x: int
    y: int
    state: LampState


@dataclass(frozen=True)
class SheetView:
    """One sheet of the map that has opened (SC34)."""

    sheet: str
    title: str
    new: bool
    picture: Picture
    """Its pieces are the ground that holds now, the first at the bottom."""
    marks: tuple[MarkView, ...]
    names: tuple[NameView, ...]
    lamps: tuple[LampView, ...] = ()
    """In order from the city's gate."""
    rim: tuple[tuple[tuple[int, int], ...], ...] = ()
    """The parts of the Rim, each a line through its points, one point for a part that is one place."""
    dunes: bool = False
    """Low dunes run round the outside of the Rim's line."""


class Plays(Enum):
    ONCE = "once"
    BED = "bed"
    MUSIC = "music"
    SILENCE = "silence"


@dataclass(frozen=True)
class PlacedOn:
    """The lines a placed sound hangs on (SC62): only those that are in the view."""

    on_line: tuple[str, ...]
    far_line: tuple[str, ...]
    off_line: str | None
    cut: bool
    """At off_line it is cut, and fades otherwise."""


@dataclass(frozen=True)
class SoundView:
    """A sound whose condition holds. A stop has already taken out the beds it ends, and `same_as` is already followed (SC62)."""

    sound: str
    plays: Plays
    pieces: tuple[str, ...]
    """Recordings. Several are taken in turn for MUSIC and are parts of one sound otherwise. Empty: it plays as silence."""
    place: PlaceId | None
    """The page it is heard on. None: everywhere."""
    keeps: tuple[str, ...]
    """The sounds a SILENCE leaves playing."""
    caption: str | None
    """What it tells, when nothing else on screen does (SC64)."""
    placed: PlacedOn | None = None
