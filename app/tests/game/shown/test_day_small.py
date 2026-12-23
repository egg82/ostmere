"""The bar of the player's day (SC42) and the name of a mix the game made (rulings 394 and 395), each on one small save."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import CardTarget, Do, Effect, On, Per, PersonTarget
from ashfall_app.design.ids import PLAYER, EffectId
from ashfall_app.economy.state import CardShare, Mix, MixShare, Part
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.economy.small import rate
from tests.game.shown.test_view_small import begun, book, word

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


def test_a_claim_has_the_name_of_its_card_on_screen_and_no_name_without_one():
    made = claiming(claim("a", 10, SHED), claim("b", 10), claim("c", 10, LATE))
    wire = wire_view(view(begun(made), made)).bar
    assert [(c.source, c.name) for c in wire.claims] == [("a", "name_shed"), ("b", None), ("c", None)], "late isn't on screen yet"


@pytest.mark.parametrize(("mixes", "names", "called"), [
    (((CardShare(SHED, 1700),),), ("",), "name_shed"),
    (((MixShare(MixId("m1"), 5000),), (CardShare(SHED, 5000),)), ("", "Days"), "name_shed"),
    (((),), ("",), "the idle"),
    (((CardShare(SHED, 1700),),), ("Mine",), "Mine"),
])
def test_a_mix_the_game_made_goes_by_its_first_card(mixes: tuple[tuple[Part, ...], ...], names: tuple[str, ...], called: str):
    made = book()
    made = replace(made, screens=(*made.screens, word("state", "idle")))
    assert wire_view(view(having(made, *mixes, names=names), made)).mixes[0].name == called
