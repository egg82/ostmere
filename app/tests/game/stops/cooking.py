"""Made-up towns whose player gathers and cooks by turns while away, and what an absence there leaves: quick, and with nothing reused."""
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Again, ByCrew, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import CardTarget, Do, Effect, On, Per, PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy import loop
from ashfall_app.economy.bill import paying
from ashfall_app.economy.settling.alike import Settled
from ashfall_app.economy.state import CardShare, Day, Mix, Rule
from ashfall_app.economy.stores import Town, put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game import api
from ashfall_app.game.save import Save, encode
from tests.economy.small import HOUR, card, line, rate, small

POT, DIG = CardId("pot"), CardId("dig")
SPAN = HOUR // 4


def pot(inputs: Mapping[str, int], name: str = "pot") -> Card:
    """Four seconds of all of the player's hands."""
    return replace(card(name, inputs), stretch=OPENING, doer=ByCrew(PersonTarget(PLAYER)), stages=None, again=Again.TAP,
                   work_hh=(Case(ALWAYS, Fraction(1, 900)),))


def each_pot(store: str, amount: int) -> Effect:
    return replace(rate(f"pot_{store}", On.STORE, store, amount, Per.EACH), each=(CardTarget(POT),))


ROOTS = line("dig", {"roots": 720})
CHOP = line("chop", {"wood": 60})
BROTH = (each_pot("broth", 7), rate("cap_broth", On.CAP, "broth", 9999, Per.STANDING, Do.SET))


def cooking(*effects: Effect, cooked: Card | None = None, dug: Card = ROOTS, stores: tuple[str, ...] = (), counts: tuple[str, ...] = ()) -> Catalogue:
    return small(*BROTH, *effects, cards=(cooked or pot({"roots": 3}), dug, CHOP), stores=("roots", "broth", "wood", *stores), counts=counts)


def mix(name: str, **parts: int) -> Mix:
    return Mix(MixId(name), name, tuple(CardShare(CardId(c), bp) for c, bp in parts.items()))


def begun(made: Catalogue, *rules: Rule, first_dawn: int = 20 * HOUR, **stores: int) -> Save:
    save = api.new_save(made, 1, first_dawn)
    town = save.economy
    held = {**town.stores, **{StoreId(s): put(units(n), town.time) for s, n in stores.items()}}
    both = mix("both", pot=5000, dig=5000)
    return replace(save, economy=replace(town, stores=held, mixes=(both, mix("chop", chop=10_000)), days={**town.days, PLAYER: Day(both.id, rules)}))


@dataclass(frozen=True)
class Away:
    save: Save
    """As both of them left it."""
    passed_over: tuple[int, ...]
    """The instants that were settled only where nothing was reused."""


def away(monkeypatch: pytest.MonkeyPatch, save: Save, made: Catalogue, seconds: int = SPAN) -> Away:
    """Fails unless the save and what finished are the same to the byte."""
    quick, looks = _gone(monkeypatch, save, made, seconds)
    with monkeypatch.context() as patch:
        patch.setattr(Settled, "like", _never)
        patch.setattr(loop, "unnoticed", _never)
        slow, every = _gone(patch, save, made, seconds)
    assert (encode(quick.save), quick.finished) == (encode(slow.save), slow.finished)
    return Away(slow.save, tuple(sorted((every - looks).elements())))


def around(gone: Away, at: int) -> bool:
    """Something was reused before that instant and after it."""
    return any(t < at for t in gone.passed_over) and any(t > at for t in gone.passed_over)


def _never(*_: object) -> None:
    return None


def _gone(monkeypatch: pytest.MonkeyPatch, save: Save, made: Catalogue, seconds: int) -> tuple[api.Advanced, Counter[int]]:
    looks, settle = Counter[int](), paying.settle

    def seen(town: Town) -> paying.Billed:
        looks[town.economy.time] += 1
        return settle(town)
    with monkeypatch.context() as patch:
        patch.setattr(paying, "settle", seen)
        return api.advance(save, made, save.economy.time + seconds), looks
