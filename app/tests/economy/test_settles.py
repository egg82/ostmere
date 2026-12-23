"""However the hands and the stores of a town hang on each other there is one answer, and it is exact."""
import random
from collections import Counter
from collections.abc import Callable
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import Do, On, StoreTarget
from ashfall_app.design.ids import ConsumerId, PersonId
from ashfall_app.economy.loop import Asks, Loop, after, events
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.settling.balance import table
from ashfall_app.economy.shares import Amounts, Held, Table, Use, Worker
from ashfall_app.economy.state import Economy
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.small import DAY, OPEN, line, rate, small, through
from tests.economy.towns import facts_of, holding

type Wild = tuple[tuple[Use, ...], tuple[Worker, ...], dict[StoreId, Held], dict[CardId, Fraction]]
STORMS = (3, 19, 39)
"""Towns that did so before a store kept its cards to their parts until an hour's worth of it (loop.py, `_parted`)."""
FULL, SHORT = Held(full=True, eases=True), Held(short=True)


def wild(rng: random.Random) -> Wild:
    """A town that no sheet would have: cards in rings, some at two empty stores and a full one."""
    stores = [StoreId(f"s{n}") for n in range(rng.randint(2, 5))]
    uses = [_card(rng, f"c{n}", stores) for n in range(rng.randint(2, 7))]
    for n in range(rng.randint(0, 4)):
        flow = ((rng.choice(stores), Fraction(rng.randint(1, 8), rng.randint(1, 4))),)
        uses.append(Use(ConsumerId(f"r{n}"), flow) if rng.random() < 0.6 else Use(ConsumerId(f"r{n}"), (), flow))
    return _peopled(rng, uses, {store: rng.choice((FULL, FULL, SHORT, SHORT, Held(), _ranked(rng, uses))) for store in stores})


def _ranked(rng: random.Random, uses: list[Use]) -> Held:
    names = [str(use.source) for use in rng.sample(uses, len(uses))]
    return Held(short=True, first_out=tuple(names[:2]), fed_last=tuple(names[2:3]))


def _card(rng: random.Random, name: str, stores: list[StoreId]) -> Use:
    mixed = rng.sample(stores, len(stores))
    made, taken = rng.randint(1, len(stores) - 1), rng.randint(0, 2)
    return Use(CardId(name), _some(rng, mixed[made:][:taken]), _some(rng, mixed[:min(made, 2)]), rng.random() < 0.75)


def _some(rng: random.Random, stores: list[StoreId]) -> Amounts:
    return tuple((store, Fraction(rng.randint(1, 6), rng.randint(1, 3))) for store in stores)


def _peopled(rng: random.Random, uses: list[Use], stand: dict[StoreId, Held]) -> Wild:
    cards = [*(CardId(u.source) for u in uses if u.worked), CardId("build")]
    workers = tuple(Worker(((PersonId(f"p{n}"), Fraction(rng.randint(1, 4))),), tuple(_plan(rng, cards) for _ in range(rng.randint(1, 3))))
                    for n in range(rng.randint(1, 4)))
    return tuple(uses), workers, stand, {card: Fraction(rng.randint(1, 3)) for card in cards if rng.random() < 0.2}


def _plan(rng: random.Random, cards: list[CardId]) -> dict[CardId, Fraction]:
    on = rng.sample(cards, rng.randint(1, len(cards)))
    return {card: Fraction(rng.randint(1, 3), 3 * (len(on) + rng.choice((0, 1, 8)))) for card in on}


def real(rng: random.Random, made: Catalogue) -> Wild:
    """The cards and the rates of the sheets, each there or not, at stores that are anything."""
    plan = plan_of(made)
    uses = list[Use]()
    for card in rng.sample(plan.standing, len(plan.standing) // 2):
        assert (work := card.standing) is not None
        by = work.makes[0][1] if work.makes else Fraction(1)
        uses.append(Use(card.id, tuple((s, n * by) for s, n in work.takes), work.makes, not work.by_itself))
    rates = [(e, e.amount) for e in plan.even if e.op in (Do.ADD, Do.TAKE) and isinstance(e.amount, Fraction) and e.amount > 0]
    for effect, amount in rng.sample(rates, 20):
        flow = tuple((t.store, amount / 24) for t in effect.reaches if isinstance(t, StoreTarget))
        uses.append(Use(effect.id, (), flow) if effect.op is Do.ADD else Use(effect.id, flow))
    stores = sorted({s for use in uses for s, _ in (*use.takes, *use.makes)})
    return _peopled(rng, uses, {store: rng.choice((FULL, SHORT, SHORT, Held())) for store in stores})


def promised(town: Wild, found: Table) -> None:
    uses, workers, stand, places = town
    for store, how in stand.items():
        assert not how.short or found.rates.get(store, 0) >= 0
        assert not how.full or found.rates.get(store, 0) <= 0
    for worker in workers:
        assert all(sum(found.each[who].values()) <= able and min(found.each[who].values(), default=1) > 0 for who, able in worker.people)
    assert found.hands == {c: n for c, n in sum((Counter(on) for on in found.each.values()), Counter[CardId]()).items() if n}
    assert all(found.hands.get(card, 0) <= most for card, most in places.items())
    for line in found.lines:
        assert 0 <= line.gets <= line.want or line.want <= line.gets <= 0
        if line.want < line.gets <= 0:
            assert line.source in places or any(stand[store].short or stand[store].eases for use in uses if use.source == line.source
                                                for store, _ in (*use.takes, *use.makes))


def turned(rng: random.Random, town: Wild) -> Wild:
    """The same town told in another order."""
    uses, workers, stand, places = town

    def other[K, V](of: dict[K, V]) -> dict[K, V]:
        return dict(rng.sample([*of.items()], len(of)))

    again = tuple(Worker(w.people, tuple(other(dict(plan)) for plan in w.plans)) for w in rng.sample(workers, len(workers)))
    return tuple(rng.sample(uses, len(uses))), again, other(stand), other(places)


def checked(rng: random.Random, town: Wild) -> bool:
    """And whether anything was held back in it."""
    found, again = table(*town), table(*turned(rng, town))
    promised(town, found)
    assert (found.hands, found.each, found.rates, found.wasted) == (again.hands, again.each, again.rates, again.wasted)
    return any(abs(line.gets) < abs(line.want) for line in found.lines)


@pytest.mark.parametrize("block", range(2))
def test_every_town_settles_exactly_and_in_any_order(block: int) -> None:
    assert _held(wild, range(200 * block, 200 * block + 200)) > 100


def test_the_real_cards_settle_exactly_and_in_any_order(made: Catalogue) -> None:
    assert _held(lambda rng: real(rng, made), range(60)) > 30


def _held(town: Callable[[random.Random], Wild], seeds: range) -> int:
    return sum(checked(rng, town(rng)) for rng in map(random.Random, seeds))


def begins(seed: int) -> Callable[[Economy | None], Loop]:
    """A wild town with something in its stores, as it begins or from a save."""
    rng = random.Random(seed)
    stores = [f"s{n}" for n in range(rng.randint(2, 5))]
    cards = [_line(rng, f"c{n}", stores) for n in range(rng.randint(2, 6))]
    rates = [rate(f"r{n}", rng.choice((On.NEED, On.STORE)), rng.choice(stores), Fraction(rng.randint(1, 8), rng.randint(1, 4)))
             for n in range(rng.randint(0, 4))]
    made = small(*rates, cards=(*cards, line("build", {"walls": 1})))
    workers = tuple(Worker(((PersonId(f"p{n}"), Fraction(rng.randint(1, 3))),), tuple(_plan(rng, [*made.cards]) for _ in range(rng.randint(1, 3))))
                    for n in range(rng.randint(1, 3)))
    first = holding(0, **{store: rng.randint(0, 36) for store in stores})
    return lambda save: Loop(save or first, made, facts_of(made, OPEN), Asks(lambda _: workers))


def _line(rng: random.Random, name: str, stores: list[str]) -> Card:
    mixed = rng.sample(stores, len(stores))
    made, taken = min(rng.randint(1, 2), len(stores) - 1), rng.randint(0, 2)
    return line(name, {s: Fraction(rng.randint(1, 6), rng.randint(1, 3)) for s in mixed[:made]},
                {s: Fraction(rng.randint(1, 6), rng.randint(1, 4)) for s in mixed[made:][:taken]})


def instants(loop: Loop, to: int) -> int:
    """How often anything changes on the way there."""
    count = 0
    while loop.economy.time < to and count < 1000:
        at, count = loop.now(), count + 1
        loop.economy = after(at, min([to, *events(at)]))
    return count


@pytest.mark.parametrize("seed", STORMS)
def test_no_two_stores_stop_and_start_each_other_each_second(seed: int) -> None:
    assert 5 < instants(begins(seed)(None), 5 * DAY) < 5 * 24


@pytest.mark.parametrize("seed", STORMS)
def test_such_a_town_cut_anywhere_ends_the_same(seed: int) -> None:
    town, save = begins(seed), None
    for stop in (*sorted(random.Random(seed).sample(range(1, 5 * DAY), 8)), 5 * DAY):
        save = through(town(save), stop).economy
    assert save == through(town(None), 5 * DAY).economy
