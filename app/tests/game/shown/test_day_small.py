"""The bar of the player's day (SC42) and the name of a mix the game made (rulings 394 and 395), each on one small save."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import CardTarget, Do, Effect, On, Per, PersonTarget
from ashfall_app.design.ids import PLAYER, EffectId
from ashfall_app.economy.state import CardShare, CardState, Day, Mix, Part
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.economy.small import line, rate
from tests.story import small
from tests.game.shown.test_view_small import begun, book

SHED, LATE = CardId("shed"), CardId("late")


def claim(name: str, percent: Fraction | int, within: CardId | None = None) -> Effect:
    asks = rate(name, On.SHARE, "x", percent, Per.DAY, Do.TAKE, within=(CardTarget(within),) if within else (), unit="percent")
    return replace(asks, reaches=(PersonTarget(PLAYER),))


def claiming(*claims: Effect) -> Catalogue:
    made = book()
    return replace(made, effects={**made.effects, **{EffectId(c.id): c for c in claims}})


def having(made: Catalogue, *mixes: tuple[Part, ...], names: tuple[str, ...] = ("",)) -> Save:
    save = begun(made)
    rows = tuple(Mix(MixId(f"m{n}"), name, parts) for n, (name, parts) in enumerate(zip(names, mixes, strict=True)))
    return replace(save, economy=replace(save.economy, mixes=rows))


def test_claims_over_the_day_are_all_on_the_bar_and_the_last_fails():
    made = claiming(claim("a", 60, SHED), claim("b", 25), claim("c", 30))
    got = view(begun(made), made).day
    assert [(c.source, c.share_bp, c.fails) for c in got.claims] == [("a", 6000, False), ("b", 2500, False), ("c", 3000, True)]


def test_claims_that_come_to_the_whole_are_the_whole_on_the_bar():
    made = claiming(*(claim(n, Fraction(100, 3)) for n in "abc"))
    got = view(begun(made), made).day
    assert sum(c.share_bp for c in got.claims) == 10_000 and not any(c.fails for c in got.claims)


DONE, WALK = CardId("shed"), CardId("walk")


def idling(*effects: Effect, over: tuple[CardId, ...], shares: tuple[tuple[CardId, int], ...]) -> tuple[int, list[str]]:
    """What the wire's bar says of a running mix, with the jobs in `over` done."""
    made = claiming(*effects, rate("cap_wood", On.CAP, "wood", 100_000, Per.STANDING))
    jobs = {c: replace(small.card(c), stages=1) if c in over else line(c, {"wood": 1}) for c in (DONE, WALK)}
    made = replace(made, cards={**made.cards, **jobs})
    save = having(made, tuple(CardShare(c, n) for c, n in shares))
    economy = replace(save.economy, cards={**save.economy.cards, **{c: CardState(stage=1) for c in over}}, days={PLAYER: Day(MixId("m0"))})
    bar = wire_view(view(replace(save, economy=economy), made)).bar
    return bar.idle, bar.empty


@pytest.mark.parametrize(("over", "shares", "said"), [
    ((DONE,), ((DONE, 10_000),), (10_000, ["shed"])),
    ((DONE,), ((DONE, 6000), (WALK, 4000)), (0, list[str]())),
    ((), ((DONE, 6000), (WALK, 4000)), (0, list[str]())),
    ((), ((DONE, 5000), (WALK, 4000)), (1000, list[str]())),
    ((DONE, WALK), ((DONE, 5000), (WALK, 4000)), (10_000, ["shed", "walk"])),
])
def test_a_part_of_the_mix_that_nothing_can_take_is_empty(over: tuple[CardId, ...], shares: tuple[tuple[CardId, int], ...], said: tuple[int, list[str]]):
    """SC43: a done job whose share another takes is not empty, and what the mix itself leaves is no job's."""
    assert idling(over=over, shares=shares) == said


def test_what_a_claim_takes_is_not_idle():
    assert idling(claim("a", 20), over=(DONE,), shares=((DONE, 10_000),)) == (8000, ["shed"])
    assert idling(claim("a", 20), over=(), shares=((DONE, 6000), (WALK, 4000))) == (0, [])
    assert idling(claim("a", 60, DONE), over=(), shares=((DONE, 6000), (WALK, 3000))) == (1000, []), "the claim has all of its card's share"
