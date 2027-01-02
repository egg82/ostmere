"""What the page sends. An action, a party and a preview carry `after`, the View.actions that the page drew from: any other count
is refused as stale, and nothing of the request is applied."""
from typing import Annotated, Literal

from pydantic import Field, field_validator

from ...economy.state import Me, Pick
from ...game.actions import OrderList
from ...game.calendar import DAY
from .base import Id, SceneId, Share, Wire, Words
from .day.days import NeedIs, Part, Queued, Rule, OnStore, SeasonIs, TapRule

MOST_PEOPLE = 64
MOST_ROWS = 200
"""Bounds on a request's lists, so a page can't send without end. Both are above what one list on screen holds."""


class AnswerQuestion(Wire):
    """A first answer, or a change to one."""

    kind: Literal["answer"]
    question: Id
    answer: Id


class Send(Wire):
    """Sends a party, or starts a card that nobody is picked for. Nobody named, on a card that is out, takes its people off after
    this trip."""

    kind: Literal["send"]
    card: Id
    person_ids: Annotated[list[Id], Field(max_length=MOST_PEOPLE)]


class OrderJob(Wire):
    """Orders a job by its `job_order`, which starts by itself once its stores are there. `stands` false takes the order back, while
    nothing of the job has begun."""

    kind: Literal["order_job"]
    card: Id
    stands: bool


class ChangeSetting(Wire):
    kind: Literal["change_setting"]
    card: Id
    setting: Id
    option: Id


class SaveMix(Wire):
    """A new mix or a new form of one. `mix` is the page's own id for a new one."""

    kind: Literal["save_mix"]
    mix: Id
    name: Words | None
    """What the player called it. Null: it keeps the name it has."""
    parts: Annotated[list[Part], Field(max_length=MOST_ROWS)]


class StartShare(Wire):
    """A job takes a share of the player's running mix and starts, all of it or nothing. `parts` is the mix `mix` with the share in
    it, as `save_mix` would send it; with no mix yet, `mix` is the page's own id for a new one."""

    kind: Literal["start_share"]
    card: Id
    mix: Id
    parts: Annotated[list[Part], Field(max_length=MOST_ROWS)]


class SaveOwn(Wire):
    """A mix that somebody else has too, saved for one day alone: `mix`, the page's own id for a copy of `shared` with these parts, goes
    on for `owner`, whose rules that ran `shared` run it, and `shared` stays as it is."""

    kind: Literal["save_own"]
    owner: Id
    shared: Id
    mix: Id
    name: Words | None
    """What the player called the copy. Null: the game names it."""
    parts: Annotated[list[Part], Field(max_length=MOST_ROWS)]


class DeleteMix(Wire):
    """The server removes every rule that runs the mix, and takes it out of every mix that holds it, in the same action."""

    kind: Literal["delete_mix"]
    mix: Id


class DropMix(Wire):
    """A mix that the page finds `spare` and has neither open nor in draft (803). Refused as `gone` if it isn't spare any more."""

    kind: Literal["drop_mix"]
    mix: Id


class RunMix(Wire):
    kind: Literal["run_mix"]
    owner: Id
    mix: Id | None


class SetRules(Wire):
    kind: Literal["set_rules"]
    owner: Id
    rules: Annotated[list[Rule], Field(max_length=MOST_ROWS)]
    under_next: Annotated[int, Field(ge=0, le=MOST_ROWS)] | None = None
    """How many of the player's, the last of them before otherwise, stand under Next's row. Null: those that stood there and still are in the list."""

    @field_validator("rules")
    @classmethod
    def _no_names(cls, rules: list[Rule]) -> list[Rule]:
        if any(isinstance(rule, TapRule) and rule.name is not None or any(isinstance(when, OnStore | SeasonIs | NeedIs) and when.name is not None for when in (rule.when, rule.and_when))
               for rule in rules):
            raise ValueError("a rule is sent with no name")
        return rules


class SetQueue(Wire):
    """The whole queue in its new order."""

    kind: Literal["set_queue"]
    queue: Annotated[list[Queued], Field(max_length=MOST_ROWS)]
    tapped: bool = False
    """The first is a line that the player starts now, as a tap starts a job, and not one that waits its turn."""


class PlacePeople(Wire):
    """All of them go to one place at once, or nobody does. Each leaves the mix of their own and keeps their rules."""

    kind: Literal["place_people"]
    person_ids: Annotated[list[Id], Field(min_length=1, max_length=MOST_PEOPLE)]
    goes_to: Id | None
    """A crew or a town mix. Null: a new town mix, which comes last of them."""


class NewTownMix(Wire):
    """A new town mix with this person on it and a new mix running in it, all of it or nothing."""

    kind: Literal["new_town_mix"]
    person_id: Id
    mix: Id
    """The page's own id for the new mix."""
    parts: Annotated[list[Part], Field(max_length=MOST_ROWS)]
    name: Words | None
    """The town mix's. Null: the game names it."""


class NameTownMix(Wire):
    kind: Literal["name_town_mix"]
    town_mix: Id | None
    """Null: a new one."""
    name: Words | None
    """Null: the game names it."""


class DeleteTownMix(Wire):
    """Whoever is on it goes to the first, which can't be deleted."""

    kind: Literal["delete_town_mix"]
    town_mix: Id


class SetOrder(Wire):
    """The whole list in its new order."""

    kind: Literal["set_order"]
    which: OrderList
    ids: Annotated[list[Id], Field(max_length=MOST_ROWS)]


class SetPartyRule(Wire):
    """The rule for every job with one place."""

    kind: Literal["set_party_rule"]
    who: Pick
    twice: bool
    me: Me


class SharePart(Wire):
    consumer: Id
    share: Share


class SplitStore(Wire):
    kind: Literal["split_store"]
    store: Id
    shares: Annotated[list[SharePart], Field(max_length=MOST_ROWS)]


class FeedStore(Wire):
    """What drains a store all the time, in its new order, the first fed first."""

    kind: Literal["feed_store"]
    store: Id
    order: Annotated[list[Id], Field(max_length=MOST_ROWS)]


class PayBill(Wire):
    kind: Literal["pay_bill"]
    line: Id


class SizeCarts(Wire):
    kind: Literal["size_carts"]
    small: bool


class SceneShown(Wire):
    """The scene's last line has been on screen."""

    kind: Literal["scene_shown"]
    scene_id: SceneId


type Action = Annotated[
    AnswerQuestion | Send | OrderJob | ChangeSetting | SaveMix | DeleteMix | DropMix | RunMix | SetRules | SetQueue | PlacePeople | SetOrder | SetPartyRule | SplitStore | FeedStore | PayBill
    | SizeCarts | SceneShown | StartShare | SaveOwn | NameTownMix | DeleteTownMix | NewTownMix,
    Field(discriminator="kind"),
]


class BeginRequest(Wire):
    """A new game, for a browser or an account that has none. One that has a game keeps it and opens it."""

    second_of_day: Annotated[int, Field(ge=0, lt=DAY)]
    """Seconds since midnight on the player's own clock. The game's dawns follow it."""


class OpenRequest(Wire):
    arriving: bool
    """True when the page has just been opened, and again for as long as the answer is `catching_up`. False when a page that was open
    already reads the game again: that begins no visit, so what the last one said is still there."""


class ActRequest(Wire):
    after: int
    action: Action


class PartyRequest(Wire):
    """What the card would say of this party. Nothing is sent and nothing changes."""

    after: int
    card: Id
    person_ids: Annotated[list[Id], Field(max_length=MOST_PEOPLE)]


class PreviewRequest(Wire):
    """What these actions would do, tried on a copy. For the mix editor, before anything is saved."""

    after: int
    trying: Annotated[list[Action], Field(max_length=20)]
    as_saved: bool = False
    """The mix editor's look at the mix as saved. It and the look at the mix as edited don't cut each other short."""


class TimesRequest(Wire):
    """When the card would be done after each of these, tried by itself on a copy. For the keys of a share on a card."""

    after: int
    card: Id
    trying: Annotated[list[Action], Field(min_length=1, max_length=5)]


class DayRequest(Wire):
    page_id: Id
    """A page of the Book's `happened` part."""


class LookRequest(Wire):
    """What the player has now opened or dismissed, so that its mark clears. It isn't an action: it carries no count, changes nothing
    in the game, and sending it twice is the same as once."""

    card_ids: Annotated[list[Id], Field(max_length=MOST_ROWS)]
    question_ids: Annotated[list[Id], Field(max_length=MOST_ROWS)]
    page_ids: Annotated[list[Id], Field(max_length=MOST_ROWS)]
    note_ids: Annotated[list[Id], Field(max_length=MOST_ROWS)]
    other_ids: Annotated[list[Id], Field(max_length=MOST_ROWS)]
    """Screens, places, map sheets and stores."""
    people_ids: Annotated[list[Id], Field(max_length=MOST_ROWS)] = []
    """Whom the town's picture draws while it is on screen: they have been met. Only those it does draw now are kept."""
    talk_ids: Annotated[list[Id], Field(max_length=MOST_ROWS)] = []
    """Lines of View.talk that have been on screen, and those of View.home once the player has gone on from them. Until then an
    answer's reply and the coming home come again with every view, a reload included."""
    end_ids: Annotated[list[Id], Field(max_length=MOST_ROWS)] = []
    """View.end.edge, once the player has gone on from that screen."""
    used_ids: Annotated[list[Id], Field(max_length=MOST_ROWS)] = []
    """Cards that the player has opened or tapped: an everyday job among them is new no more."""


