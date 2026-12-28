"""A card that the crews take a stage each (EN103), where a rate says so many crews are fewer at work each day: a stage ends at the next
dawn, the crew whose it is does nothing until then, and no crew has two. So is a day that a rate takes from several crews at once
(SC72): the day that the card of its scene is done, to the next dawn.

A tally for each crew keeps when its stage ends. A stage that ended before those were kept has none."""
from collections.abc import Mapping
from dataclasses import replace

from ...design.cards import ByCrew, Card
from ...design.catalogue import Catalogue
from ...design.conditions import Atom, Condition, Fact, Join, Op
from ...design.effects import CardTarget, CrewTarget, Effect, On, Per, SceneTarget, StateTarget
from ...design.ids import CrewId, PersonId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId
from ..plan import NIGHTFALL
from ..settling.once import once
from ..stages import under_way
from ..state import CardState, Economy
from ..stores import Town, acts
from .on_crew import Crews

DAY = 2 * NIGHTFALL
_SHORT: Same[Mapping[CardId, Effect]] = Same()


def short(catalogue: Catalogue) -> Mapping[CardId, Effect]:
    """The rate on each card that leaves the town crews short each day."""
    return _SHORT.of(catalogue, lambda: {t.card: e for e in catalogue.effects.values() if e.per is Per.DAY and e.unit == "crews"
                                         for t in e.reaches if isinstance(t, CardTarget)})


def _done_in(when: Condition) -> tuple[CardId, ...]:
    """The cards that have to be done for `when` to hold."""
    if isinstance(when, Atom):
        return (CardId(when.name),) if when.fact is Fact.DONE else ()
    return tuple(card for part in when.parts for card in _done_in(part)) if isinstance(when, Join) and when.every else ()


_AT_ONCE: Same[tuple[tuple[Effect, CardId], ...]] = Same()


def at_once(catalogue: Catalogue) -> tuple[tuple[Effect, CardId], ...]:
    """The rates that take a day from crews all together, each with the card that its scene waits for."""
    return _AT_ONCE.of(catalogue, lambda: tuple(
        (e, card) for e in catalogue.effects.values()
        if e.on is On.TIME and e.per is Per.ONCE and e.unit == "days" and all(isinstance(t, CrewTarget) for t in e.within)
        and e.within for scene in e.reaches if isinstance(scene, SceneTarget) for card in _done_in(catalogue.beats[scene.beat].when)))


def _tally(card: CardId, crew: CrewId) -> str:
    return f"turn:{card}:{crew}"


def _order(town: Town, card: Card) -> tuple[CrewId, ...]:
    """The crews that the card's speed names, which stand in the order of its setting's values, the one the setting names last."""
    assert isinstance(card.doer, ByCrew) and isinstance(turns := card.doer.crew, StateTarget)
    made = town.plan.catalogue
    crews = next(tuple(t.crew for t in e.within if isinstance(t, CrewTarget)) for e in made.speeds if CardTarget(card.id) in e.reaches)
    state, values = town.economy.cards.get(card.id, CardState()), made.states[turns.state].values
    last = crews[values.index(str(state.settings.get(turns.state, made.states[turns.state].start)))]
    return (*(c for c in crews if c != last), last)


def had(town: Town, card: Card) -> Mapping[CrewId, int | None]:
    """The crews that have had their stage or are on it, each with when it ends: None where none was kept, which was the first of the
    order as the setting stands."""
    state, order = town.economy.cards.get(card.id, CardState()), _order(town, card)
    kept = {c: at for c in order if (at := town.economy.tallies.get(_tally(card.id, c))) is not None}
    older = state.stage + under_way(state) - len(kept)
    return {**dict.fromkeys([c for c in order if c not in kept][:max(0, older)]), **kept}


def begun(town: Town, card: Card, started: Economy) -> Economy:
    """`started`, with the stage that has just begun lasting until the next dawn, where it is a crew's day. `town`: as it was before."""
    rate = short(town.plan.catalogue).get(card.id)
    if rate is None or not acts(town, rate):
        return started
    gone = had(town, card)
    crew = next(c for c in _order(replace(town, economy=started), card) if c not in gone)
    ends = started.time + (started.dusk + NIGHTFALL - started.time - 1) % DAY + 1
    return replace(started, cards={**started.cards, card.id: replace(started.cards[card.id], ends=ends)},
                   tallies={**started.tallies, _tally(card.id, crew): ends})


@once
def resting(town: Town) -> frozenset[PersonId]:
    """Whoever has their crew's day off now."""
    out = set[PersonId]()
    for rate, card in at_once(town.plan.catalogue):
        if acts(town, rate) and town.facts.holds(Atom(Fact.DONE, card, Op.TRUE)) and not town.facts.holds(Atom(Fact.DAYS, card, Op.AT_LEAST, 1)):
            out |= {who for t in rate.within if isinstance(t, CrewTarget) for who in Crews(town).on.get(t.crew, ())}
    for name in short(town.plan.catalogue):
        state = town.economy.cards.get(name)
        if state is None or not under_way(state):
            continue
        for crew, ends in had(town, town.plan.catalogue.cards[name]).items():
            if ends is not None and ends == state.ends:
                out |= set(Crews(town).on.get(crew, ()))
    return frozenset(out)
