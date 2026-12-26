"""The stone heap (i-1 states.jsonl, `heap`): what is carried home comes out of it, what finds no room stays in it, what the
night's 12 lack at home comes out of it, and nothing puts any back. On the real cards."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.effects import Do, Effect, On
from ashfall_app.economy.cards import send
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import dawn
from ashfall_app.economy.stores import NO_CAP
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from tests.economy.small import DAY, HOUR, OPEN, Played, begun, counted, rate, there, through
from tests.economy.towns import facts_of, holding

SEEN: dict[Name, Value] = {**OPEN, (Fact.OPENED, "i-1"): True, (Fact.SEEN, "K1"): True}
HANDS = {"scavenge": 1, "stream_bed": 1}
BANKED: dict[Name, Value] = {**OPEN, (Fact.STATE, "bank_way"): "his", (Fact.SEEN, "B5"): True}


def only(made: Catalogue, *cards: str, effects: tuple[Effect, ...] = ()) -> Catalogue:
    return replace(made, cards={CardId(c): made.cards[CardId(c)] for c in cards}, effects={e.id: e for e in effects}, people={})


def town(made: Catalogue, economy: Economy, *cards: str, burned: int = 0) -> Played:
    fire = (rate("burn", On.STORE, "stones", burned, op=Do.TAKE),) if burned else ()
    return begun(economy, only(made, "scavenge", "stream_bed", *cards, effects=fire), SEEN, HANDS)


def working(loop: Played) -> set[str]:
    return {str(line.source) for line in loop.now().table.lines if line.source in HANDS and line.gets}


def test_twelve_are_worth_carrying_and_eleven_are_not(made: Catalogue) -> None:
    loops = [town(made, holding(heap=n, stones=0)) for n in (12, 11)]
    assert [(counted(x, "heap"), working(x)) for x in loops] == [(12, {"scavenge"}), (11, {"stream_bed"})]


def test_the_heap_empties_the_same_in_one_long_absence_and_in_many_short_ones(made: Catalogue) -> None:
    long, short = (town(made, holding(heap=40, stones=0), burned=100) for _ in range(2))
    through(long, DAY)
    for now in range(600, DAY + 1, 600):
        through(short, now)
    assert long.economy.stores == short.economy.stores
    assert (counted(long, "heap"), working(long)) == (11, {"stream_bed"})
    left = there(long.economy, "heap")
    through(long, 4 * DAY)
    assert there(long.economy, "heap") == left, "the stream's stones are not the heap's, and nothing puts any back"


def test_what_a_full_store_has_no_room_for_stays_in_the_heap(made: Catalogue) -> None:
    loop = town(made, holding(heap=40, stones=30))
    through(loop, 5 * DAY)
    assert (there(loop.economy, "stones"), counted(loop, "heap")) == (36, 34)
    assert loop.now().caps[StoreId("heap")] == NO_CAP, "a heap has no cap"
    assert loop.now().table.wasted == {CardId("scavenge"): 1}, "a card that takes nothing keeps its hands (ruling 382)"


def test_a_full_store_that_something_draws_on_takes_from_the_heap_only_what_is_used(made: Catalogue) -> None:
    loop = town(made, holding(heap=100, stones=36), burned=6)
    through(loop, 5 * HOUR)
    assert (there(loop.economy, "stones"), counted(loop, "heap")) == (36, 70)


def test_the_heap_falls_by_what_an_open_build_takes_too(made: Catalogue) -> None:
    loop = town(made, send(holding(heap=200, stones=0), CardId("larder_floor"), ()), "larder_floor")
    through(loop, 5 * DAY)
    taken = Fraction(loop.economy.cards[CardId("larder_floor")].paid[StoreId("stones")], QUANTITY_SCALE)
    assert (taken, there(loop.economy, "stones"), counted(loop, "heap")) == (48, 36, 116)


def night(made: Catalogue, facts: Mapping[Name, Value], **stores: int) -> tuple[Fraction, Fraction]:
    alone = only(made)
    after = dawn(holding(DAY, **stores), alone, facts_of(alone, facts), frozenset(), 1).economy
    return there(after, "stones"), there(after, "heap")


def test_the_night_takes_its_twelve_from_home_first_and_the_rest_from_the_heap(made: Catalogue) -> None:
    assert night(made, BANKED, stones=12, heap=40) == (0, 40)
    assert night(made, BANKED, stones=7, heap=40) == (0, 35)
    assert night(made, BANKED, stones=7, heap=7) == (0, 2)
    assert night(made, BANKED, stones=5, heap=6) == (5, 6), "with fewer than 12 in both together, none are taken"
    assert night(made, OPEN, stones=30, heap=40) == (30, 40)
