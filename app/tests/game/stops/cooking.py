"""Made-up towns whose player gathers and cooks by turns while away, and what an absence there leaves: quick, and with nothing reused."""
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Again, ByCrew, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact
from ashfall_app.design.effects import CardTarget, Do, Effect, On, Per, PersonTarget, SkillTarget
from ashfall_app.design.ids import OPENING, PLAYER, EffectId, StateId
from ashfall_app.design.opening.needs import Need
from ashfall_app.design.parts.kept import Holder
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy import loop
from ashfall_app.economy.bill import paying
from ashfall_app.economy.settling.alike import Settled
from ashfall_app.economy.state import AmountMark, CardShare, CardState, Day, Mix, MixRule, OnStore, Rule
from ashfall_app.economy.stores import Town, put
from ashfall_app.engine.core.ids import CardId, MixId, SkillId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game import api
from ashfall_app.game.save import Save, encode
from tests.economy.small import DAY, HOUR, card, line, rate, small

POT, DIG = CardId("pot"), CardId("dig")
SPAN = HOUR // 4
STOPS = 400
COLD = StateId("cold")
FORAGING = SkillId("foraging")
type Made = tuple[Catalogue, Save]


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


def crossing_a_mark() -> Made:
    """The warmth falls through its mark at 402 s."""
    made = cooking(rate("chill", On.NEED, "warmth", 60), rate("cap_warmth", On.CAP, "warmth", 10, Per.STANDING, Do.SET),
                   rate("burn", On.STORE, "wood", -60, when=Atom(Fact.STATE, "cold")), stores=("warmth",))
    cold = StateDef(COLD, StateKind.FLAG, (), None, None, measured=True, level=Level(Measures.NEED, "warmth", True, Fraction(33, 10), Fraction(9)))
    made = replace(made, states={**made.states, COLD: cold}, needs=(Need(StoreId("warmth")),))
    return made, begun(made, warmth=10, wood=100)


def at_dusk() -> Made:
    """At 401 s."""
    made = cooking(rate("lamps", On.NEED, "lamp_nights", 12, Per.NIGHT), stores=("lamp_nights",))
    return made, begun(made, first_dawn=DAY // 2 + 401, lamp_nights=50)


def over_a_line() -> Made:
    over = OnStore(StoreId("broth"), True, AmountMark(units(100)), AmountMark(units(50)))
    made = cooking()
    return made, begun(made, MixRule(over, MixId("chop")))


def running_out() -> Made:
    made = cooking(cooked=pot({"roots": 3, "salt": 1}), stores=("salt",))
    return made, begun(made, salt=20)


def smoking(shared: bool) -> Made:
    """Meat and strips, each over its own store's room and on the move, with a cellar to share or none."""
    cellar = replace(rate("cellar", On.CAP, "meat", 48, Per.STANDING, Do.SET), held_in=Holder.CELLAR)
    caps = [rate(f"cap_{s}", On.CAP, s, n, Per.STANDING, Do.SET) for s in ("meat", "smoked_strips") for n in ([10] if shared else [90])]
    moves = rate("smoked", On.STORE, "smoked_strips", 20), rate("used", On.STORE, "meat", -20)
    made = cooking(*caps, *moves, *([cellar] if shared else []), stores=("meat", "smoked_strips"))
    return made, begun(made, meat=30, smoked_strips=20)


def learning() -> Made:
    lift = Effect(EffectId("top"), On.TOP, "foraging", Do.ADD, Fraction(3), Per.ONCE, None, (SkillTarget(FORAGING),), (), ALWAYS, sized_hh=Fraction(1, 2))
    made = cooking(lift, dug=replace(ROOTS, skill=(Case(ALWAYS, FORAGING),)))
    return made, begun(made)


def a_mix_that_stops() -> Made:
    """A short card is done at 400 s, and another job takes the digging's place: the rule's mix stops, and the day's own cooks on."""
    hang, better = replace(card("hang"), stretch=OPENING), line("dig_deep", {"roots": 720})
    assert ROOTS.standing
    dug = replace(ROOTS, standing=replace(ROOTS.standing, retired_by=Atom(Fact.DONE, "hang"), share_to=(Case(ALWAYS, better.id),)))
    made = cooking(dug=dug)
    made = replace(made, cards={**made.cards, hang.id: hang, better.id: better})
    save = begun(made, MixRule(OnStore(StoreId("wood"), False, AmountMark(units(100)), AmountMark(units(100))), MixId("both")))
    town = save.economy
    rest = Mix(MixId("rest"), "rest", (CardShare(POT, 5000), CardShare(better.id, 5000)))
    return made, replace(save, economy=replace(town, mixes=(*town.mixes, rest), cards={**town.cards, hang.id: CardState(ends=town.time + STOPS)},
                                               days={**town.days, PLAYER: replace(town.days[PLAYER], active=rest.id)}))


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
        patch.setattr(Settled, "like", misses)
        patch.setattr(loop, "unnoticed", _never)
        slow, every = _gone(patch, save, made, seconds)
    assert (encode(quick.save), quick.finished) == (encode(slow.save), slow.finished)
    return Away(slow.save, tuple(sorted((every - looks).elements())))


def around(gone: Away, at: int) -> bool:
    """Something was reused before that instant and after it."""
    return any(t < at for t in gone.passed_over) and any(t > at for t in gone.passed_over)


def misses(settled: Settled, *_: object) -> None:
    """As the real one does where nothing fits. A hit left standing would pass over what is due."""
    settled.hit = None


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
