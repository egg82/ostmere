"""What one call is asked (writer/brief.py): the lens and pool items are seeded by the save, the kind and the job's draw,
so the same three give the same brief; a pool's bag gives every item once before any repeats and never one twice in a
row; a round of the lens bag gives each lens exactly its weight; the facts go caller first, then one per pool."""
from collections import Counter

import pytest

from ashfall_app.writer.brief import BadFacts, assemble
from ashfall_app.writer.interface import Brief, Job
from tests.kills import kills
from tests.writer.fixture_kinds import ARRIVAL, QUEST, WHO, job

ROUND = sum(lens.weight for lens in ARRIVAL.lenses)


def brief(save: str = "a", draw: int = 0) -> Brief:
    return assemble(ARRIVAL, job(save, draw))


def drawn(save: str, pool: str, draws: range) -> list[str]:
    return [dict(brief(save, d).facts)[pool]["thing" if pool == "carried" else "what"] for d in draws]


@kills(1, 3)
def test_the_same_save_kind_and_draw_give_the_same_brief_and_draws_differ():
    assert [brief("a", d) for d in range(30)] == [brief("a", d) for d in range(30)]
    assert len({brief("a", d).lens.id for d in range(ROUND)}) == len(ARRIVAL.lenses)
    assert len(set(drawn("a", "carried", range(7)))) == 7


@kills(4)
def test_another_save_draws_in_another_order():
    assert drawn("a", "carried", range(7)) != drawn("b", "carried", range(7))
    assert [brief("a", d).lens.id for d in range(ROUND)] != [brief("b", d).lens.id for d in range(ROUND)]


@kills(3)
@pytest.mark.parametrize("pool,size", [("carried", 7), ("lure", 3)])
def test_a_pool_bag_gives_every_item_once_before_any_repeats_and_never_one_twice_in_a_row(pool: str, size: int):
    for save in ("a", "b", "c", "d"):
        seq = drawn(save, pool, range(size * 6))
        for r in range(6):
            assert len(set(seq[r * size:(r + 1) * size])) == size, f"save {save} round {r} repeated before emptying"
        assert all(x != y for x, y in zip(seq, seq[1:])), f"save {save}: an item twice in a row"


@kills(1, 2)
def test_each_round_of_the_lens_bag_gives_every_lens_exactly_its_weight():
    weights = {lens.id: lens.weight for lens in ARRIVAL.lenses}
    for save in ("a", "b", "c"):
        for r in range(5):
            got = Counter(brief(save, d).lens.id for d in range(r * ROUND, (r + 1) * ROUND))
            assert got == weights, f"save {save} round {r}"


def test_the_facts_go_caller_first_then_one_drawn_from_each_pool_in_the_kinds_order():
    b = brief()
    assert [name for name, _ in b.facts] == ["who", "carried", "lure"]
    assert b.facts[0] == ("who", WHO)
    assert dict(b.facts)["carried"] in ARRIVAL.pools["carried"] and dict(b.facts)["lure"] in ARRIVAL.pools["lure"]


def test_a_kind_with_no_pools_and_one_lens_still_assembles():
    b = assemble(QUEST, job(kind=QUEST.name, draw=5))
    assert b.lens.id == "only" and b.facts == ()


@pytest.mark.parametrize("facts", [{}, {"who": WHO, "extra": {"a": "b"}}, {"who": {"drawn_by": "x"}}])
def test_facts_that_are_not_the_kinds_are_refused(facts: dict[str, dict[str, str]]):
    with pytest.raises(BadFacts):
        assemble(ARRIVAL, Job("a", ARRIVAL.name, "s", facts, 0))
