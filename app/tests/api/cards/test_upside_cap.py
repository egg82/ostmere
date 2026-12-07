"""A card's upside {cap} is the cap of the first store the card makes (CardInfo.makes, StoreInfo.cap), read from the served
content: the weave-wattle upside names the wattle store's cap, and a changed cap is served changed."""
from ashfall_app.rules.schema import Opening
from tests.shipped_ruleset import ShippedRuleset


def served(rules: ShippedRuleset, o: Opening) -> tuple[str, int, int]:
    """The shipped opening reuses the session's Game; a planted one builds its own."""
    content = rules.game_of(o).content()
    card = next(c for c in content.card_infos if c.card == "weave_wattle")
    store = next(s for s in content.store_infos if s.store == card.makes[0])
    return card.makes[0], store.cap, content.scales.quantity_per_item


def test_the_weave_wattle_upside_reads_the_wattle_stores_cap(shipped_opening: Opening, shipped_ruleset: ShippedRuleset):
    store, cap, per_item = served(shipped_ruleset, shipped_opening)
    assert store == "wattle"
    assert cap == next(s.cap_items for s in shipped_opening.stores if s.id == "wattle") * per_item


def test_a_planted_cap_change_is_served_changed(shipped_opening: Opening, shipped_ruleset: ShippedRuleset):
    _, cap, per_item = served(shipped_ruleset, shipped_opening)
    planted = shipped_opening.model_copy(update={"stores": [
        s.model_copy(update={"cap_items": s.cap_items + 7}) if s.id == "wattle" else s for s in shipped_opening.stores]})
    assert served(shipped_ruleset, planted)[1] == cap + 7 * per_item
