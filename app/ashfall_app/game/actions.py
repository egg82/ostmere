"""Everything the player can do, as one closed union of plain values, and why the game says no."""
from dataclasses import dataclass
from enum import Enum

from ..design.conditions import Value
from ..design.ids import BeatId, BillId, ConsumerId, CrewId, EffectId, PersonId, PlaceId, StateId
from ..economy.cards import Wait
from ..economy.state import Part, PartyRule, Queued, Rule
from ..engine.core.ids import AnswerId, CardId, LineKey, MixId, OfferId, StoreId


@dataclass(frozen=True)
class GiveAnswer:
    """A first answer, or a change to one: the save knows which."""

    question: OfferId
    answer: AnswerId


@dataclass(frozen=True)
class Send:
    """Sends a party, or starts a card that waits for a tap (nobody named). An empty party on a card that is running takes its
    people off after this trip. On a card that goes again by itself, it names who goes from the next trip on."""

    card: CardId
    people: tuple[PersonId, ...]


@dataclass(frozen=True)
class OrderJob:
    """Orders a job that takes no hand of the player's, also while a store is short: it starts by itself once it can. Or takes that back,
    while nothing of it has begun."""

    card: CardId
    stands: bool


@dataclass(frozen=True)
class ChangeSetting:
    card: CardId
    state: StateId
    value: Value


@dataclass(frozen=True)
class SaveMix:
    """A new mix or a new form of one."""

    mix: MixId
    parts: tuple[Part, ...]
    name: str | None = None
    """What the player called it. None: it keeps the name it has."""


@dataclass(frozen=True)
class StartShare:
    """A job takes a share of the player's running mix and starts, in one (765): `parts` is that mix with the share in it. A job
    that is begun already is charged nothing more."""

    card: CardId
    mix: MixId
    parts: tuple[Part, ...]


@dataclass(frozen=True)
class SaveOwn:
    """A mix that somebody else has too, saved for one day alone (773): `mix`, a copy of `shared` with these parts, goes on for `who`, and
    `shared` stays as it is."""

    who: PersonId | CrewId
    shared: MixId
    mix: MixId
    parts: tuple[Part, ...]
    name: str | None = None


@dataclass(frozen=True)
class DeleteMix:
    """Every rule that runs the mix goes with it, in the same action, and it leaves every mix that holds it (economy/hands/mixes.py)."""

    mix: MixId


@dataclass(frozen=True)
class DropMix:
    """The page's own, for a mix that the player has closed: it goes only if it has nothing in it and nothing names it (803)."""

    mix: MixId


@dataclass(frozen=True)
class RunMix:
    who: PersonId | CrewId
    mix: MixId | None
    """None: the mix is taken off a person, who goes back to the town's work."""


@dataclass(frozen=True)
class SetRules:
    who: PersonId | CrewId
    rules: tuple[Rule, ...]
    under_next: int | None = None
    """How many of them, counted from Otherwise, are under Next's row (SC75). None: those that were."""


@dataclass(frozen=True)
class NewTownMix:
    """A new town mix with `who` on it and a new mix running in it (974), in one."""

    who: PersonId
    mix: MixId
    parts: tuple[Part, ...]
    name: str | None = None
    """The town mix's. None: the game names it."""


@dataclass(frozen=True)
class SetQueue:
    """The whole of what the player's hands do next, in order. Only the opening has one (ruling 463)."""

    queue: tuple[Queued, ...]
    tapped: bool = False
    """The first is a line the player starts now, as a tap starts a job. Without it the list is only put in order."""


@dataclass(frozen=True)
class PlacePeople:
    """All of them go to one place at once, or nobody does. Each leaves the mix of their own and keeps their rules (960)."""

    people: tuple[PersonId, ...]
    to: CrewId | None
    """A crew or a town mix. None: a new town mix."""


@dataclass(frozen=True)
class NameTownMix:
    mix: CrewId | None
    """None: a new one."""
    name: str
    """Empty: the game names it."""


@dataclass(frozen=True)
class DeleteTownMix:
    """Whoever is on it goes to the first, which can't be deleted (961)."""

    mix: CrewId


type Ordered = tuple[StateId, ...] | tuple[PlaceId, ...] | tuple[BillId, ...]


class OrderList(Enum):
    CHAIN = "chain"
    CARTS = "carts"
    BILL = "bill"


@dataclass(frozen=True)
class SetOrder:
    which: OrderList
    order: Ordered


@dataclass(frozen=True)
class SetPartyRule:
    """The rule for every job with one place (EN44)."""

    rule: PartyRule


@dataclass(frozen=True)
class SplitStore:
    store: StoreId
    shares_bp: tuple[tuple[ConsumerId, int], ...]


@dataclass(frozen=True)
class FeedStore:
    """What drains a store all the time, in the order it is to be fed, the first first (SC82)."""

    store: StoreId
    order: tuple[EffectId, ...]


@dataclass(frozen=True)
class PayBill:
    """Pays a line that went unpaid, on any day."""

    line: BillId


@dataclass(frozen=True)
class SizeCarts:
    """Which carts run on the line, picked on its road's page."""

    small: bool


@dataclass(frozen=True)
class SceneShown:
    """The last line has been on screen. Until then the scene is in Story.unshown and starts again when the page opens (SC7)."""

    beat: BeatId


type Action = (GiveAnswer | Send | OrderJob | ChangeSetting | SaveMix | DeleteMix | DropMix | RunMix | SetRules | SetQueue | PlacePeople | SetOrder
               | SetPartyRule
               | SplitStore | FeedStore | PayBill | SizeCarts | SceneShown | StartShare
               | SaveOwn | NameTownMix | DeleteTownMix | NewTownMix)


class Why(Enum):
    STALE = "stale"
    """Made against another count. The page reads the save again and nothing was applied."""
    GONE = "gone"
    """The card, question or answer isn't on screen now."""
    GREYED = "greyed"
    SHORT = "short"
    BUSY = "busy"
    LEFT_OUT = "left_out"
    HURT = "hurt"
    """In bed, or up and still kept from this card."""
    DOG_ALONE = "dog_alone"
    """The player goes alone or not at all while the dog is here."""
    BAR_FULL = "bar_full"
    """The walk would fill their bar (2045)."""
    PARTY_SIZE = "party_size"
    NOT_OFFERED = "not_offered"
    BAD_SHAPE = "bad_shape"
    """A mix over the whole, a nesting circle, an order that isn't a reordering. The page can't make one."""
    UNKNOWN_CARD = "unknown_card"
    QUEUE_FULL = "queue_full"
    QUEUED = "queued"
    """An entry of the queue names the mix, so it can't be deleted."""
    NOT_BUILT = "not_built"
    """The part of the game that would do it isn't there yet. It goes before the release."""


@dataclass(frozen=True)
class Refusal:
    """Nothing changed. Data, not words: the page has the words by `why`."""

    why: Why
    line: LineKey | None = None
    """The sheets' own reason, for GREYED."""
    short: tuple[tuple[StoreId, int], ...] = ()
    """What is missing and how much, in engine units."""
    people: tuple[tuple[PersonId, CardId | StateId], ...] = ()
    """Who can't go, and the job or state that keeps them."""
    waits: tuple[Wait, ...] = ()
    """What else an opening's card waits for, for GREYED."""
    card: CardId | None = None
    """The card that waits, or for BUSY the one that has the hands. The needs of one that waits have words of their own under Named.NEED, where main has any."""
    unfelt: StateId | None = None
    """The state of a need that the card meets and nobody has: it has that need's word, under Named.FELT."""
