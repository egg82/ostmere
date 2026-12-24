"""Five days of a town in which nobody fetches food (EN56, ruling 575), from a save that a play of the opening ends with, stepped by
hand. The loop sets `no_meal` and ends it by itself. What is planted is what is in the stores, and no state."""
from dataclasses import replace

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import CardShare, CardState
from ashfall_app.economy.stores import MEALS, put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import RunMix, SaveMix, SetRules
from ashfall_app.game.api import Action, Done, act, advance
from ashfall_app.game.calendar import DAY
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.opening.test_handover import LUCY, PLAYS, made, pair
from tests.game.opening.test_standing_stands import POT, hands, having_seen, on, with_the_hearth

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


def test_five_days_with_nobody_on_food() -> None:
    start = with_nobody_on_food()
    mine = {"player": {"cut_wood"}, "lucy": {"larder_floor", "cut_wood"}}
    assert hands(start) == mine and not dry(start)
    end = start.economy.time + 5 * DAY
    save, spells, waiting = start, 0, list[Segment]()
    while save.economy.time < end:
        was = dry(save)
        save = advance(save, made(), min(end, save.economy.time + HOUR - 29)).save
        if dry(save):
            spells += not was
            assert hands(save) == {"player": {"cut_wood"}, "lucy": FETCH}
            if spells == 1:
                waiting.append(built(save))
        else:
            assert hands(save)["player"] == {"cut_wood"} and "cook_pot" not in hands(save)["lucy"]
            if was and spells == 1:
                assert hands(save) == mine
    assert spells > 3, "the pot empties again and again"
    assert waiting and waiting[0].rate == 0 < waiting[0].start_value
    assert {w.start_value for w in waiting} == {waiting[0].start_value}, "the build waits and loses nothing"
    assert hands(save)["lucy"] == ({"cook_pot", "dig_roots", "walk_snares"} if dry(save) else {"cut_wood"}), "built in the end"
    assert advance(start, made(), end).save == save
