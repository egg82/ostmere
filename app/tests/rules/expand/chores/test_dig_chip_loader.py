"""A chore whose chip lowers the digging cards' make (week-seven-plan item 2), on fixtures/chips/digchip.toml merged onto
the opening alone: a beat opens the standing that piles up the chip's store from a finite pool, so the chip is a chore
by its `chore` mark; its effects aim at the make of ore on the hands' digging card and its twin's; its two cures take a
store that sits at its cap and drain the chip's. The plants are the fixture edited, each refused by name."""
from pathlib import Path

import pytest

from ashfall_app.api.world.chip_infos import chip_infos
from ashfall_app.engine import ActionId, CardId, ChipId, FlowKind, Modifier, ModifierKind, RateRef, SourceId, StoreId
from ashfall_app.engine.cards.cure_reading import cures_chip
from ashfall_app.rules.chores import chores
from ashfall_app.rules.expand.convert import build_rules
from ashfall_app.rules.schema import OPENING, Opening, load_opening

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "chips" / "digchip.toml"
CHIP = ChipId("d_foul")
WHEN = 'when = { test = "at_least", subject_kind = "store", id = "d_damp", value = 12 }\n'
CARD_FOR_CHIP = f'\n[[order_cards]]\nstore = "d_damp"\nchip = "d_foul"\n{WHEN}tap_card = "d_fire"\n'
CARD_ON_STORE = f'\n[[order_cards]]\nstore = "d_damp"\n{WHEN}tap_card = "d_fire"\n'
TWIN_EFFECT = 'id = "d_helper_dig", flow = "make", store = "d_ore"'

PLANTS = (
    ("an order card naming the chore's chip", "order card for d_damp: answers chip d_foul, a chore", ((None, CARD_FOR_CHIP),)),
    ("an order card on the chore's store", "order card for d_damp: answers chip d_foul, a chore", ((None, CARD_ON_STORE),)),
    ("an effect on a make the digging does not have", "chip d_foul: aims at d_helper_dig's make of d_wood",
     ((TWIN_EFFECT, 'id = "d_helper_dig", flow = "make", store = "d_wood"'),)),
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


def test_a_chip_lowering_the_diggings_make_loads_as_a_chore_with_its_cures_and_no_order_card():
    o = load_with(FIXTURE)
    r = build_rules(o)
    chip = next(c for c in r.chips if c.id == CHIP)
    assert chip.effects == tuple(
        Modifier(RateRef(ActionId(card), FlowKind.MAKE, StoreId("d_ore")), ModifierKind.MUL_BP, 7500, SourceId("d_foul"))
        for card in ("d_dig", "d_helper_dig"))
    assert not [oc for oc in o.order_cards if oc.chip == CHIP or oc.store == "d_damp"]
    assert [c for c in ("d_fire", "d_helper_fire") if cures_chip(r, CardId(c), CHIP)] == ["d_fire", "d_helper_fire"]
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
