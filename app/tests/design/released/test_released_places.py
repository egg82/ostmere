"""EN77, "Changing a released stretch": what a save knows by its place in a list keeps that place, and a card its stages."""
from collections.abc import Callable, Sequence
from dataclasses import replace
from fractions import Fraction

import pytest
from tests.design.design_sheets import compiled

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile import released
from ashfall_app.design.conditions import Atom, Fact
from ashfall_app.design.effects import Effect
from ashfall_app.design.ids import EffectId, StretchId

pytestmark = pytest.mark.usefixtures("made")

type Paid = Sequence[tuple[Effect, int | None]]


def _held(made: Catalogue) -> dict[str, released.Row]:
    return released.read_released(released.added("", made, StretchId("after-the-ending")))


@pytest.fixture(scope="module")
def whole(made: Catalogue) -> dict[str, released.Row]:
    """The list of a release of everything, which several cases are held to: one walk for them all."""
    return _held(made)


def _paying() -> tuple[Catalogue, str, list[tuple[Effect, int | None]]]:
    """A card with two `pays` that nothing but what they are tells apart."""
    made = compiled()
    for card in made.cards.values():
        if len(card.pays) == 2 and card.pays[0][0].of != card.pays[1][0].of:
            return made, card.id, list(card.pays)
    raise AssertionError("no card pays two things")


def _paid(made: Catalogue, ident: str, pays: Paid) -> Catalogue:
    """The card with these `pays`, numbered as the compile numbers them."""
    card = next(c for c in made.cards.values() if c.id == ident)
    at = f"{card.stretch}/{card.id}/pays/"
    renumbered = tuple((replace(e, id=EffectId(f"{at}{n}")), stage) for n, (e, stage) in enumerate(pays))
    effects = {k: v for k, v in made.effects.items() if not k.startswith(at)} | {e.id: e for e, _ in renumbered}
    return replace(made, cards={**made.cards, card.id: replace(card, pays=renumbered)}, effects=effects)


def _between(pays: Paid) -> Paid:
    return [pays[1], *pays]


def _taken_out(pays: Paid) -> Paid:
    return pays[1:]


def _swapped(pays: Paid) -> Paid:
    return [pays[1], pays[0]]


def _paid_earlier(pays: Paid) -> Paid:
    return [(pays[0][0], 1 if pays[0][1] != 1 else 2), pays[1]]


@pytest.mark.parametrize("move", [_between, _taken_out, _swapped, _paid_earlier], ids=lambda f: f.__name__)
def test_a_released_pay_keeps_its_place(move: Callable[[Paid], Paid], whole: dict[str, released.Row]) -> None:
    made, card, pays = _paying()
    assert any(f"/{card}/pays/" in p for p in released.kept(_paid(made, card, move(pays)), whole))


def test_a_pay_at_the_end_and_another_amount_pass_and_the_file_holds_no_amount(whole: dict[str, released.Row]) -> None:
    made, card, pays = _paying()
    more = [(replace(e, amount=Fraction(977)), stage) for e, stage in pays]
    assert not list(released.kept(_paid(made, card, [*more, pays[0]]), whole))
    assert released.added("", _paid(made, card, more), StretchId("i-0")) == released.added("", made, StretchId("i-0"))


def test_of_two_entries_that_are_alike_the_condition_tells_which_is_which() -> None:
    made, card, pays = _paying()
    first, stage = pays[0]
    other = replace(first, when=Atom(Fact.DONE, card))
    both = _paid(made, card, [(first, stage), (other, stage)])
    assert not list(released.kept(both, _held(both)))
    assert len(list(released.kept(_paid(made, card, [(other, stage), (first, stage)]), _held(both)))) == 2


def test_an_answers_costs_keep_their_places(whole: dict[str, released.Row]) -> None:
    made = compiled()
    two = next(cost.value for q in made.questions.values() for a in q.answers for cost in a.cost
               if len(cost.value) == 2 and cost.value[0].of != cost.value[1].of)
    a, b = two
    swapped = replace(made, effects={**made.effects, a.id: replace(b, id=a.id), b.id: replace(a, id=b.id)})
    found = list(released.kept(swapped, whole))
    assert [p.partition(":")[0] for p in found] == [f"effect/{a.id}", f"effect/{b.id}"]


@pytest.mark.parametrize("by", [1, -1])
def test_a_released_card_neither_gains_nor_loses_a_stage(by: int, whole: dict[str, released.Row]) -> None:
    made = compiled()
    card = next(c for c in made.cards.values() if c.stages and c.stages > 1)
    assert card.stages
    changed = replace(made, cards={**made.cards, card.id: replace(card, stages=card.stages + by)})
    assert list(released.kept(changed, whole)) == [
        f"card/{card.id}: released with {card.stages} stages, and has {card.stages + by}: a released card keeps its number"]
