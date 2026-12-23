"""The camp fills by the work done, as on main (rules/expand/convert.py, `_with_camp`), on the opening's own records."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact, Name, Value
from ashfall_app.design.ids import OPENING, BeatId, StateId
from ashfall_app.economy.shares import Table
from ashfall_app.economy.skills.tops import lift_of, speed
from ashfall_app.economy.state import CardState, Economy, Learned
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.state import Segment
from ashfall_app.game.actions import Send
from ashfall_app.game.api import Done, act, advance
from ashfall_app.story.state import Since
from tests.design.opening.opening_sheets import NEW_NAMES
from tests.design.opening.test_opening_is_mains import old
from tests.economy.small import begun as pinned_to, there, through
from tests.economy.towns import holding
from tests.game.opening.player import begun, catalogue

CAMP, REST, CLEAR, WALK = StoreId("camp"), CardId("rest"), CardId("clear_spot"), CardId("n1_walk_ridge")
OPEN: dict[Name, Value] = {(Fact.OPENED, str(OPENING)): True}
BY_THE_CLOCK = CardId("walk_ridge")
"""It takes 4 hours of the player's whole share, and no hands."""


@pytest.fixture(scope="module")
def made() -> Catalogue:
    return catalogue()[0]


def at_work(card: CardId, camp: int = 0) -> Economy:
    """Nothing is low, so nothing slows the hands."""
    economy = holding(camp=camp, warmth=10, fullness=10, energy=5)
    return replace(economy, cards={card: CardState(work=Segment(0, 0, 0, None))})


def table(made: Catalogue, economy: Economy, card: CardId, hands: Fraction) -> Table:
    return pinned_to(economy, made, OPEN, hands={str(card): hands}).now().table


def by_hand() -> tuple[CardId, ...]:
    """Main's cards with no lane or on the lane that is ruled, but for the lines of the mix."""
    cards = catalogue()[0].cards
    named = [CardId(c["id"]) for c in old("cards") if c.get("lane") in (None, "n1") and CardId(c["id"]) in cards]
    return tuple(c for c in named if cards[c].standing is None and c != BY_THE_CLOCK)


@pytest.mark.parametrize("hands", [Fraction(1), Fraction(1, 6), Fraction(1, 2), Fraction(4, 5), Fraction(6, 5)])
def test_a_card_fills_the_camp_by_the_hands_on_it(made: Catalogue, hands: Fraction) -> None:
    """Alone, at a share of the mix, with slowed hands, and with the crew n1's once build_shelter is done."""
    cards = by_hand()
    assert len(cards) == 28
    assert {c: table(made, at_work(c), c, hands).rates.get(CAMP) for c in cards} == dict.fromkeys(cards, 3600 * hands)


def test_a_line_fills_it_as_much_at_any_level_of_its_skill(made: Catalogue) -> None:
    """A second for a second, as any other card (ruling 520), and what the line is for comes faster."""
    lines = tuple(c for name in old("cards") if (c := CardId(str(NEW_NAMES.get(name["id"], name["id"])))) in made.cards and made.cards[c].standing)
    assert len(lines) == 9
    skills = {case.value for c in lines for case in made.cards[c].skill}
    lifts = {s: tuple(e.id for e in made.effects.values() if lift_of(e) == s and str(e.id).startswith("i-0/") and e.sized_hh) for s in skills if s}
    up = {s: Learned(Segment(0, 10**9, 0), of) for s, of in lifts.items()}
    assert all(speed(learned, made.effects) > 1 for learned in up.values())
    shown = {c: replace(card, when=ALWAYS, standing=replace(card.standing, retired_by=None)) for c, card in made.cards.items() if card.standing}
    for card in (*lines, CardId("n1_weave_wattle")):
        at = [table(replace(made, cards={**made.cards, **shown}), replace(holding(camp=0, dry_wood=9, damp_wood=5), skills=skills), card, Fraction(1, 2)).rates for skills in ({}, up)]
        assert [rates[CAMP] for rates in at] == [1800, 1800], card


@pytest.mark.parametrize("hands", [Fraction(1), Fraction(1, 6)])
def test_rest_fills_the_camp_and_the_energy_at_once(made: Catalogue, hands: Fraction) -> None:
    after = through(pinned_to(at_work(REST), made, OPEN, hands={"rest": hands}), 6).economy
    assert there(after, "camp") == 6 * hands
    lines = table(made, at_work(REST), REST, hands).lines
    assert sum(line.gets for line in lines if line.store == "energy" and line.gets > 0) == 2400 * hands


def test_a_full_camp_holds_no_card_up(made: Catalogue) -> None:
    """Main pauses a card for the stores of its outcomes, and the camp is none (engine/cards/full.py)."""
    now = table(made, at_work(CLEAR, 53999), CLEAR, Fraction(1))
    assert now.hands[CLEAR] == 1 and now.rates[CAMP] == 0


@pytest.mark.parametrize("card", ["smoke_catch", "smoke_roots"])
def test_a_card_that_passes_by_itself_fills_nothing(made: Catalogue, card: str) -> None:
    assert [c["lane"] for c in old("cards") if c["id"] == card] == ["smoke"]
    assert not table(made, at_work(CardId(card)), CardId(card), Fraction(1)).rates.get(CAMP)


@pytest.mark.parametrize(("answer", "card", "built", "pace"), [
    ("she_goes", WALK, True, Fraction(6, 5)), ("she_goes", WALK, False, 1), ("go", BY_THE_CLOCK, True, 1 + Fraction(6, 5))])
def test_the_walk_fills_the_camp_at_its_pace(made: Catalogue, answer: str, card: CardId, built: bool, pace: Fraction) -> None:
    """The player has nothing else to do, and the crew n1 is on its own mix where it doesn't walk. On main, in the play she_goes, the camp
    gains 2334.094 from 29417 to 30478: 1 a second from the player, and 6/5 from the crew n1."""
    save = begun(made).save
    done = {CardId(c): CardState(stage=1) for c in ("take_stock", *(("build_shelter",) if built else ()))}
    save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, **done},
                                         stores={**save.economy.stores, CAMP: put(0, save.economy.time)}),
                   story=replace(save.story, seen={**save.story.seen, BeatId("t_wall"): Since(0, 1)},
                                 states={**save.story.states, StateId("o_cart_opening"): answer}))
    if card == BY_THE_CLOCK:
        sent = act(save, made, save.economy.time, Send(card, ()), save.actions)
        assert isinstance(sent, Done)
        save = sent.save
    after = advance(save, made, save.economy.time + 600).save.economy
    assert there(after, "camp") == 600 * pace
