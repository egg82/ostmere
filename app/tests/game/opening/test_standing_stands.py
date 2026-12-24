"""A standing card stands from its first hand-hour (format.md, "Standing cards"), and from then people eat. Each save is one that a
play of the opening ends with, handed over. No standing card's stage is written by hand: the loop has to set it."""
from dataclasses import replace

from ashfall_app.design.conditions import Atom, Fact
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import CardShare, CardState
from ashfall_app.economy.stores import MEALS, amount_in, mouths, put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import RunMix, SaveMix
from ashfall_app.game.api import Done, act, advance, view
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.seen import card_looks
from ashfall_app.game.work import CardChange
from tests.economy.small import HOUR
from tests.game.opening.test_handover import PLAYS, made, pair

POT = CardId("cook_pot")


def with_the_hearth(save: Save) -> Save:
    """As the finish of the hearth's first layer leaves it, with something for the pot."""
    economy = save.economy
    stores = dict(economy.stores) | {StoreId(s): put(20 * QUANTITY_SCALE, economy.time) for s in ("roots", "meat", "meals")}
    cards = {**economy.cards, CardId("clay_hearth"): CardState(stage=1)}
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


def test_a_share_on_the_pot_stands_it_and_people_eat() -> None:
    save = with_the_hearth(pair(PLAYS[0])[1])
    assert (stage(save, POT), eating(save)) == (0, 0)
    later = advance(on(save, POT), made(), save.economy.time + HOUR).save
    assert stage(later, POT) == 1 and eating(later) > 0
    assert not facts_of(later, made(), Seam()).holds(made().cards[CardId("cook_roots")].when)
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
