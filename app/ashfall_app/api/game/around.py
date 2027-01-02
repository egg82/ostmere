"""The goal, the season, stores, skills, roads and the season's bill."""
from ...design.opening.needs import Tone
from ...design.opening.opens import PagePart
from ...game.work import ScreenKind
from .base import Amount, At, HandSeconds, Id, Motion, Price, Rate, Share, Thing, Units, Wire, Words
from .day.days import TapRule
from .words import Beside
from .work import Setting


class Count(Wire):
    have: int
    of: int


class Goal(Wire):
    text: Words
    leads: Beside | None
    """Where a tap on it goes (SC44). Null: nowhere."""
    tallies: list[Count]


class Landing(Wire):
    """When an open goal's next stage lands if nothing is changed."""

    card: Id
    name: Words
    lands_at: At | None
    """Null: not within what was looked at, which is never a guess."""
    short_of: Thing | None
    """The store that limits it. Its `made_by` says what makes it."""


class Season(Wire):
    season_id: Id
    name: Words | None
    """Null: the sheets have no word for it."""
    effects: list[Words]
    next: Words | None
    """Null before the sign."""
    next_id: Id | None
    """With `next`."""
    days_left: int | None
    """At most. Null: nothing is counting, and the card says so."""


class Source(Wire):
    source: Id | None
    """Null: the last row, for what the named rows don't account for."""
    name: Words
    rate: Rate


class Split(Wire):
    consumer: Id
    name: Words
    share: Share


class HeldUnits(Wire):
    """What an entry of Next holds of a store (SC46)."""

    card: Id
    name: Words
    units: Units


class Drain(Wire):
    id: Id
    name: Words | None
    """Null: what everybody eats."""
    gets_none: bool
    rate: Rate
    movable: bool
    source: Id | None


class Store(Wire):
    store: Id
    name: Words
    at_place: Thing | None
    """The outpost whose own it is. Null: the town's."""
    new: bool
    now: Motion | None
    """Null: nobody has counted it, and the page says that and no number."""
    cap: Units | None
    """Null: it has none."""
    fills_at: At | None
    empties_at: At | None
    rate_until: At | None
    """When what moves it now is known to end: a time worked out from the rate is said only up to here (953). Null: nothing ends it."""
    sources: list[Source]
    """Everything that changes the rate, adding up to it: `now.rate` and `carted`."""
    carted: Rate
    """What of the rate carts take a load at a time: the page writes it with the rate, and `now` leaves it out. Not above 0."""
    wants: list[Source]
    """Empty, and somebody goes short of it: each that takes from it, with what it would take. Else nothing."""
    made_by: list[Id]
    """The cards on screen that make it."""
    split: list[Split]
    held_by: list[HeldUnits]
    """In the list's order. What is held is still in the store and in its number."""
    rated: bool
    """False: hours or carts, so the page says how much is left and no rate."""
    rounded_up: bool
    """True: what there is of it is said rounded up, so that 0 is only said when none is left. A price or a bar over it isn't."""
    find: bool
    """It comes by a find: the page lists it after the others, and not at all with none left."""
    drains: list[Drain]
    """What takes from it all the time, the first fed first."""
    """Its rate is about to change, so the page says no time of when it fills or empties."""
    wolves: Words | None
    """How often raids come and what one tonight would take of it, to say where the store is opened up. No part of its rate."""
    kept: Words | None
    """What of it is kept, and for whom, to say where the store is opened up. No part of its rate."""


class Skill(Wire):
    skill: Id
    name: Words
    level: int
    top: int
    now: Motion
    """Experience in thousandths of a hand-second, stopping at the next level."""
    level_from: Units
    """Where this level began, in the same units."""
    level_to: Units | None
    """None at the top."""
    brings: Words | None
    """What the next level brings, or that there is none."""
    raised_by: list[Id]
    """The cards on screen that raise it."""


class Guard(Wire):
    guard: Id
    name: Words
    on: bool
    costs: list[Amount] | None
    """Null once the page leaves costs out."""
    work: HandSeconds
    """Hand-seconds, for a price in hours."""


class Said(Wire):
    """Something by its id, with its name where the sheets have one."""

    id: Id
    name: Words | None


class Road(Wire):
    """Where the next raid on a road would go."""

    road: Id
    name: Words
    raids: Said | None
    """Where the next one goes. Null: nowhere."""
    loses: list[Amount]
    guards: list[Guard]
    standing: list[Said]
    """What stands at the place it goes for. Empty: unguarded."""
    turned: Said | None
    """It would be turned away there. Null: it would not."""
    posted: list[Words]
    """What the sheets say on the road's page."""
    forecast: bool
    """False: only `posted` is known, and nothing above says where a raid would go."""
    settings: list[Setting]
    """What is picked on this page. Empty: nothing is."""


class NeedBar(Wire):
    """What one place has of what it needs."""

    row: int
    name: Words
    place: Id | None
    needs_units: int
    arrived_units: int
    on_road_units: int
    short_at: At | None
    """Null: it doesn't go short. The lowest goes first."""


class FeltOut(Wire):
    """What brought the need on."""

    text: Words
    leads: Beside | None
    """Where a tap on it goes: the store that is short. Null: the words are only said."""


class FeltMix(Wire):
    """The town mix that a rule on the need is offered for as well as for the player."""

    owner: Id
    """Whose of `days` it is."""
    waiting: list[int]
    """Its rules under its name: places in the `rules` of that day."""
    new_rule: TapRule
    """What its "New rule" is filled in with: the first job of the need that its people can do, which may not be the player's."""


class Felt(Wire):
    """A need of the player's own that is on: a chip at the head of the page. One that is off or hasn't opened isn't sent."""

    need: Id
    name: Words
    costs_now: Words
    """What it costs while it is on, drawn beside the name."""
    tone: Tone
    need_out: Words | None
    """What has run out behind it."""
    brought: FeltOut | None
    """Opened, under "Why". Null: nothing to say of what brought it on."""
    ends_at: At | None
    """Under "Why" too: when the need is over at the rate of now, said as beside a store (`need_ends`). Null: nothing is said."""
    ends_holding: Price | None
    """Under "Why" too, as a row of a price: the amount of a store that the need ends at (`need_units`). Null: it ends at none, or it isn't known."""
    helps: list[Id]
    """The cards of "What helps", in order: those of the need's `met_by` in `rule_needs` that can help now. Their tiles are in `cards`."""
    waiting: list[int]
    """The player's rules under "Rule": places in the `rules` of the first of `days`."""
    new_rule: TapRule | None
    """What "New rule" is filled in with. Null: the Rules page isn't there, or no job can be ruled."""
    for_mix: FeltMix | None
    """Under the player's: the town mix that a rule on the need is offered for too. Null: none has anybody who can do one of its jobs."""


class Camp(Wire):
    """The camp's level, from the first one reached. It isn't among `stores`."""

    title: Words
    now: Motion
    level_from: Units
    """Where the bar starts: the amount at the level reached."""
    level_to: Units | None
    """The amount at the next level. Null: there is no next."""
    next: Words | None
    held_at: Units | None
    """Where the store stops while the next level waits. Null: it doesn't wait."""
    held_says: Words | None
    """What is said instead of `next` once the store is there."""


class Coming(Wire):
    """The next new thing that comes by itself: when, and never what."""

    at: At
    later: bool
    """It is a day off or more: `coming_later` words it, and not `coming_new`."""


class Opened(Wire):
    """What of the page has opened, in the opening. A store that hasn't isn't sent at all."""

    open_parts: list[PagePart]
    open_skills: list[Id]


class Bill(Wire):
    line: Id
    name: Words
    costs: list[Amount]
    work: HandSeconds
    unpaid: bool
    """It can be paid on any day."""


class BillCard(Wire):
    due_at: At | None
    """Null: only a turn of the season takes any of it."""
    rows: list[Bill]
    """In the player's order."""


class Screen(Wire):
    """A tab, page or board that has opened. One that hasn't isn't sent."""

    screen: ScreenKind
    new: bool
