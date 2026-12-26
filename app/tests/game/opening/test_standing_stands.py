"""A standing card stands from its first hand-hour (format.md, "Standing cards"), and from then people eat. Each save is one that a
play of the opening ends with, handed over. No standing card's stage is written by hand: the loop has to set it.

Last, five days of a town in which nobody fetches food (EN56, ruling 575), stepped by hand: the loop sets `no_meal` and ends it by
itself. What is planted is what is in the stores."""
from dataclasses import replace
from itertools import pairwise

import pytest

from ashfall_app.design.conditions import Atom, Condition, Fact
from ashfall_app.design.ids import PLAYER, BeatId, EffectId, StateId
from ashfall_app.economy.hands.mixes import retired
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import CardShare, CardState
from ashfall_app.economy.stores import MEALS, amount_in, mouths, put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import RunMix, SaveMix, SetRules
from ashfall_app.game.api import Action, Done, act, advance, view
from ashfall_app.game.calendar import DAY
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.seen import card_looks
from ashfall_app.game.work import CardChange
from ashfall_app.story.state import Since
from tests.economy.small import HOUR
from tests.economy.towns import HUNG_CARD
from tests.game.opening.test_handover import LUCY, PLAYS, made, pair

POT = CardId("cook_pot")


def with_the_hearth(save: Save) -> Save:
    """As the hearth's first layer and the tap that hangs the pot leave it, with something for the pot."""
    economy = save.economy
    stores = dict(economy.stores) | {StoreId(s): put(20 * QUANTITY_SCALE, economy.time) for s in ("roots", "meat", "meals")}
    cards = {**economy.cards, CardId("clay_hearth"): CardState(stage=1), **HUNG_CARD}
    return replace(save, economy=replace(economy, stores=dict(sorted(stores.items())), cards=cards))


def on(save: Save, *cards: CardId) -> Save:
    """The player's whole day on these, or on nothing."""
    parts = tuple(CardShare(card, 10_000) for card in cards)
    for action in (SaveMix(MixId("m"), parts, "m"), RunMix(PLAYER, MixId("m"))):
        got = act(save, made(), save.economy.time, action, save.actions)
        assert isinstance(got, Done), got
        save = got.save
    return save


def stage(save: Save, card: CardId) -> object:
    return facts_of(save, made(), Seam()).value((Fact.STAGE, card))


def eating(save: Save) -> int:
    return mouths(Seam().town(save.economy, made(), facts_of(save, made(), Seam())))


def having_seen(save: Save, *beats: str) -> Save:
    """Told by the story, as the play has it later."""
    seen = {**save.story.seen, **{BeatId(b): Since(dawn=0, visited=0) for b in beats}}
    return replace(save, story=replace(save.story, seen=seen))


def holds(save: Save, when: Condition) -> bool:
    return facts_of(save, made(), Seam()).holds(when)


def with_the_stream(save: Save) -> Save:
    """The heap near home carried out, which is when the stream is fetched from."""
    stores = {**save.economy.stores, StoreId("heap"): put(0, save.economy.time)}
    return having_seen(replace(save, economy=replace(save.economy, stores=dict(sorted(stores.items())))), "K1")


def test_the_hearths_cooking_ends_when_the_pot_hangs_and_the_eating_of_roots_when_it_stands() -> None:
    bare = having_seen(pair(PLAYS[0])[1], "t_cook", "t_hungry")
    save = with_the_hearth(bare)
    ends = (made().cards[CardId("cook_roots")].when, made().effects[EffectId("i-0/need_eating")].when)
    assert [[holds(at, when) for when in ends] for at in (bare, save)] == [[True, True], [False, True]]
    later = advance(on(save, POT), made(), save.economy.time + HOUR).save
    assert [holds(later, when) for when in ends] == [False, False]


def test_a_line_that_waits_for_the_stream_to_stand_has_its_time() -> None:
    (line,) = (x for rows in made().lines.values() for x in rows if x.id == "chatter.13")

    def told(save: Save) -> bool:
        """With its speaker in the town."""
        states = {**save.story.states, StateId("martin_is"): "town"}
        return holds(replace(save, story=replace(save.story, states=states)), line.when)

    save = with_the_stream(pair(PLAYS[0])[1])
    assert not told(save)
    assert told(advance(on(save, CardId("stream_bed")), made(), save.economy.time + HOUR).save)


def test_a_card_that_works_by_itself_never_stands() -> None:
    wall = CardId("drying_wall")
    work = made().cards[wall].standing
    assert work and work.by_itself
    save = with_the_hearth(pair(PLAYS[0])[1])
    later = advance(on(save, POT), made(), save.economy.time + HOUR).save
    assert stage(later, wall) == 0


def test_a_retired_card_keeps_that_it_stood() -> None:
    card = CardId("scavenge")   # retired once the heap is carried out

    def heap(save: Save, amount: int) -> Save:
        stores = {**save.economy.stores, StoreId("heap"): put(amount * QUANTITY_SCALE, save.economy.time)}
        return replace(save, economy=replace(save.economy, stores=dict(sorted(stores.items()))))

    save = heap(pair(PLAYS[0])[1], 30)
    stood = advance(on(save, card), made(), save.economy.time + HOUR // 4).save
    assert stage(stood, card) == 1
    gone = heap(stood, 0)
    assert retired(Seam().town(gone.economy, made(), facts_of(gone, made(), Seam())), card)
    assert stage(advance(gone, made(), gone.economy.time + HOUR).save, card) == 1


def test_a_share_on_the_pot_stands_it_and_people_eat() -> None:
    save = with_the_hearth(pair(PLAYS[0])[1])
    assert (stage(save, POT), eating(save)) == (0, 0)
    later = advance(on(save, POT), made(), save.economy.time + HOUR).save
    assert stage(later, POT) == 1 and eating(later) > 0
    idle = on(later)
    after = advance(idle, made(), idle.economy.time + HOUR).save
    assert stage(after, POT) == 1, "it stays up when the hands go away"
    assert amount_in(after.economy, MEALS) < amount_in(idle.economy, MEALS)
    bare = replace(after, economy=replace(after.economy, stores={**after.economy.stores, MEALS: put(0, after.economy.time)}))
    hungry = advance(bare, made(), bare.economy.time + HOUR).save
    assert facts_of(hungry, made(), Seam()).holds(Atom(Fact.STATE, "no_meal"))


def test_a_save_that_has_cooked_already_stands_with_no_step_of_its_own() -> None:
    save = on(with_the_hearth(pair(PLAYS[0])[1]), POT)
    older = replace(save, economy=replace(save.economy, cards={**save.economy.cards, POT: CardState()}))
    assert stage(older, POT) == 0
    assert stage(advance(older, made(), older.economy.time).save, POT) == 1


def test_standing_is_no_stage_of_the_cards_face() -> None:
    save = with_the_hearth(pair(PLAYS[0])[1])
    seen = card_looks(save, made(), (POT,))
    save = replace(save, page=replace(save.page, looked=replace(save.page.looked, cards=seen)))
    (before,) = (c for c in view(save, made()).cards if c.card == POT)
    later = advance(on(save, POT), made(), save.economy.time + HOUR).save
    (after,) = (c for c in view(later, made()).cards if c.card == POT)
    assert stage(later, POT) == 1
    assert after.stage == before.stage
    assert CardChange.NEW_STAGE not in after.changes
    assert card_looks(later, made(), (POT,))[POT].stage == seen[POT].stage


def test_the_economy_stops_as_a_card_stands_for_the_story_to_look() -> None:
    save = on(with_the_hearth(pair(PLAYS[0])[1]), POT)
    older = replace(save, economy=replace(save.economy, cards={**save.economy.cards, POT: CardState()}))
    step = Seam().run(older.economy, made(), facts_of(older, made(), Seam()), older.economy.time + HOUR, older.seed, made().settles_by, None)
    assert step.stopped and step.economy.time == older.economy.time
    assert (Fact.STAGE, POT) in step.changed


def hands(save: Save) -> dict[str, set[str]]:
    table = Loop(save.economy, made(), facts_of(save, made(), Seam())).now().table
    return {str(who): {str(card) for card, n in cards.items() if n} for who, cards in table.each.items()}


def test_an_emptied_pot_sends_the_others_for_food_and_they_go_back() -> None:
    """EN56 on a play's own save. The player's hands stay, and it ends at a meal for each of the two who eat."""
    save = on(with_the_hearth(pair(PLAYS[0])[1]), POT)
    save = on(advance(save, made(), save.economy.time + HOUR).save, CardId("cut_wood"))
    was = hands(save)
    assert was == {"player": {"cut_wood"}, "lucy": {"dig_roots"}} and eating(save) == 2
    emptied = replace(save, economy=replace(save.economy, stores={**save.economy.stores, MEALS: put(0, save.economy.time)}))
    dry = advance(emptied, made(), emptied.economy.time + HOUR // 4).save
    assert "no_meal" in dry.economy.tallies
    assert hands(dry) == {"player": {"cut_wood"}, "lucy": {"dig_roots", "walk_snares", "cook_pot"}}
    later = dry
    while "no_meal" in later.economy.tallies:
        assert amount_in(later.economy, MEALS) < 2 * QUANTITY_SCALE
        later = advance(later, made(), later.economy.time + HOUR // 12).save
    assert hands(later)["lucy"] == was["lucy"], "the player may be on a rule of their own by now"


BUILD, WOOD = CardId("larder_floor"), CardId("cut_wood")
FETCH = {"dig_roots", "walk_snares", "cook_pot"}


def did(save: Save, action: Action) -> Save:
    got = act(save, made(), save.economy.time, action, save.actions)
    assert isinstance(got, Done), got
    return got.save


def with_nobody_on_food() -> Save:
    """The pot stands. Then the player cuts wood, the other one is on a build and wood, and the pot has an eighth of a meal."""
    save = on(having_seen(with_the_hearth(pair(PLAYS[0])[1]), "K1"), POT)
    save = advance(save, made(), save.economy.time + HOUR).save
    economy = save.economy
    stores = {**economy.stores, StoreId("stones"): put(60 * QUANTITY_SCALE, economy.time), MEALS: put(QUANTITY_SCALE // 8, economy.time)}
    save = replace(save, economy=replace(economy, stores=stores))
    for who in (PLAYER, LUCY):
        save = did(save, SetRules(who, ()))
    save = on(save, WOOD)
    save = did(save, SaveMix(MixId("b"), (CardShare(BUILD, 5_000), CardShare(WOOD, 5_000)), "b"))
    return did(save, RunMix(LUCY, MixId("b")))


def dry(save: Save) -> bool:
    return "no_meal" in save.economy.tallies


def built(save: Save) -> Segment:
    work = save.economy.cards.get(BUILD, CardState()).work
    assert work
    return work


@pytest.fixture(scope="module")
def nobody_on_food() -> Save:
    return with_nobody_on_food()


@pytest.fixture(scope="module")
def two_days(nobody_on_food: Save) -> list[Save]:
    """As it was, and after each step of just under an hour."""
    saves = [nobody_on_food]
    end = nobody_on_food.economy.time + 2 * DAY
    while saves[-1].economy.time < end:
        saves.append(advance(saves[-1], made(), min(end, saves[-1].economy.time + HOUR - 29)).save)
    return saves


def test_two_days_with_nobody_on_food_hour_by_hour(two_days: list[Save]) -> None:
    start = two_days[0]
    mine = {"player": {"cut_wood"}, "lucy": {"larder_floor", "cut_wood"}}
    assert hands(start) == mine and not dry(start)
    spells, waiting = 0, list[Segment]()
    for before, save in pairwise(two_days):
        was = dry(before)
        if dry(save):
            spells += not was
            assert hands(save) == {"player": {"cut_wood"}, "lucy": FETCH}
            if spells == 1:
                waiting.append(built(save))
        else:
            assert hands(save)["player"] == {"cut_wood"} and "cook_pot" not in hands(save)["lucy"]
            if was and spells == 1:
                assert hands(save) == mine
    assert spells > 1, "the pot empties again and again"
    assert waiting and waiting[0].rate == 0 < waiting[0].start_value
    assert {w.start_value for w in waiting} == {waiting[0].start_value}, "the build waits and loses nothing"


def test_two_days_in_one_settle_are_as_hour_by_hour(two_days: list[Save]) -> None:
    start = two_days[0]
    assert advance(start, made(), start.economy.time + 2 * DAY).save == two_days[-1]


def test_after_five_days_with_nobody_on_food_the_build_is_done(nobody_on_food: Save) -> None:
    save = advance(nobody_on_food, made(), nobody_on_food.economy.time + 5 * DAY).save
    assert hands(save)["lucy"] == (FETCH if dry(save) else {"cut_wood"})
