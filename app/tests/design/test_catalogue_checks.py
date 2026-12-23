"""The static checks over the real sheets, and each seen to report a planted fault."""
import json
from collections.abc import Callable, Iterable
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest
from test_compile_sheets import compiled

from ashfall_app.design.cards import SetTo
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile import checks, checks_names
from ashfall_app.design.compile.source import both
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import SceneTarget
from ashfall_app.design.ids import BeatId, StateId
from ashfall_app.design.parse import parse
from ashfall_app.engine.core.ids import CardId

pytestmark = pytest.mark.usefixtures("sheets_compiled")

ALL: tuple[Callable[[Catalogue], Iterable[str]], ...] = (
    checks_names.names, checks_names.given, checks_names.reached, checks.ruled, checks.whole, checks.worded)


@pytest.mark.parametrize("check", ALL, ids=lambda c: c.__name__)
def test_the_real_sheets_pass(check: Callable[[Catalogue], Iterable[str]]) -> None:
    found = list(check(compiled()[0]))
    assert not found, "\n".join(found)


def with_card(name: str, **changes: Any) -> Catalogue:
    made = compiled()[0]
    card: Any = made.cards[CardId(name)]
    return replace(made, cards={card.id: replace(card, **changes)})


def found(check: Callable[[Catalogue], Iterable[str]], made: Catalogue, about: str) -> list[str]:
    return [p.split(": ", 1)[1] for p in check(made) if p.split(": ")[0].endswith(about)]


@pytest.mark.parametrize(("when", "problem"), [
    ("seen:no_such", "reads seen:no_such, which isn't there"), ("seen:strain_round", "reads seen:strain_round, which a later stretch has"),
    ("season=summer", "reads season=summer, which it never is"), ("sent:hearth=nobody_here", "reads hearth=nobody_here, who is nobody")])
def test_a_name_that_is_not_there_yet(when: str, problem: str) -> None:
    assert problem in found(checks_names.names, with_card("hearth", when=parse(when)), "/hearth")


def test_a_later_stretch_may_close_a_card_and_the_card_may_not_say_so_itself() -> None:
    made = replace(compiled()[0], lines={}, effects={}, screens=())
    close, at = next((c, s) for s in made.stretches for c in s.closes if c.cards)
    card = made.cards[close.cards[0]]
    bar = checks_names.Not(close.when)
    assert not found(checks_names.names, made, f"/{card.id}")
    twice = replace(made, cards={**made.cards, card.id: replace(card, when=both(card.when, bar))})
    later = [a for a in checks_names.atoms(close.when) if made.stretches[at.order]]
    assert later and found(checks_names.names, twice, f"/{card.id}")


def test_a_set_of_what_is_not_declared() -> None:
    made = compiled()[0]
    beat = next(iter(made.beats.values()))
    for sets, problem in (({StateId("no_such"): SetTo(True)}, "sets no_such, which isn't declared"),
                          ({StateId("season"): SetTo("summer")}, "sets season=summer, which isn't declared")):
        assert problem in found(checks_names.given, replace(made, beats={beat.id: replace(beat, sets=sets)}), f"/{beat.id}")


def test_an_effect_on_what_is_not_there() -> None:
    made = compiled()[0]
    effect = next(iter(made.effects.values()))
    bad = replace(effect, each=(SceneTarget(BeatId("i-1/K1")),))
    assert found(checks_names.reached, replace(made, effects={effect.id: bad}), effect.id)


def test_a_ruled_count_with_no_state() -> None:
    made = compiled()[0]
    left = {i: s for i, s in made.states.items() if i != "game:mark"}
    assert list(checks.ruled(replace(made, states=left))) == ["iv-1 gap 49: the game keeps game:mark, and no state is there for it"]


def test_parts_of_a_store_that_come_to_no_whole() -> None:
    by_stage = (Case(parse("stage:hearth>=1"), {"stones": Fraction(1, 2)}), Case(ALWAYS, {"stones": Fraction(3, 2)}))
    assert not list(checks.whole(with_card("hearth", stages=2, inputs=by_stage)))
    assert found(checks.whole, with_card("hearth", stages=3, inputs=by_stage), "/hearth") == ["its stages take 5/2 stones in all"]


def test_a_released_id_stays_or_is_reserved() -> None:
    text = "\n".join(json.dumps(r) for r in (
        {"id": "card/hearth"}, {"id": "card/taken_out"}, {"id": "card/taken_out_well", "gone": True}, {"id": "state/season", "gone": True}))
    assert list(checks.kept(compiled()[0], checks.read_released(text))) == [
        "card/taken_out: a release had it, and it is neither here nor reserved", "state/season: reserved, and used again"]


def test_a_value_with_no_words() -> None:
    made = compiled()[0]
    left = tuple(s for s in made.screens if s.id not in ("value:feed=all", "value:city_first=true"))
    problems = "\n".join(checks.worded(replace(made, screens=left)))
    assert "no words for feed_post=all" in problems and "no words for city_first=True" in problems
