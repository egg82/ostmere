"""The economy's entry points, called by game/ alone. Each takes the economy and gives a new one."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from fractions import Fraction

from ..design.cards import Due, Sets
from ..design.catalogue import Catalogue
from ..design.conditions import Fact, Facts, Name, Value
from ..design.effects import Effect
from ..design.ids import BeatId, ConsumerId, PersonId, StateId
from ..design.records import Move
from ..design.scenes.moves import Held
from ..engine.core.ids import CardId, SkillId, StoreId
from .again import afresh, turned
from .bill import paying
from .bill.first_day import held as held_back
from .cardlife.away import looked_in, night_away
from .cardlife.comes_round import stamped
from .cardlife.hurts import up_again
from .cardlife.odds import Odds, odds_now
from .cards import chosen, light, set_now, state_of
from .changes import RaidsTold, held as held_in, in_piles, let_on, move, pay, price as price_of, tell_raids
from .fires import Firing, fired
from .hands.bar import DayBar, bar_of
from .hands.cut_in import sent
from .hands.fresh import rolled
from .loop import Instant, Loop, Over
from .nights.dawns import Dawn as Dawn
from .nights.night import Dawned, passed
from .nights.places import worn
from .nights.road import rested
from .nights.weekly import came
from .orders import Order, ordered
from .plan import NIGHTFALL
from .placing.record import NO_TOWN_MIXES
from .state import Economy, Finished, Orders, RaidState
from .stores import Town, stocked
from .limits import pelts
from .loads import brought
from .limits.runs import first_goods, first_load


@dataclass(frozen=True)
class Reopen:
    card: CardId


@dataclass(frozen=True)
class Sent:
    """The player names who goes on a card. Nobody named is the tap that starts it, or takes its people off after this trip."""

    card: CardId
    people: tuple[PersonId, ...] = ()


@dataclass(frozen=True)
class Chosen:
    """The player has changed a card's setting. The value itself goes to story.steps.put."""

    card: CardId
    setting: StateId
    cost: Mapping[StoreId, int] = field(default_factory=dict[StoreId, int])
    """What raising it takes, in engine units (bill/lowered.py). There is enough."""


@dataclass(frozen=True)
class LightCame:
    """The first visit after a night is open, and what was left is settled. `run` then finishes the cards that wait for this,
    before the visit's scenes are picked."""


@dataclass(frozen=True)
class Watched:
    """Somebody is looking in. `run` then finishes the cards that stopped one step short until a visit (EN51)."""


@dataclass(frozen=True)
class SeasonTurned:
    """The story has turned the season, on the visit that is ending now. After every scene of the visit and the questions it asks."""

    by: BeatId | None = None
    """The scene that did."""


@dataclass(frozen=True)
class VisitBegan:
    """A visit has begun, and none of its scenes has played."""


type Change = (Effect | Move | Reopen | RaidsTold | Sent | Chosen | LightCame | Watched | VisitBegan | SeasonTurned | paying.Paid
               | Firing | Order)
"""All that a visit or an action can do to the economy: a cost or gift, a scene's gives and takes, a finished card undone, what the
player has now been shown, and what they have ordered."""


@dataclass(frozen=True)
class Step:
    economy: Economy
    finished: Finished | None
    """Not None: it stopped at that instant, for the story to apply the marks before anything else moves."""
    changed: frozenset[Name]
    """Every name a condition could read that is different now. What re-tests conditions."""
    stopped: bool = False
    """From `run`: there may be more to do before `to`, or at it. Apply what is here to the story and call `run` again."""
    sets: tuple[Sets, ...] = ()
    """From `run`: settings whose value was taken away (EN39). It stopped there, and goes on once they are put. From `dawn` and `apply`: what
    the bill sets, a paid line's `sets` and an unpaid one's `unpaid_sets`, in the order it ran, for `game` to hand to
    story.steps.put one by one."""
    moved: Mapping[StoreId, int] = field(default_factory=dict[StoreId, int])
    """From `apply` alone: all that a store's gifts and takes came to, below 0 for out of it, in engine units. What went on to the
    open builds' piles because the store was full is in it."""
    piled: Mapping[StoreId, int] = field(default_factory=dict[StoreId, int])
    """The part of `moved` that went into those piles. Never below 0, and absent for none."""
    earlier: tuple[Finished, ...] = ()
    """From `run`: finishes before `finished`, or before it stopped for another reason, that are nothing to the story but a count. The economy has them already, and the story needn't."""
    over: Over | None = None
    """From `run`: `finished` and its bar, for the next `run` if the story made nothing of it."""


PAYS: Mapping[Dawn, Due] = {Dawn.TENTH_DAY: Due.DAY_10, Dawn.WEEK: Due.WEEKLY}


def begin(catalogue: Catalogue, first_dawn: int) -> Economy:
    """The economy at time 0, with the calendar's `first_dawn`. What a store, a card or anybody's day isn't named for has never been touched."""
    return stocked(Economy(0, {}, {}, {}, (), {}, (), (), (), (), {}, NO_TOWN_MIXES, Orders((), (), (), (), None, {}), (), RaidState({}, frozenset(), ()),
                   frozenset(), {}, {}, first_dawn - NIGHTFALL), catalogue)


def run(economy: Economy, catalogue: Catalogue, facts: Facts, to: int, seed: int, watched: frozenset[StateId] | None = None,
        seen: Callable[[Instant], None] | None = None, over: Over | None = None) -> Step:
    """Event by event up to `to`, or to the first stage that finishes, setting that falls, card that starts afresh, party that leaves
    or `watched` count that changes (`Step.stopped`).
    Between events every rate is constant, so splitting a span anywhere gives the same economy. `to` is never past the next dawn. A card done over and over
    in a town that stands as it stood is gone on from (EN79). `seed` is the save's, for the roll of a card that finishes.
    `seen` is shown every instant at which a rate or a count could change, and changes nothing. `over` is the last step's, if the story made nothing of it."""
    loop = Loop(economy, catalogue, facts, over=over, watched=None if seen else watched)
    billed = paying.settle(loop.now().town)
    before = dict(loop.live.counts)
    if billed.economy != loop.economy:
        loop.economy = billed.economy
        loop.now()
        return replace(_step(loop, before, facts), sets=billed.sets, stopped=True)
    finished = loop.run(to, watched, seen)
    if finished and finished.last and (state := state_of(loop.economy, finished.card)).chances:
        loop.economy, finished = rolled(loop.economy, catalogue.cards[finished.card], state, finished, seed)
    stopped = finished is not None or loop.turned or bool(loop.sets or loop.afresh) or watched is not None and bool(loop.stood)
    return replace(_step(loop, before, facts, finished, (*loop.afresh, *loop.left)), sets=loop.sets, stopped=stopped,
                   earlier=loop.earlier, over=Over(finished, loop.bar) if finished else None)


def _step(loop: Loop, before: Mapping[StateId, Value], facts: Facts, finished: Finished | None = None,
          changed: tuple[Name, ...] = (), moved: Mapping[StoreId, int] | None = None, piled: Mapping[StoreId, int] | None = None) -> Step:
    """`changed` beside the counts that came out different."""
    names = {(Fact.STATE, str(s)) for s, v in loop.live.counts.items() if v != before[s] or v != facts.value((Fact.STATE, s))}
    return Step(loop.economy, finished, frozenset((*names, *changed, *loop.stood)), moved=moved or {}, piled=piled or {})


def dawn(economy: Economy, catalogue: Catalogue, facts: Facts, due: frozenset[Dawn], seed: int) -> Step:
    """What spoiled in the night and what this dawn brings: fuel, feeds, the bill, raids, heals and rolls. `run` has come to this instant."""
    loop = Loop(economy, catalogue, facts)
    town, before = loop.now().town, dict(loop.live.counts)
    town = replace(town, economy=night_away(town, Dawn.VISITED in due))
    if Dawn.TURN in due:
        town = replace(town, economy=pelts.turned(town, None))
    pays = next((pays for what, pays in PAYS.items() if what in due), None)
    billed = passed(Dawned(town, Dawn.TURN in due, pays, Dawn.VISITED in due, seed, Dawn.SEEN_WEEK in due, Dawn.FIRST_DAYS in due))
    loop.economy, back = turned(replace(town, economy=billed.economy), Dawn.TURN in due)
    loop.now()
    return replace(_step(loop, before, facts, changed=back), sets=billed.sets)


def apply(economy: Economy, catalogue: Catalogue, facts: Facts, changes: tuple[Change, ...]) -> Step:
    """The story's changes, in order. A take stops at what is there."""
    loop = Loop(economy, catalogue, facts)
    town = loop.now().town
    before, moved, piled, names = dict(loop.live.counts), dict[StoreId, int](), dict[StoreId, int](), list[Name]()
    sets = list[Sets]()
    for change in changes:
        went: Mapping[StoreId, int] = {}
        match change:
            case Move():
                after, went = move(town, change)
                if change is first_load(town.plan.catalogue):
                    after, went = first_goods(replace(town, economy=after), CardId("trade_run"), went, move)
            case Effect():
                after, went = pay(town, change)
                after = brought.paid(catalogue, paying.answered(replace(town, economy=after), change), change.id, went)
            case Reopen(card):
                after = replace(town.economy, cards={**town.economy.cards, card: afresh(state_of(town.economy, card))})
                names += [(Fact.BEGUN, card), (Fact.STAGE, card), (Fact.SENT, card)]
            case LightCame():
                after = up_again(replace(town, economy=looked_in(replace(town, economy=light(town)))))
            case Watched():
                after = let_on(town.economy)
            case Firing():
                after = fired(town)
            case Sent(card, people):
                after = sent(town, card, people)
            case Chosen(card, setting, cost):
                after = chosen(paying.paid_now(town, cost), card, setting)
                after = came(replace(town, economy=after), setting)
            case SeasonTurned(by):
                billed = paying.season_turned(replace(town, economy=pelts.turned(replace(town, economy=worn(town)), by)), by, lambda at: turned(at, True, night=False)[0])
                after, sets = billed.economy if held_back(billed.economy) else rested(billed.economy), [*sets, *billed.sets]
                names += turned(town, True, night=False)[1]
            case VisitBegan():
                billed = paying.looked_in(town)
                waited = held_back(town.economy) and not held_back(billed.economy)
                after, sets = stamped(rested(billed.economy) if waited else billed.economy), [*sets, *billed.sets]
            case paying.Paid(name):
                billed = paying.pay(town, name)
                after, sets = billed.economy, [*sets, *billed.sets]
            case RaidsTold(raids):
                after = tell_raids(town.economy, raids)
            case _:
                after = ordered(town, change)
        for store, n in went.items():
            moved[store] = moved.get(store, 0) + n
            if more := in_piles(after, store) - in_piles(town.economy, store):
                piled[store] = piled.get(store, 0) + more
        town = replace(town, economy=after)
    loop.economy = town.economy
    loop.now()
    return replace(_step(loop, before, facts, changed=tuple(names), moved=moved, piled=piled), sets=tuple(sets))


def held(economy: Economy, catalogue: Catalogue, facts: Facts, store: StoreId) -> Held:
    """What is there, and the room a gift can fill: the store's and what the open builds' piles still want."""
    return held_in(Loop(economy, catalogue, facts).now().town, store)


def price(economy: Economy, catalogue: Catalogue, facts: Facts, cost: tuple[Effect, ...]) -> Mapping[StoreId, int]:
    """What `apply` would take from each store for all of a cost, in engine units, if there is enough. Hours come to nothing here."""
    return price_of(Loop(economy, catalogue, facts).now().town, cost)


def town(economy: Economy, catalogue: Catalogue, facts: Facts) -> Town:
    """As it is now, to ask economy/cards.py and economy/hands about."""
    return Loop(economy, catalogue, facts).now().town


def day_bar(economy: Economy, catalogue: Catalogue, facts: Facts, who: PersonId) -> DayBar | None:
    """How somebody's day is spent now (EN53). None for somebody who has none to spend."""
    at = Loop(economy, catalogue, facts).now()
    return bar_of(at.town, at.workers, at.table, who)


def users(economy: Economy, catalogue: Catalogue, facts: Facts, store: StoreId) -> frozenset[ConsumerId]:
    """Everything that draws on it now, by the name that a split of it uses."""
    lines = Loop(economy, catalogue, facts).now().table.lines
    return frozenset(ConsumerId(line.source) for line in lines if line.store == store and line.want < 0)


def measure(economy: Economy, catalogue: Catalogue, facts: Facts) -> Mapping[StateId, Value]:
    """Every state the game counts for itself (EN13, EN82), but for those a later item owes (measures.OWED)."""
    loop = Loop(economy, catalogue, facts)
    loop.now()
    return dict(loop.live.counts)


def odds(economy: Economy, catalogue: Catalogue, facts: Facts, card: CardId, party: tuple[PersonId, ...]) -> Odds:
    """Pure in its arguments, so a party nobody has sent can be asked about."""
    there, asked = town(economy, catalogue, facts), catalogue.cards[card]
    return odds_now(there, asked, party, set_now(asked, there.facts))


@dataclass(frozen=True)
class Landing:
    """When one card's next stage lands. `at` is None past the horizon, unless the look was asked for by its pace (SC40)."""

    card: CardId
    at: int | None
    short_of: StoreId | None
    """The store that its next stage waits for longest. None: it waits for none."""


@dataclass(frozen=True)
class Forecast:
    until: int
    """How far it looked, which can be short of what was asked. What isn't in it doesn't happen before this."""
    landings: tuple[Landing, ...]
    """For every job on screen that isn't finished."""
    rates: Mapping[StoreId, Fraction]
    """Items an hour as it begins. One that nothing moves isn't in it."""
    fills: Mapping[StoreId, int]
    """When a store that has room is first full."""
    empties: Mapping[StoreId, int]
    """When a store that holds something is first out."""
    levels: Mapping[SkillId, int]
    """When a skill's next level comes: as the look saw it, or by its pace. One that gained nothing has none, and without the pace
    (SC40) there are none at all."""


type Stop = Callable[[], bool]
"""Asked between instants. True ends the work there, and the answer says how far it got."""
