"""An order card at_least on the store a staged build takes, tapping that build, loads: one order covers every stage
(engine design/orders/order-card-staged-build.txt, "ORDER CARD ON A STAGED BUILD"). The build is day four's three-stage shed;
the order card is a test chapter of its own merged onto the session's shipped opening, so the whole content is checked
with it and no shipped chapter is merged again. The control that must fail taps a card that does not take the store."""
from pathlib import Path

import pytest

from ashfall_app.engine import CardId
from ashfall_app.rules.schema import Opening, merge_chapters

ORDER = """version = 1

[[order_cards]]
store = "damp_wood"
tap_card = "{card}"
when = {{ test = "at_least", subject_kind = "store", id = "damp_wood", value = 12, release = 6 }}
"""


def loaded(shipped_opening: Opening, tmp_path: Path, card: str) -> Opening:
    assert not [oc for oc in shipped_opening.order_cards if oc.tap_card == CardId("woodshed")]
    path = tmp_path / "order.toml"
    path.write_text(ORDER.format(card=card))
    return merge_chapters(shipped_opening, (path,))


def test_an_at_least_order_card_taps_a_three_stage_build(shipped_opening: Opening, tmp_path: Path):
    o = loaded(shipped_opening, tmp_path, "woodshed")
    shed = next(c for c in o.cards if c.id == "woodshed")
    assert shed.cap == 3
    assert [(oc.tap_card, oc.when.test) for oc in o.order_cards if oc.store == "damp_wood"
            and oc.tap_card == CardId("woodshed")] == [("woodshed", "at_least")]


def test_an_at_least_order_card_on_a_card_that_does_not_take_the_store_fails(shipped_opening: Opening, tmp_path: Path):
    with pytest.raises(Exception, match="does not take damp_wood"):
        loaded(shipped_opening, tmp_path, "forage")
