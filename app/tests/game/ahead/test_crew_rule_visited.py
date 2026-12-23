"""A crew's rule that cuts into a bar (SC75, ruling 546c), over a visit that is played back at once and one watched each second."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PersonId
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import CardShare, MixRule
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game.actions import RunMix, SaveMix, SetRules
from ashfall_app.game.api import Done, act, new_save, visit
from ashfall_app.game.save import Save
from tests.economy.hands.test_hands import WOOD, crewed
from tests.economy.kept.test_crew_cut_in import LOW, MINUTE, book as beams
from tests.game.joined import book
from tests.economy.small import there
from tests.economy.towns import holding

BEAMS, CUT = MixId("beams"), MixId("cut")


def begun() -> tuple[Catalogue, Save]:
    """The crew's mix and its rule, by the player's own actions."""
    small = beams(4, stone=4)
    made = crewed(replace(book(), cards=small.cards, effects=small.effects, stores=frozenset(StoreId(s) for s in ("wood", "stone"))), (WOOD, (PersonId("worker"),)))
    save = new_save(made, 7, 0)
    save = replace(save, economy=replace(save.economy, stores=holding(wood=5, stone=10).stores))
    for action in (*(SaveMix(m, (CardShare(CardId(m), 10_000),), m) for m in (BEAMS, CUT)), RunMix(WOOD, BEAMS), SetRules(WOOD, (MixRule(LOW, CUT),))):
        got = act(save, made, 0, action, save.actions)
        assert isinstance(got, Done), got
        save = got.save
    return made, save


def test_the_bar_ends_at_the_same_second_with_the_same_stores() -> None:
    made, start = begun()
    end = 5 * MINUTE + 1
    whole, each = visit(start, made, end, True).save, start
    for at in range(1, end + 1):
        assert state_of(each.economy, CardId("beams")).stage == 0
        each = visit(each, made, at, False).save
    assert state_of(each.economy, CardId("beams")).stage == state_of(whole.economy, CardId("beams")).stage == 1
    assert there(whole.economy, "stone") == 6 and (whole.economy.stores, whole.economy.cards) == (each.economy.stores, each.economy.cards)
