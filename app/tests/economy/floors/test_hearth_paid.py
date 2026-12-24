"""Late in i-1, with the heap gone: clay_hearth's last layer is paid for out of what is at home, and B5 comes."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, BeatId, StateId
from ashfall_app.economy.state import CardShare, CardState
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Refusal, RunMix, SaveMix
from ashfall_app.game.api import act, new_save, visit
from ashfall_app.game.calendar import DAY
from ashfall_app.story.state import Since
from tests.game.past_opening import past_opening

HEARTH = CardId("clay_hearth")
PAID = {"stones": 30, "clay": 18, "dry_wood": 6, "heap": 11}


def test_the_last_layer_is_paid_for_and_b5_comes(made: Catalogue) -> None:
    save = past_opening(new_save(made, 1, 20 * 3600), made)
    now = save.economy.time
    seen = {**save.story.seen, BeatId("K2"): Since(0, 0), BeatId("K3"): Since(0, 0)}
    states = {**save.story.states, StateId("o_bank"): "hers"}
    stores = {**save.economy.stores, **{StoreId(s): put(units(n), now) for s, n in PAID.items()}}
    economy = replace(save.economy, stores=stores, cards={**save.economy.cards, HEARTH: CardState(stage=2)})
    save = replace(save, story=replace(save.story, seen=seen, states=states), economy=economy)
    for action in (SaveMix(MixId("m"), (CardShare(HEARTH, 10_000),), "m"), RunMix(PLAYER, MixId("m"))):
        done = act(save, made, now, action, save.actions)
        assert not isinstance(done, Refusal), done
        save = done.save
    save = visit(save, made, now + DAY, True).save
    assert save.economy.cards[HEARTH].stage == 3
    assert amount_in(save.economy, StoreId("stones")) < units(PAID["stones"])
    assert BeatId("B5") in save.story.seen
