"""A chore whose chip raises a standing's draw (week-six-plan item 2), on fixtures/chores/upkeepchip.toml merged onto the
opening alone: a beat opens the standing that makes the chip's store, so the chip is a chore only by its `chore` mark;
its effect aims at the upkeep standing's cost of the outpost's store; its two cures take a store and drain the chip's.
The plants are the fixture edited, each refused by name."""
from pathlib import Path

import pytest

from ashfall_app.api.world.chip_infos import chip_infos
from ashfall_app.engine import ActionId, CardId, ChipId, FlowKind, Modifier, ModifierKind, RateRef, SourceId, StoreId
from ashfall_app.engine.cards.cure_reading import cures_chip
from ashfall_app.rules.chores import chores
from ashfall_app.rules.expand.convert import build_rules
from ashfall_app.rules.schema import OPENING, Opening, load_opening

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "chores" / "upkeepchip.toml"
CHIP = ChipId("u_rimed")
WHEN = 'when = { test = "at_least", subject_kind = "store", id = "u_rime", value = 12 }\n'
CARD_FOR_CHIP = f'\n[[order_cards]]\nstore = "u_rime"\nchip = "u_rimed"\n{WHEN}tap_card = "u_bank"\n'
CARD_ON_STORE = f'\n[[order_cards]]\nstore = "u_rime"\n{WHEN}tap_card = "u_bank"\n'
EFFECT = 'flow = "cost", store = "u_post"'

PLANTS = (
    ("an order card naming the chore's chip", "order card for u_rime: answers chip u_rimed, a chore", ((None, CARD_FOR_CHIP),)),
    ("an order card on the chore's store", "order card for u_rime: answers chip u_rimed, a chore", ((None, CARD_ON_STORE),)),
    ("an effect on a store the standing does not draw", "chip u_rimed: aims at u_upkeep's cost of u_kept",
     ((EFFECT, 'flow = "cost", store = "u_kept"'),)),
    ("an effect on a make the standing does not have", "chip u_rimed: aims at u_upkeep's make of u_post",
     ((EFFECT, 'flow = "make", store = "u_post"'),)),
)


def edited(tmp_path: Path, *edits: tuple[str | None, str]) -> Path:
    """The fixture with each (old, new) replaced, old unique; old None appends new."""
    text = FIXTURE.read_text()
    for old, new in edits:
        if old is None:
            text += new
            continue
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    return path


def load_with(path: Path) -> Opening:
    return load_opening(OPENING, (path,))


def test_a_chip_raising_a_standings_draw_loads_as_a_chore_with_its_cures_and_no_order_card():
    o = load_with(FIXTURE)
    r = build_rules(o)
    chip = next(c for c in r.chips if c.id == CHIP)
    assert chip.effects == (Modifier(RateRef(ActionId("u_upkeep"), FlowKind.COST, StoreId("u_post")), ModifierKind.MUL_BP,
                                     15000, SourceId("u_rimed")),)
    assert not [oc for oc in o.order_cards if oc.chip == CHIP or oc.store == "u_rime"]
    assert [c for c in ("u_bank", "u_helper_bank") if cures_chip(r, CardId(c), CHIP)] == ["u_bank", "u_helper_bank"]
    assert CHIP in chores(o, r)
    assert [i.chore for i in chip_infos(o, r) if i.chip == CHIP] == [True], "served as a chore: the hint dot"


def test_without_its_mark_a_chip_whose_store_a_beat_makes_is_no_chore(tmp_path: Path):
    """The control: the standing that makes the chip's store is the beat's, not a season's turn's, so the mark is what
    makes it a chore."""
    o = load_with(edited(tmp_path, ("chore = true\n", "")))
    assert CHIP not in chores(o, build_rules(o))


@pytest.mark.parametrize("plant", PLANTS, ids=lambda p: p[0])
def test_each_plant_is_refused_with_its_message(tmp_path: Path, plant: tuple[str, str, tuple[tuple[str | None, str], ...]]):
    _, message, edits = plant
    with pytest.raises(ValueError) as caught:
        load_with(edited(tmp_path, *edits))
    assert str(caught.value).startswith(message)
