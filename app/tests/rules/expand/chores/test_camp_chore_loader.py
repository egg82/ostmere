"""A chore whose chip halves the outpost's quarry cards' make (week-eight-plan item 9), on fixtures/chips/campchore.toml
merged onto the opening alone: a beat opens the standing that piles up the chip's store from a finite pool, so the chip
is a chore by its `chore` mark; its effects aim at the make of stone on the hands' quarry card and its twin's; its two
cures take wraps that sit at their cap and drain the chip's store; nothing but the chip's store draws the finite pool
(issue #438). The plants are the fixture edited, each refused by name."""
from dataclasses import replace
from pathlib import Path

import pytest

from ashfall_app.api.world.chip_infos import chip_infos
from ashfall_app.engine import (
    ActionId, AtLeast, CardCount, CardId, ChipId, FlowKind, Modifier, ModifierKind,
    Outcome, RateRef, SourceId, StoreId, TriggerDef, TriggerId,
)
from ashfall_app.engine.cards.cure_reading import cures_chip
from ashfall_app.rules.checks.world.finite_checks import check_finite_supply
from ashfall_app.rules.chores import chores
from ashfall_app.rules.expand.convert import build_rules
from ashfall_app.rules.schema import OPENING, Opening, load_opening

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "chips" / "campchore.toml"
CHIP = ChipId("t_choked")
WHEN = 'when = { test = "at_least", subject_kind = "store", id = "t_ash", value = 12 }\n'
CARD_FOR_CHIP = f'\n[[order_cards]]\nstore = "t_ash"\nchip = "t_choked"\n{WHEN}tap_card = "t_hang"\n'
CARD_ON_STORE = f'\n[[order_cards]]\nstore = "t_ash"\n{WHEN}tap_card = "t_hang"\n'
TWIN_EFFECT = 'id = "t_road_quarry", flow = "make", store = "t_stone"'

PLANTS = (
    ("an order card naming the chore's chip", "order card for t_ash: answers chip t_choked, a chore", ((None, CARD_FOR_CHIP),)),
    ("an order card on the chore's store", "order card for t_ash: answers chip t_choked, a chore", ((None, CARD_ON_STORE),)),
    ("an effect on a make the quarry does not have", "chip t_choked: aims at t_road_quarry's make of t_wraps",
     ((TWIN_EFFECT, 'id = "t_road_quarry", flow = "make", store = "t_wraps"'),)),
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


def test_a_chip_halving_the_quarrys_make_loads_as_a_chore_with_its_cures_and_no_order_card():
    o = load_with(FIXTURE)
    r = build_rules(o)
    chip = next(c for c in r.chips if c.id == CHIP)
    assert chip.effects == tuple(
        Modifier(RateRef(ActionId(card), FlowKind.MAKE, StoreId("t_stone")), ModifierKind.MUL_BP, 5000, SourceId("t_choked"))
        for card in ("t_quarry", "t_road_quarry"))
    assert not [oc for oc in o.order_cards if oc.chip == CHIP or oc.store == "t_ash"]
    assert [c for c in ("t_hang", "t_road_hang") if cures_chip(r, CardId(c), CHIP)] == ["t_hang", "t_road_hang"]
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


def test_the_finite_pool_feeds_only_the_chips_store_so_the_finite_supply_check_passes():
    check_finite_supply(build_rules(load_with(FIXTURE)))


def test_a_card_that_needs_what_the_pool_makes_is_flagged_by_the_finite_supply_check():
    """The control: the check can fail on this fixture. A trigger counting twenty hangings needs 240 ash, and the pool
    can make 65."""
    r = build_rules(load_with(FIXTURE))
    count = TriggerDef(TriggerId("t_count"), AtLeast(CardCount(CardId("t_hang")), 20, 20), Outcome())
    capped = tuple(replace(c, cap=20) if str(c.id) == "t_hang" else c for c in r.cards)
    with pytest.raises(ValueError, match="store t_ash"):
        check_finite_supply(replace(r, cards=capped, triggers=(*r.triggers, count)))
