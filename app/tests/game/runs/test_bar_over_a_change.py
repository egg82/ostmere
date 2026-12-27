"""The bar of a worked build over a change of pace (SC23): `done_ms` never jumps, and what the page reckons from the fields is what
the engine has worked by then."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Fact
from ashfall_app.design.effects import Do, On, Per, PersonTarget
from ashfall_app.design.ids import EffectId, PersonId, StateId
from ashfall_app.design.opening.needs import Need, NeedSlows
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import advance, view
from ashfall_app.game.save import Save
from ashfall_app.game.views.choices import Progress
from tests.economy.small import rate
from tests.game.runs.test_bar_of_a_build import ZED, books, worked
from tests.game.shown.test_view_small import SHED, word

COLD, WARMTH = StateId("cold"), StoreId("warmth")
TURNS_WITHIN = 30
"""Seconds. Warmth starts at ten and loses one a second: cold has set in well inside these."""
AWAY = 30 * 20


def chilly(catalogue: Catalogue, slows: bool, leaves: tuple[str, ...]) -> Catalogue:
    """With a warmth that runs out. Once it is cold the player's hands slow, if `slows`, and claims take the whole day of `leaves`."""
    cold = Atom(Fact.STATE, "cold")
    claims = {EffectId(f"off_{who}"): replace(rate(f"off_{who}", On.SHARE, "x", 100, Per.DAY, Do.TAKE, cold, unit="percent"),
                                              reaches=(PersonTarget(PersonId(who)),)) for who in leaves}
    drains = (rate("chill", On.NEED, "warmth", 3600), rate("cap_warmth", On.CAP, "warmth", 100, Per.STANDING, Do.SET))
    state = StateDef(COLD, StateKind.FLAG, (), None, None, measured=True,
                     level=Level(Measures.NEED, "warmth", True, Fraction(3), Fraction(5)))
    return replace(catalogue, states={**catalogue.states, COLD: state}, stores=catalogue.stores | {WARMTH},
                   needs=(Need(WARMTH, None, NeedSlows(COLD, ALWAYS, Fraction(4, 5) if slows else Fraction(1))),),
                   effects={**catalogue.effects, **claims, **{e.id: e for e in drains}},
                   screens=(*catalogue.screens, word("state", "cold"), word("item", "warmth")))


def shed_of(crew: bool, slows: bool, leaves: tuple[str, ...], shares: tuple[str, ...]) -> tuple[Catalogue, Save]:
    made = books("player")
    if crew:
        made = replace(made, cards={**made.cards, SHED: replace(made.cards[SHED], doer=ByCrew(None))})
    catalogue = chilly(made, slows, leaves)
    save = worked(catalogue, {who: 10_000 for who in shares})
    stores = {**save.economy.stores, WARMTH: put(units(10), save.economy.time)}
    return catalogue, replace(save, economy=replace(save.economy, stores=stores))


CHANGES = {
    "cold_slows_the_player": (shed_of(False, True, (), ("player",)), (1000, 800)),
    "one_of_four_leaves": (shed_of(True, False, (ZED,), ("player", "ann", "bob", ZED)), (4000, 3000)),
    "the_only_worker_leaves": (shed_of(False, False, ("player",), ("player",)), (1000, 0)),
}


def engine_done(save: Save) -> int:
    """Thousandths of a hand-second that the economy has worked on the shed."""
    work = save.economy.cards[SHED].work
    assert work is not None
    return work.start_value


def shown(catalogue: Catalogue, save: Save) -> Progress:
    [card] = [c for c in view(save, catalogue).cards if c.card == SHED]
    assert card.progress is not None
    return card.progress


def reckoned(bar: Progress, at: int) -> int:
    """As the page does it (client/src/reset/work/facts.ts)."""
    return min(bar.whole_ms, bar.done_ms + bar.gain_ms * (at - bar.since))


@pytest.mark.parametrize("change", CHANGES)
def test_the_bar_never_jumps_as_the_pace_changes(change: str) -> None:
    (catalogue, save), rates = CHANGES[change]
    before = shown(catalogue, save)
    seen = [before.gain_ms]
    for _ in range(TURNS_WITHIN):
        later = advance(save, catalogue, save.economy.time + 1).save
        after = shown(catalogue, later)
        assert reckoned(before, later.economy.time) == engine_done(later) == after.done_ms
        save, before = later, after
        if after.gain_ms != seen[-1]:
            seen.append(after.gain_ms)

    assert tuple(seen) == rates
    far = advance(save, catalogue, save.economy.time + AWAY).save
    assert reckoned(before, far.economy.time) == engine_done(far)


@pytest.mark.parametrize("change", CHANGES)
def test_one_long_absence_over_the_change_is_thirty_short_ones(change: str) -> None:
    (catalogue, save), (_, last) = CHANGES[change]
    start = save.economy.time
    short = save
    for n in range(1, 31):
        short = advance(short, catalogue, start + n * AWAY // 30).save

    long = advance(save, catalogue, start + AWAY).save

    assert shown(catalogue, long) == shown(catalogue, short)
    assert engine_done(long) == engine_done(short) == shown(catalogue, long).done_ms
    assert shown(catalogue, long).gain_ms == last
