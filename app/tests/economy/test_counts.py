"""EN13 and EN82: what the game counts for itself, just under and just over."""
from collections.abc import Mapping

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.effects import On
from ashfall_app.economy.measures import FOOD
from tests.economy.small import DAY, HOUR, OPEN, begun, counted, question, rate, small, there, went
from tests.economy.test_split_spans import FACTS
from tests.economy.towns import holding

ASKED = tuple(question(f"q{n}") for n in range(6))
WAYS = ("plays_no", "plays_left", "tally_mixed")


def ways(given: str, facts: Mapping[Name, Value] = OPEN) -> set[str]:
    """Which ways of answering hold, with one letter for each answer: y, n, or l for left."""
    words = {"y": "yes", "n": "no", "l": "left"}
    answers: dict[Name, Value] = {(Fact.STATE, f"q{n}"): words[letter] for n, letter in enumerate(given)}
    loop = begun(holding(), small(questions=(*ASKED, question("later", "two")), counts=WAYS), {**facts, **answers})
    return {way for way in WAYS if counted(loop, way)}


def test_a_way_of_answering_is_over_half_of_at_least_four() -> None:
    assert ways("nnn") == set() and ways("nnnn") == {"plays_no"}
    assert ways("nnyy") == {"tally_mixed"} and ways("nnnyy") == {"plays_no"}
    assert ways("llyy") == {"tally_mixed"} and ways("lllyy") == {"plays_left"}


def test_only_answers_since_the_act_opened_count() -> None:
    second: dict[Name, Value] = {**OPEN, (Fact.OPENED, "two"): True, (Fact.STATE, "later"): "yes"}
    assert ways("nnnn", second) == set()


def test_the_real_answers_of_an_act_are_counted(made: Catalogue) -> None:
    acts = {s.id: s.act for s in made.stretches}
    refused = [(q.id, a.id) for q in made.questions.values() for a in q.answers if a.refuses and acts[q.stretch] == 1]
    one = {name: value for name, value in FACTS.items() if name[0] is Fact.OPENED}
    for many, says in ((3, False), (4, True)):
        given: dict[Name, Value] = {(Fact.STATE, q): a for q, a in dict(refused).items()}
        some = dict(list(given.items())[:many])
        assert len(some) == many and counted(begun(holding(), made, {**one, **some}), "plays_no") is says


def test_wood_is_lean_under_two_days_burn() -> None:
    made = small(rate("fire", On.NEED, "dry_wood", 1), counts=("wood_lean",))
    loop = begun(holding(dry_wood=49), made)
    assert loop.run(HOUR) is None and there(loop.economy, "dry_wood") == 48 and counted(loop, "wood_lean") is False
    assert loop.run(HOUR + 1) is None and counted(loop, "wood_lean") is True


@pytest.mark.parametrize(("stood", "says"), [(7 * DAY - 1, False), (7 * DAY, True)])
def test_a_store_is_full_for_a_week_after_seven_days(stood: int, says: bool) -> None:
    counts = ("chitin_full", "other_full", "store_week")
    loop = begun(holding(chitin=36, roots=36), small(counts=counts, stores=("chitin", "roots")))
    assert loop.run(stood) is None
    assert [counted(loop, name) for name in counts] == [says] * 3
    assert not counted(begun(holding(chitin=36, roots=35), small(counts=counts, stores=("chitin", "roots"))), "store_week")


def test_the_food_stores_are_four() -> None:
    assert {*FOOD} == {"meals", "roots", "meat", "smoked_strips"}
    made = small(counts=("stores_full",), stores=(*FOOD, "fat"))
    assert counted(begun(holding(meals=36, roots=36, meat=36, smoked_strips=36, fat=0), made), "stores_full") is True
    assert counted(begun(holding(meals=36, roots=36, meat=36, smoked_strips=35, fat=36), made), "stores_full") is False


def test_what_the_game_counts_wins_over_what_the_save_has() -> None:
    made = small(rate("falls", On.STORE, "pale_ash", 1), counts=("ash_forty", "ash_some"))
    loop = begun(holding(pale_ash=0), made, {**OPEN, (Fact.STATE, "ash_some"): True})
    assert counted(loop, "ash_some") is False
    assert loop.live.value((Fact.STATE, "ash_some")) is False
    assert counted(went(loop, 1), "ash_some") is True


def test_the_real_wood_is_lean_and_the_real_ash_is_counted(made: Catalogue) -> None:
    loop = begun(holding(dry_wood=36, pale_ash=0), made, {**FACTS, (Fact.STATE, "ash_some"): True})
    burn = -sum(x.want for x in loop.now().table.lines if x.store == "dry_wood" and x.want < 0)
    assert 48 * burn > 36
    assert (counted(loop, "wood_lean"), counted(loop, "ash_some"), counted(loop, "ash_forty")) == (True, False, False)
    held = begun(holding(dry_wood=int(48 * burn), pale_ash=40), made, FACTS)
    assert (counted(held, "wood_lean"), counted(held, "ash_some"), counted(held, "ash_forty")) == (False, True, True)
    assert held.run(HOUR) is None and counted(held, "wood_lean") is True
