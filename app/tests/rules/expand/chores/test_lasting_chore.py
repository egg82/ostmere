"""A lasting chore, a store drained and a leave, on a beat's clock (week-seven-plan item 7), on fixtures/chips/lastingchore.toml
merged onto the opening alone: a hidden clock store and a standing on a long pool making the chip's store; a chip that
halves one walk's make while it shows and has three cures (two taking a store an uncapped maker fills, one a held store)
and no order card; two beats that read the clock alone, one starting a drain of a store and one a leave that stops its
eating standing and unlocks the feature a place's map stamp changes on. The held store stands in for item 6's: nothing
makes, draws or decays it but its cure. Each plant is the fixture edited so a check goes red, run as that check."""
from collections.abc import Callable
from pathlib import Path

import pytest

from ashfall_app.api.world.chip_infos import chip_infos
from ashfall_app.engine import (
    QUANTITY_SCALE as Q, AtLeast, CardId, ChipId, Order, Rules, Save, SetOrders, StoreId, StoreValue, TapCard, Unlock,
    UnlockKind, advance, decide, new_save, value_at, view,
)
from ashfall_app.engine.cards.cure_reading import cures_chip
from ashfall_app.rules.schema import OPENING, Opening, load_opening, to_rules

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "chips" / "lastingchore.toml"
H = 3600
START = H
FIRST = START + 24 * H
"""The chip's store climbs half an item an hour from the start, so the chip first shows 24 hours in."""
DRAIN_AT, LEAVE_AT = START + 30 * H, START + 44 * H
CHIP, DRAINED, COLD = ChipId("k_frozen"), Unlock(UnlockKind.FEATURE, "k_drained"), Unlock(UnlockKind.FEATURE, "k_cold")
CURES = {"k_warm": (600, 12), "k_p2_warm": (2400, 12), "k_carry": (600, 24)}
"""Each cure's bar in seconds and the most it drains."""
ICE = StoreId("k_ice")
WHEN = AtLeast(StoreValue(ICE), 12 * Q, 12 * Q)


def edited(tmp_path: Path, *edits: tuple[str, str]) -> Path:
    text = FIXTURE.read_text()
    for old, new in edits:
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    return path


def loaded(path: Path) -> tuple[Opening, Rules]:
    o = load_opening(OPENING, (path,))
    return o, to_rules(o)


def amount(s: Save, store: str) -> float:
    return value_at(next(x.segment for x in s.stores if x.store == store), s.time) / Q


def at(r: Rules, t: int, s: Save | None = None) -> Save:
    return advance(s or new_save(r), r, t)


def running(r: Rules) -> Save:
    """Every cure running: a rule on the chip's level taps each, written just after the chip's first showing."""
    s = at(r, FIRST + 60)
    return decide(s, r, FIRST + 60, SetOrders(tuple(Order(WHEN, TapCard(CardId(c))) for c in CURES)))


def shown(r: Rules, t: int) -> bool:
    return CHIP in view(at(r, t), r).chips


def stones(r: Rules, t: int) -> float:
    return amount(at(r, t), "k_stone")


def first_held(base: Save, r: Rules, unlock: Unlock, hi: int) -> int:
    """The first second `unlock` is held, from a save at which it is not and by `hi` it is."""
    assert unlock not in base.unlocked and unlock in at(r, hi, base).unlocked
    lo = base.time
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if unlock in at(r, mid, base).unlocked else (mid, hi)
    return hi


def check_beats_land_together(path: Path) -> None:
    r = loaded(path)[1]
    for save in (at(r, FIRST + 60), running(r)):
        assert first_held(save, r, DRAINED, LEAVE_AT + H) == DRAIN_AT
        assert first_held(save, r, COLD, LEAVE_AT + H) == LEAVE_AT


def check_the_chip_while_its_store_holds(path: Path) -> None:
    r = loaded(path)[1]
    assert not shown(r, FIRST - 60) and shown(r, FIRST + 60) and shown(r, FIRST + 20 * H)
    assert stones(r, FIRST - H) - stones(r, FIRST - 2 * H) == pytest.approx(2)
    assert stones(r, FIRST + 2 * H) - stones(r, FIRST + H) == pytest.approx(1), "half a make while the chip shows"


def taken(r: Rules, cure: str, t: int) -> tuple[Save, int]:
    """A save with `cure` taken at `t`, and when its bar fills. A ruled lane's card is set by a rule alone: one written
    and cleared at once leaves the one task running."""
    s = at(r, t)
    if cure == "k_p2_warm":
        s = decide(decide(s, r, t, SetOrders((Order(WHEN, TapCard(CardId(cure))),))), r, t, SetOrders(()))
        return s, t + CURES[cure][0]
    s = decide(s, r, t, TapCard(CardId(cure)))
    done = next(c.completes_at for c in view(s, r).cards if c.card == cure)
    assert done is not None
    return s, done


def check_each_cure_shortens_it_by_its_drain(path: Path) -> None:
    r = loaded(path)[1]
    tapped = FIRST + 22 * H
    for cure, (_, drain) in CURES.items():
        s, done = taken(r, cure, tapped)
        grown = amount(at(r, tapped), "k_ice") + 0.5 * (done - tapped) / H
        after = amount(at(r, done, s), "k_ice")
        assert after == pytest.approx(max(0.0, grown - drain), abs=0.1), cure
        assert CHIP not in view(at(r, done, s), r).chips, cure
        back = done + round((12 - after) * 2 * H)
        assert CHIP not in view(at(r, back - 120, s), r).chips, cure
        assert CHIP in view(at(r, back + 120, s), r).chips, cure


def check_the_drain_reads_the_clock(path: Path) -> None:
    r = loaded(path)[1]
    for save in (at(r, FIRST + 60), running(r)):
        assert amount(at(r, DRAIN_AT - 1, save), "k_post") == 20
        assert amount(at(r, DRAIN_AT + H, save), "k_post") == 0


def check_the_leave(path: Path) -> None:
    r = loaded(path)[1]
    for save in (at(r, FIRST + 60), running(r)):
        b, a = at(r, LEAVE_AT - 1, save), at(r, LEAVE_AT, save)
        vb, va = view(b, r), view(a, r)
        assert "k_p1" in [x.lane for x in vb.lanes] and "k_p1_work" in [c.card for c in vb.cards]
        assert "k_p1" not in [x.lane for x in va.lanes]
        assert "k_p1_work" not in [c.card for c in (*va.cards, *va.completed)]
        assert "k_p1_eats" in [x.action for x in vb.standing] and "k_p1_eats" not in [x.action for x in va.standing]
        assert [c for m in a.mixes for c in m.components] == [c for m in b.mixes for c in m.components][1:]
        assert "k_p2_eats" in [x.action for x in va.standing]
        eaten = amount(a, "k_larder") - amount(at(r, LEAVE_AT + H, save), "k_larder")
        assert eaten == pytest.approx(1, abs=1e-3), "one eater left, not two"


def check_the_stamp_changes_at_the_leave(path: Path) -> None:
    o, r = loaded(path)
    change = next(p for p in o.places if p.id == "k_place").stamps[0]
    held = Unlock(UnlockKind.FEATURE, change.after.id)
    assert first_held(at(r, FIRST + 60), r, held, LEAVE_AT + H) == LEAVE_AT


CHECKS: tuple[Callable[[Path], None], ...] = (
    check_beats_land_together, check_the_chip_while_its_store_holds, check_each_cure_shortens_it_by_its_drain,
    check_the_drain_reads_the_clock, check_the_leave, check_the_stamp_changes_at_the_leave)


@pytest.mark.parametrize("check", CHECKS, ids=lambda c: c.__name__)
def test_the_fixture_passes(check: Callable[[Path], None]):
    check(FIXTURE)


def test_the_chip_is_a_chore_with_three_cures_and_no_order_card():
    o, r = loaded(FIXTURE)
    assert [c for c in CURES if cures_chip(r, CardId(c), CHIP)] == list(CURES)
    assert not [c for c in o.order_cards if c.chip == "k_frozen" or c.store == "k_ice"]
    assert [i.chore for i in chip_infos(o, r) if i.chip == CHIP] == [True], "served as a chore: the hint dot"
    cards = {str(c.id): c for c in r.cards}
    wood, held = cards["k_warm"].inputs[0].store, cards["k_carry"].inputs[0].store
    assert [a for a in r.standing if any(f.store == wood for f in a.makes) and not a.costs], "an uncapped maker"
    assert not [a for a in r.standing if any(f.store == held for f in (*a.makes, *a.costs))], "held: no maker, no draw"
    assert [i for i in o.chips if i.id == "k_frozen"][0].chore


READS_THE_CHIP = 'when = {{ test = "at_least", subject_kind = "store", id = "k_ice", value = {v} }}'
BEAT = 'when = {{ test = "at_least", subject_kind = "store", id = "k_clock", value = {v} }}'

PLANTS = (
    ("the drain beat reading the chip's store", check_beats_land_together,
     ((BEAT.format(v=30), READS_THE_CHIP.format(v=20)),)),
    ("the leave beat reading the chip's store", check_beats_land_together,
     ((BEAT.format(v=44), READS_THE_CHIP.format(v=24)),)),
    ("a chip that halves nothing", check_the_chip_while_its_store_holds, (("amount_bp = 5000", "amount_bp = 10000"),)),
    ("a cure that drains nothing", check_each_cure_shortens_it_by_its_drain,
     (('drains = [{ store = "k_ice", items = 24 }]', 'drains = [{ store = "k_ice", items = 3 }]'),)),
    ("a drain that never starts", check_the_drain_reads_the_clock,
     (('{ unlock_kind = "action", id = "k_drain" }, ', ""),)),
    ("a leave later than the clock's mark", check_the_leave, ((BEAT.format(v=44), BEAT.format(v=50)),)),
    ("a leave that leaves the eating going", check_the_leave,
     (('leaves = [{ lane = "k_p1", stops = ["k_p1_eats"] }]', 'leaves = [{ lane = "k_p1" }]'),)),
    ("a stamp changed at the drain, not the leave", check_the_stamp_changes_at_the_leave,
     (('stamps = [{ kind = "fort", after = { unlock_kind = "feature", id = "k_cold" } }]',
       'stamps = [{ kind = "fort", after = { unlock_kind = "feature", id = "k_drained" } }]'),)),
)


@pytest.mark.parametrize("plant", PLANTS, ids=lambda p: p[0])
def test_each_plant_turns_its_check_red(tmp_path: Path, plant: tuple[str, Callable[[Path], None], tuple[tuple[str, str], ...]]):
    _, check, edits = plant
    with pytest.raises(AssertionError):
        check(edited(tmp_path, *edits))
