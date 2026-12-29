"""The stream's one pool of fish (EN112): 60 at the most, both fishing cards draw it down, and a turn into the Still gives back three
times what was left."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.economy.state import CardState, Economy, Finished, Trip
from ashfall_app.economy.steps import SeasonTurned, Sent, apply
from ashfall_app.design.ids import EffectId, PersonId
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.saying.numbers import TownNumbers
from ashfall_app.story.lines import versions
from ashfall_app.economy.cards import is_open, send
from ashfall_app.economy.loop import Loop
from ashfall_app.engine.core.ids import CardId
from tests.economy.small import DAY, begun, there, units
from tests.economy.towns import facts_of, holding

TAKEN = "pool:ii-1/r_pool_holds"
BACK = "ii-1/r_fish_back"
OPEN: dict[Name, Value] = {(Fact.OPENED, "ii-1"): True}
WAY = {"fish_all": "all", "fish_some": "some"}


def left(economy: Economy) -> float:
    return 60 - economy.tallies.get(TAKEN, 0) / units(1)


def town(holds: int | None = None) -> Economy:
    """With no `holds`, a save from before there was a pool to count."""
    economy = holding(fish=0)
    return economy if holds is None else replace(economy, tallies={TAKEN: units(60 - holds)})


def out_on(made: Catalogue, economy: Economy, card: str, stage: int = 0) -> Loop:
    """A stage of the card, about to be worked."""
    facts: dict[Name, Value] = {**OPEN, (Fact.STATE, "fish_way"): WAY[card]}
    cards = {**economy.cards, CardId(card): replace(economy.cards.get(CardId(card), CardState()), stage=stage)}
    economy = replace(economy, cards=cards)
    if card == "fish_all":
        economy = send(economy, CardId(card), ())
    loop = begun(economy, made, facts, hands={card: 1}, out=1)
    if card == "fish_some":  # A party of one, who is sent.
        loop.economy = apply(loop.economy, made, facts_of(made, facts), (Sent(CardId(card), (PersonId("edward"),)),)).economy
        loop = begun(loop.economy, made, facts, out=1)
    return loop


def fished(made: Catalogue, economy: Economy, card: str, stage: int = 0) -> tuple[Economy, bool]:
    """One stage of the card, worked and paid. Also whether it was the card's last."""
    facts: dict[Name, Value] = {**OPEN, (Fact.STATE, "fish_way"): WAY[card]}
    loop = out_on(made, economy, card, stage)
    done = loop.run(loop.economy.time + DAY)
    assert done is not None and done.card == card
    pay = made.cards[CardId(card)].pays[0][0]
    return apply(loop.economy, made, facts_of(made, facts), (pay,)).economy, done.last


@pytest.mark.parametrize(("card", "holds", "gets"), [
    ("fish_all", 60, 12), ("fish_all", 5, 5), ("fish_some", 60, 10), ("fish_some", 27, 7)])
def test_a_stage_pays_what_the_card_says_or_what_it_may_still_take(made: Catalogue, card: str, holds: int, gets: int) -> None:
    after, _ = fished(made, town(holds), card)
    assert (there(after, "fish"), left(after)) == (gets, holds - gets)


@pytest.mark.parametrize(("stage", "holds", "stands", "last"), [
    (1, 5, 5, True), (1, 12, 5, True), (1, 13, 2, False), (4, 36, 4, False)])
def test_fish_all_is_done_when_the_pool_is_empty_and_not_before(made: Catalogue, stage: int, holds: int, stands: int, last: bool) -> None:
    after, done = fished(made, town(holds), "fish_all", stage)
    assert (after.cards[CardId("fish_all")].stage, done) == (stands, last)


def drawn_while_out(made: Catalogue, card: str, stage: int, holds: int) -> tuple[Economy, Finished | None, Loop]:
    """The other card has drawn the pool down to `holds` while this stage was under way. Where it stands once a day has passed."""
    loop = out_on(made, town(60), card, stage)
    assert loop.run(loop.economy.time) is None
    assert loop.economy.cards[CardId(card)].work is not None
    facts: dict[Name, Value] = {**OPEN, (Fact.STATE, "fish_way"): WAY[card]}
    loop = begun(replace(loop.economy, tallies={**loop.economy.tallies, TAKEN: units(60 - holds)}), made, facts, hands={card: 1}, out=1)
    done = loop.run(loop.economy.time + DAY)
    return loop.economy, done, loop


@pytest.mark.parametrize(("stage", "holds"), [(0, 20), (2, 14), (3, 0)])
def test_a_stage_of_fish_some_that_finds_nothing_sets_nothing_and_is_not_counted(made: Catalogue, stage: int, holds: int) -> None:
    economy, done, loop = drawn_while_out(made, "fish_some", stage, holds)
    now = economy.cards[CardId("fish_some")]
    assert (done, loop.earlier) == (None, ())
    assert (now.stage, now.trip, now.work, now.owed, there(economy, "fish"), left(economy)) == (stage, None, None, False, 0, holds)
    assert not offered(made, economy)
    assert offered(made, turned(made, replace(economy, tallies={**economy.tallies, TAKEN: units(40)}), "still"))


def test_a_stage_of_fish_some_that_takes_the_last_over_20_ends_it(made: Catalogue) -> None:
    economy, done, _ = drawn_while_out(made, "fish_some", 0, 25)
    assert done is not None and (done.last, done.stage, left(economy)) == (True, 4, 25)


def test_a_stage_of_fish_all_that_finds_nothing_is_its_last(made: Catalogue) -> None:
    _, done, _ = drawn_while_out(made, "fish_all", 1, 0)
    assert done is not None and (done.last, done.stage) == (True, made.cards[CardId("fish_all")].stages)


def said(made: Catalogue, card: str, stage: int) -> set[str]:
    facts = facts_of(made, {**OPEN, (Fact.STAGE, card): stage})
    return {line.id for line in versions(made, f"{card}@{stage}", facts)}


@pytest.mark.parametrize(("stage", "holds", "stands", "last"), [
    (0, 30, 4, True), (0, 25, 4, True), (0, 31, 1, False), (3, 60, 4, True)])
def test_fish_some_is_done_once_nothing_over_20_is_left(made: Catalogue, stage: int, holds: int, stands: int, last: bool) -> None:
    after, done = fished(made, town(holds), "fish_some", stage)
    assert (after.cards[CardId("fish_some")].stage, done) == (stands, last)
    assert ("fish_some_4" in said(made, "fish_some", stands)) == last


def test_fish_all_says_its_last_line_when_it_is_done_sooner(made: Catalogue) -> None:
    after, done = fished(made, town(5), "fish_all", 1)
    assert done and "fish_all_5" in said(made, "fish_all", after.cards[CardId("fish_all")].stage)


def offered(made: Catalogue, economy: Economy) -> bool:
    now = begun(economy, made, {**OPEN, (Fact.STATE, "fish_way"): "some"}).now().town
    return is_open(now, made.cards[CardId("fish_some")])


@pytest.mark.parametrize(("holds", "stage", "is_offered"), [(21, 0, True), (20, 0, False), (0, 0, False), (20, 1, False), (21, 1, True)])
def test_fish_some_is_not_offered_at_20_or_less_begun_or_not(made: Catalogue, holds: int, stage: int, is_offered: bool) -> None:
    economy = town(holds)
    assert offered(made, replace(economy, cards={**economy.cards, CardId("fish_some"): CardState(stage=stage)})) == is_offered


def test_after_four_stages_of_fish_all_the_next_still_gives_fish_some_16(made: Catalogue) -> None:
    economy = town(60)
    for stage in range(4):
        economy, _ = fished(made, economy, "fish_all", stage)
    assert (left(economy), offered(made, economy)) == (12, False)
    economy = turned(made, economy, "still")
    assert (left(economy), offered(made, economy)) == (36, True)
    first, done = fished(made, economy, "fish_some")
    second, last = fished(made, first, "fish_some", 1)
    assert (done, last, left(second), second.cards[CardId("fish_some")].stage) == (False, True, 20, 4)


def test_fish_some_that_fish_all_leaves_nothing_for_keeps_its_stage_and_is_offered_again(made: Catalogue) -> None:
    economy, _ = fished(made, town(60), "fish_some")
    held = replace(economy.cards[CardId("fish_some")], trip=None)  # The party has been taken off.
    economy = replace(economy, cards={**economy.cards, CardId("fish_some"): held})
    for stage in range(3):
        economy, _ = fished(made, economy, "fish_all", stage)
    assert (left(economy), offered(made, economy), held.stage) == (14, False, 1)
    economy = turned(made, economy, "still")
    assert (offered(made, economy), economy.cards[CardId("fish_some")]) == (True, held)


def test_a_party_out_on_fish_some_is_not_shut_out_of_it(made: Catalogue) -> None:
    economy = town(14)
    out = CardState(stage=1, trip=Trip((PersonId("edward"),), (), 0, 0, {}))
    assert offered(made, replace(economy, cards={**economy.cards, CardId("fish_some"): out}))


def test_what_fish_some_leaves_is_read_off_its_pay(made: Catalogue) -> None:
    asked = TownNumbers(town(60), made, facts_of(made, OPEN))
    assert asked(Ref("leaves", ("fish_some", "fish"), "leaves:fish_some.fish")) == 20


def turned(made: Catalogue, economy: Economy, season: str, **more: Value) -> Economy:
    facts: dict[Name, Value] = {**OPEN, (Fact.STATE, "season"): season, **{(Fact.DONE, k): v for k, v in more.items()}}
    one = replace(made, effects={n: made.effects[n] for n in (EffectId(BACK), EffectId("ii-1/r_pool_holds"))}, cards={}, people={}, bill=())
    return apply(economy, one, facts_of(one, facts), (SeasonTurned(None),)).economy


@pytest.mark.parametrize(("holds", "back"), [(20, 60), (12, 36), (0, 0)])
def test_at_a_turn_into_the_still_it_comes_back_to_three_times_what_was_left(made: Catalogue, holds: int, back: int) -> None:
    assert left(turned(made, town(holds), "still")) == back
    assert left(turned(made, town(holds), "clear")) == holds


def test_a_save_with_no_count_of_it_has_a_full_pool(made: Catalogue) -> None:
    after, done = fished(made, town(), "fish_all", 2)
    assert (left(after), after.cards[CardId("fish_all")].stage, done) == (48, 3, False)
