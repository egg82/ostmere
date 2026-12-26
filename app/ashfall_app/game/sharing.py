"""A job that the player's running mix has no share of takes one and starts (765). It is made of what saves a mix, what runs one
and what starts a job, each refusing as it does alone, and nothing is kept unless all of it is done."""
from collections.abc import Callable
from dataclasses import replace

from ..design.cards import ByParty, Card
from ..design.catalogue import Catalogue
from ..design.evaluate import first
from ..design.ids import OPENING, PLAYER
from ..economy.cards import asks, is_open, state_of
from ..economy.hands.mixes import has_share, runs
from ..economy.hands.people import anothers, jobs_of_crews
from ..economy.limits.floors import spare
from ..economy.stages import between, mixable, own_days, taps, under_way
from ..economy.state import CardShare, CardState, Day
from ..economy.stores import Town
from ..engine.core.ids import StoreId
from .actions import Action, Refusal, RunMix, SaveMix, Send, StartShare, Why
from .answers import Given
from .joint import facts_of
from .known import Seam
from .save import Save

type Do = Callable[[Save, Catalogue, Action, Seam], Given | Refusal]


def asks_share(town: Town, card: Card) -> bool:
    """A job after the opening that the player's running mix would work and has no share of (765): begun already, waiting for a
    tap, or tapped while short of a store and not begun. Not one whose people are picked, a crew's, one with no work in it or a line."""
    picked = isinstance(card.doer, ByParty) and not card.at_share
    if card.stretch == OPENING or picked or card.standing is not None or own_days(card, town.facts) or not first(card.work_hh, town.facts.holds):
        return False
    state = state_of(town.economy, card.id)
    if not mixable(state, card) or has_share(town, PLAYER, card.id):
        return False
    if card.id in anothers(town) or any(card.id in jobs for jobs in jobs_of_crews(town)[0].values()):
        return False
    return under_way(state) or taps(card, town.facts) and between(state, card) and is_open(town, card)


def tapped_short(state: CardState) -> bool:
    """Tapped and not begun: it starts by itself once the stores can pay, so a share asks nothing of them now."""
    return state.tapped and not under_way(state)


def short_of(town: Town, card: Card) -> tuple[tuple[StoreId, int], ...]:
    """What a job that isn't begun still asks of each store that can't give it now. None for one that is tapped."""
    state = state_of(town.economy, card.id)
    if under_way(state) or state.tapped:
        return ()
    rest = ((store, n - state.pile.get(store, 0)) for store, n in asks(town, card, None).items())
    return tuple((store, n) for store, n in rest if n > spare(town, store))


def started(save: Save, catalogue: Catalogue, action: StartShare, seam: Seam, do: Do) -> Given | Refusal:
    town = seam.town(save.economy, catalogue, facts_of(save, catalogue, seam))
    card = catalogue.cards.get(action.card)
    running = runs(town, PLAYER).mix or save.economy.days.get(PLAYER, Day(None)).active
    if card is None or not asks_share(town, card) or running not in (None, action.mix):
        return Refusal(Why.GONE)
    if not any(isinstance(p, CardShare) and p.card == card.id for p in action.parts):
        return Refusal(Why.BAD_SHAPE)
    if short := short_of(town, card):
        return Refusal(Why.SHORT, short=short)
    steps: list[Action] = [SaveMix(action.mix, action.parts)]
    if running is None:
        steps.append(RunMix(PLAYER, action.mix))
    state = state_of(save.economy, card.id)
    if not under_way(state) and not state.tapped:
        steps.append(Send(card.id, ()))
    given = Given(save, ())
    for step in steps:
        got = do(given.save, catalogue, step, seam)
        if isinstance(got, Refusal):
            return got
        given = replace(got, lines=(*given.lines, *got.lines))
    return given
