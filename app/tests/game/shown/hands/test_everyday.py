"""769: after the opening the everyday jobs stay on the work page, as one block, in the order the opening had them (SC24)."""
from dataclasses import replace
from typing import Any

import pytest

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import CrewTarget
from ashfall_app.design.ids import PLAYER, BeatId, CrewId, PlaceId, StateId
from ashfall_app.economy.hands.times import TIMES, WORKED
from ashfall_app.economy.state import CardShare, CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.actions import StartShare
from ashfall_app.game.api import new_save, view, visit
from ashfall_app.game.save import Save
from ashfall_app.game.show.tasks.everyday import of_every_day
from ashfall_app.story.state import Since
from tests.economy.small import HOUR
from tests.game.opening.test_handover import made as opening_made, pair
from tests.game.past_opening import past_opening
from tests.game.test_start_share import BEFORE, COPY, MAIN, THEIR, also_theirs, did, later, mix, offered
from tests.story.conftest import made

__all__ = ["made", "offered"]


def block(save: Save, made: Catalogue) -> list[str]:
    return [c.card for c in view(save, made).cards if c.group is not None and c.group.value == "every_day"]


@pytest.fixture(scope="module")
def stood(offered: Save, made: Catalogue) -> list[str]:
    return block(unshown(offered), made)


def test_the_block_is_the_towns_jobs_that_the_mix_can_hold_in_the_openings_order(stood: list[str], made: Catalogue) -> None:
    assert stood == [c for c in made.cards if c in stood]
    assert {"cut_wood", "dig_roots", "walk_snares", "cut_poles"} <= set(stood)
    assert "drying_wall" in stood   # 782: it works by itself, and stands in the block all the same


def test_no_card_of_the_block_asks_for_anything_as_a_job_to_be_started_does(offered: Save, made: Catalogue) -> None:
    cards = [c for c in view(offered, made).cards if c.card in block(offered, made)]
    assert cards and not any(c.share_ask or c.nobody_on for c in cards)


@pytest.mark.parametrize("moved", [{"place": PlaceId("lift")}, {"doer": ByCrew(CrewTarget(CrewId("n1")), None)}], ids=["elsewhere", "a_crews"])
def test_one_at_another_place_or_a_crews_stays_where_it_is(offered: Save, made: Catalogue, moved: dict[str, Any]) -> None:
    wood = CardId("cut_wood")
    other = replace(made, cards={**made.cards, wood: replace(made.cards[wood], **moved)})
    assert wood not in block(offered, other) and "dig_roots" in block(offered, other)


def test_the_opening_has_no_block(made: Catalogue) -> None:
    assert block(new_save(made, 1, 6 * HOUR), made) == []


def test_a_save_just_past_the_opening_has_it_at_once(made: Catalogue) -> None:
    save = past_opening(new_save(made, 1, 6 * HOUR), made)
    assert "cut_wood" in block(save, made)


@pytest.mark.parametrize("card,belongs", [
    ("cook_roots", True), ("hand_on_stone", True), ("shovel_roofs", True), ("warm_beds", True), ("greens_hand", True),
    ("drying_wall", True), ("fresh_liver", False), ("older_dig", False), ("teach_on", False)])
def test_which_cards_are_everyday_jobs_by_the_sheets(card: str, belongs: bool, made: Catalogue) -> None:
    """783, by name against the real sheets; drying_wall by 782."""
    assert of_every_day(made.cards[CardId(card)]) is belongs


def looked(save: Save, made: Catalogue) -> Save:
    """An hour on, with every scene read, and then the page asked again."""
    save = later(save, made, HOUR)
    return visit(save, made, save.economy.time, False).save


def unshown(save: Save) -> Save:
    """As a save is until the page has had the block: nothing says when a card was first shown."""
    cards = {c: replace(state, first_shown=None) for c, state in save.economy.cards.items()}
    return replace(save, economy=replace(save.economy, cards=cards))


def test_a_job_that_is_shown_later_joins_at_the_end_though_the_sheets_have_it_earlier(offered: Save, made: Catalogue) -> None:
    wood = CardId("cut_wood")
    away = replace(made, cards={**made.cards, wood: replace(made.cards[wood], place=PlaceId("lift"))})
    first = looked(unshown(offered), away)
    before = block(first, away)
    assert before.index("dig_roots") >= 0 and wood not in before
    assert block(looked(first, made), made) == [*before, wood]


def test_jobs_shown_together_keep_the_sheets_order(offered: Save, made: Catalogue) -> None:
    seen = looked(unshown(offered), made)
    there = block(seen, made)
    assert there and len({seen.economy.cards[CardId(c)].first_shown for c in there}) == 1
    assert there == [c for c in made.cards if c in there]


def test_the_openings_roast_is_one_of_them_and_comes_first() -> None:
    save = pair("base")[1]
    story = replace(save.story, seen={**save.story.seen, BeatId("t_cook"): Since(0, 1)})
    lit = replace(save.economy, cards={**save.economy.cards, CardId("strike_fire"): CardState(stage=1)})
    there = block(replace(save, economy=lit, story=story), opening_made())
    assert there == ["cook_roots", "cut_wood", "drying_wall", "scavenge", "dig_roots", "walk_snares", "rest_town"]


WALK = CardId("walk_snares")
WITH = (*BEFORE[:1], replace(BEFORE[1], share_bp=5_000), BEFORE[2], CardShare(WALK, 1_000))


def test_a_key_on_an_everyday_job_changes_the_running_mix_and_sends_nobody(offered: Save, made: Catalogue) -> None:
    keyed = did(offered, made, StartShare(WALK, MAIN, WITH))
    assert mix(keyed, MAIN) == WITH and keyed.economy.cards[WALK] == offered.economy.cards[WALK]
    assert mix(did(keyed, made, StartShare(WALK, MAIN, BEFORE)), MAIN) == BEFORE   # "Take out"


def test_a_key_copies_a_mix_that_somebody_else_runs(offered: Save, made: Catalogue) -> None:
    both = also_theirs(offered)
    keyed = did(both, made, StartShare(WALK, COPY, WITH))
    assert mix(keyed, MAIN) == BEFORE and mix(keyed, COPY) == WITH
    assert keyed.economy.days[THEIR] == both.economy.days[THEIR] and keyed.economy.days[PLAYER].active == COPY


ROOTS, POT, SMOKE = CardId("cook_roots"), CardId("cook_pot"), CardId("pot_smoke")


def potted(save: Save, made: Catalogue, stood: list[str], kitchen: str | None, shown: dict[CardId, int | None]) -> Save:
    """The pot is hung over the roast, and with a kitchen chosen it has given way in turn. Every job was shown at 3, but those of `shown`."""
    cards = {c: replace(state, first_shown=3) for c, state in save.economy.cards.items()} | {c: CardState(first_shown=3) for c in map(CardId, stood)}
    cards |= {c: replace(cards.get(c, CardState()), first_shown=when) for c, when in shown.items()} | {CardId("hang_pot"): CardState(stage=1)}
    cards[ROOTS] = replace(cards[ROOTS], stage=3)   # roasted three times
    tallies = {**save.economy.tallies, WORKED + POT + TIMES: 2, WORKED + SMOKE + TIMES: 1}
    story = replace(save.story, opened=frozenset(s.id for s in made.stretches), states={**save.story.states, StateId("o_kitchen"): kitchen})
    return replace(save, economy=replace(save.economy, cards=cards, tallies=tallies), story=story)


@pytest.mark.parametrize(("kitchen", "heir", "shown"), [
    (None, POT, None), (None, POT, 9), ("smokehouse", SMOKE, None)], ids=["at_first", "a_save_that_has_it_last", "through_two"])
def test_a_job_that_takes_anothers_place_has_its_place_and_its_count(offered: Save, stood: list[str], made: Catalogue, kitchen: str | None, heir: CardId, shown: int | None) -> None:
    """SC24. The roast was shown second, after the wood: what takes its place stands there, at this visit and at the next."""
    save = potted(offered, made, stood, kitchen, {CardId("cut_wood"): 1, ROOTS: 2, POT: shown if kitchen is None else 9, SMOKE: None})
    for seen in (save, looked(save, made)):
        assert block(seen, made)[:2] == ["cut_wood", heir] and ROOTS not in block(seen, made)
    assert next(c.times for c in view(save, made).cards if c.card == heir) == (5 if heir == POT else 6)
