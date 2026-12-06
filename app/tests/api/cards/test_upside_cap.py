"""A card's upside {cap} is the cap of the first store the card makes (CardInfo.makes, StoreInfo.cap), read from the served
content: the weave-wattle upside names the wattle store's cap, and a changed cap is served changed."""
from ashfall_app.api.service import Game
from ashfall_app.rules.schema import Opening
from ashfall_app.saves.ruleset import ruleset


def served(o: Opening) -> tuple[str, int, int]:
    content = Game(o, ruleset(o, "test", 1)).content()
    card = next(c for c in content.card_infos if c.card == "weave_wattle")
    store = next(s for s in content.store_infos if s.store == card.makes[0])
    return card.makes[0], store.cap, content.scales.quantity_per_item


def test_the_weave_wattle_upside_reads_the_wattle_stores_cap(shipped_opening: Opening):
    store, cap, per_item = served(shipped_opening)
    assert store == "wattle"
    assert cap == next(s.cap_items for s in shipped_opening.stores if s.id == "wattle") * per_item


def test_a_planted_cap_change_is_served_changed(shipped_opening: Opening):
    _, cap, per_item = served(shipped_opening)
    planted = shipped_opening.model_copy(update={"stores": [
        s.model_copy(update={"cap_items": s.cap_items + 7}) if s.id == "wattle" else s for s in shipped_opening.stores]})
    assert served(planted)[1] == cap + 7 * per_item
