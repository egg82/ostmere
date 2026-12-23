"""However the hands and the stores of a town feed back on each other there is an answer, and it is exact: one that isn't would stop
a load, and a store left a little over or under would start and stop its cards each second."""
import random
from collections import Counter
from collections.abc import Sequence
from fractions import Fraction

import pytest

from ashfall_app.design.ids import ConsumerId, PersonId
from ashfall_app.economy.settling import balance
from ashfall_app.economy.settling.balance import table
from ashfall_app.economy.settling.forms import Unsettled
from ashfall_app.economy.settling.most import Row, most
from ashfall_app.economy.shares import Amounts, Held, Table, Use, Worker
from ashfall_app.engine.core.ids import CardId, StoreId

type Wild = tuple[tuple[Use, ...], tuple[Worker, ...], dict[StoreId, Held]]


def wild(seed: int) -> Wild:
    """A town that no sheet would have: cards in rings, some at two empty stores and a full one."""
    rng = random.Random(seed)
    stores = [StoreId(f"s{n}") for n in range(rng.randint(2, 5))]
    uses = [_card(rng, f"c{n}", stores) for n in range(rng.randint(2, 7))]
    for n in range(rng.randint(0, 4)):
        flow = ((rng.choice(stores), Fraction(rng.randint(1, 8), rng.randint(1, 4))),)
        uses.append(Use(ConsumerId(f"r{n}"), flow) if rng.random() < 0.6 else Use(ConsumerId(f"r{n}"), (), flow))
    cards = [*(CardId(u.source) for u in uses if u.worked), CardId("build")]
    workers = tuple(Worker(((PersonId(f"p{n}"), Fraction(rng.randint(1, 4))),), tuple(_plan(rng, cards) for _ in range(rng.randint(1, 3))))
                    for n in range(rng.randint(1, 4)))
    stand = {store: rng.choice((Held(full=True), Held(full=True), Held(short=True), Held(short=True), Held())) for store in stores}
    return tuple(uses), workers, stand


def _card(rng: random.Random, name: str, stores: list[StoreId]) -> Use:
    mixed = rng.sample(stores, len(stores))
    made, taken = rng.randint(1, len(stores) - 1), rng.randint(0, 2)
    return Use(CardId(name), _some(rng, mixed[made:][:taken]), _some(rng, mixed[:min(made, 2)]), rng.random() < 0.75)


def _some(rng: random.Random, stores: list[StoreId]) -> Amounts:
    return tuple((store, Fraction(rng.randint(1, 6), rng.randint(1, 3))) for store in stores)


def _plan(rng: random.Random, cards: list[CardId]) -> dict[CardId, Fraction]:
    on = rng.sample(cards, rng.randint(1, len(cards)))
    return {card: Fraction(rng.randint(1, 3), 3 * rng.choice((len(on), len(on) + 1, 10))) for card in on}


def promised(town: Wild, found: Table) -> None:
    uses, workers, stand = town
    for store, how in stand.items():
        assert not how.short or found.rates.get(store, 0) >= 0
        assert not how.full or found.rates.get(store, 0) <= 0
    for worker in workers:
        assert all(sum(found.each[who].values()) <= able for who, able in worker.people)
    assert found.hands == {c: n for c, n in sum((Counter(on) for on in found.each.values()), Counter[CardId]()).items() if n}
    even = {store for store, how in stand.items() if how.short and found.rates.get(store, 0) == 0} | {s for s, how in stand.items() if how.full}
    for line in found.lines:
        if line.want < line.gets <= 0:
            assert even & {store for use in uses if use.source == line.source for store, _ in (*use.takes, *use.makes)}


@pytest.mark.parametrize("block", range(2))
def test_every_town_settles_exactly(block: int) -> None:
    for seed in range(80 * block, 80 * block + 80):
        promised(wild(seed), table(*wild(seed)))


def test_with_no_hands_handed_on_it_settles_too(monkeypatch: pytest.MonkeyPatch) -> None:
    """What is left where the search for the levels doesn't end, for every town and not only the few that need it."""
    def lost(*_: object) -> None:
        raise Unsettled

    monkeypatch.setattr(balance, "levels", lost)
    for seed in range(200):
        promised(wild(seed), table(*wild(seed)))


def test_some_town_does_need_that(monkeypatch: pytest.MonkeyPatch) -> None:
    """Or the first test here says nothing about it."""
    asked = list[int]()

    def counted(served: Sequence[int], rows: Sequence[Row]) -> tuple[Fraction, ...]:
        asked.append(len(rows))
        return most(served, rows)

    monkeypatch.setattr(balance, "most", counted)
    for seed in range(12):
        table(*wild(seed))
    assert len(asked) == 3
