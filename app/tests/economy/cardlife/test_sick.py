"""EN121: each sick person can have fresh liver once."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import Do, Event, On, Per, PlaceTarget
from ashfall_app.design.ids import PersonId, PlaceId
from ashfall_app.economy.cardlife.sick import nobody_left
from ashfall_app.economy.cards import is_open
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import Case as Sick
from ashfall_app.economy.state import Economy, Ill
from ashfall_app.economy.steps import apply
from ashfall_app.economy.cardlife.piles import wanting
from ashfall_app.engine.core.ids import CardId
from tests.economy.small import DAY, HOUR, OPEN, begun, card, rate, small, there
from tests.economy.towns import facts_of, holding

SOONER = replace(rate("sooner", On.TIME, "sick", 1, Per.EACH, Do.TAKE, unit="days"), reaches=(PlaceTarget(PlaceId("game:sick")),),
                 each=(Event("game:case"),))
LIVER: Card = replace(card("liver", {"pelts": 1}), stages=None, work_hh=(Case(ALWAYS, Fraction(1)),), pays=((SOONER, ALWAYS),))
MADE = small(SOONER, cards=(LIVER,))


def ill(name: str, days: Fraction | int) -> Sick:
    return Sick(Ill.GUMS, PersonId(name), int(days * DAY))


def with_ill(*cases: Sick) -> Economy:
    return replace(holding(pelts=9), cases=cases)


def eaten(economy: Economy, made: Catalogue = MADE) -> Economy | None:
    """One press: the next liver, and what it pays. None when there is no card to press."""
    loop = begun(economy, made, hands={"liver": 1})
    if loop.run(economy.time + 2 * HOUR) is None:
        return None
    return apply(loop.economy, made, facts_of(made, OPEN), (SOONER,)).economy


def days(economy: Economy) -> Mapping[str, Fraction]:
    return {str(c.person): Fraction(c.ends, DAY) for c in economy.cases}


def shows(loop: Loop) -> bool:
    return is_open(loop.now().town, LIVER)


def test_whoever_has_the_longest_left_first_and_each_once() -> None:
    first = eaten(with_ill(ill("a", 3), ill("b", 9), ill("c", 6)))
    assert first and days(first) == {"a": 3, "b": 8, "c": 6}
    second = eaten(first)
    assert second and days(second) == {"a": 3, "b": 8, "c": 5}, "b still has the longest left, and has had it"
    third = eaten(second)
    assert third and days(third) == {"a": 2, "b": 8, "c": 5}
    assert there(third, "pelts") == 6


def test_one_more_press_than_there_are_sick() -> None:
    town: Economy | None = with_ill(ill("a", 3), ill("b", 9))
    for _ in range(2):
        assert town
        town = eaten(town)
    assert town and eaten(town) is None
    assert there(town, "pelts") == 7 and not shows(begun(town, MADE))
    assert not wanting(begun(town, MADE).now().town), "nor does it hold a pelt back"
    new = replace(town, cases=(*town.cases, ill("c", 5)))
    assert shows(begun(new, MADE))
    after = eaten(new)
    assert after and days(after) == {"a": 2, "b": 8, "c": 4} and eaten(after) is None


def test_a_day_sooner_never_leaves_less_than_one() -> None:
    town = eaten(with_ill(ill("a", Fraction(3, 2))))
    assert town and town.cases[0].ends == HOUR + DAY
    nearly = eaten(with_ill(ill("a", Fraction(1, 2))))
    assert nearly and nearly.cases[0].ends == DAY // 2, "and nobody is made ill for longer"


def test_nobody_ill_and_no_card() -> None:
    assert eaten(with_ill()) is None and not shows(begun(with_ill(), MADE))


def test_the_card_goes_as_the_last_who_could_have_it_is_well() -> None:
    town = with_ill(ill("a", Fraction(1, 48)))
    loop = begun(town, MADE, hands={"liver": 1})
    assert loop.run(DAY) is None and not shows(loop), "well after half an hour, before the liver was ready"
    cut = begun(town, MADE, hands={"liver": 1})
    for to in (900, 1700, 1801, 5000, DAY):
        cut.run(to)
    assert cut.economy == loop.economy
    late = begun(replace(loop.economy, cases=(ill("b", 5),)), MADE, hands={"liver": 1})
    done = late.run(2 * DAY)
    assert done and done.at == DAY + HOUR // 2, "what was begun is for the next"


def test_only_the_real_fresh_liver_is_closed_by_it(made: Catalogue) -> None:
    assert [c.id for c in made.cards.values() if nobody_left(holding(), c)] == ["fresh_liver"]
    real = replace(made.cards[CardId("fresh_liver")], when=ALWAYS)
    only = replace(made, cards={real.id: real}, effects={}, people={})
    loop = begun(with_ill(ill("a", 3)), only, hands={"fresh_liver": 1})
    assert loop.run(DAY) and there(loop.economy, "pelts") == 8
    paid = apply(loop.economy, only, facts_of(only, OPEN), tuple(e for e, _ in real.pays)).economy
    assert days(paid) == {"a": 2}
