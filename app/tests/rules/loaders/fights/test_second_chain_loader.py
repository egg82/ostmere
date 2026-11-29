"""A second group threat and a second chained working beside the shipped ones (week-six-plan item 5), on
fixtures/fights/chains/second_group.toml merged after the shipped chapters: the loader takes two chain rows on two group threats,
the second working's tithe follows the same kind pair and link as the first's axes give it, its fight's losses take the
outpost's store, and a card holds its side while it runs. Each refusal is the fixture edited, beside the control that
loads."""
from pathlib import Path

import pytest

from ashfall_app.engine import (
    ActionId, Amount, CardId, ChainDef, InvalidRulesError, LineKey, SideId, StoreId, ThreatId, WhileRunning,
)
from ashfall_app.engine import QUANTITY_SCALE as Q
from ashfall_app.rules.schema import Opening, merge_chapters, to_rules

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "fights" / "chains" / "second_group.toml"


def edited(tmp_path: Path, *edits: tuple[str, str]) -> Path:
    text = FIXTURE.read_text()
    for old, new in edits:
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    return path


def load_with(shipped: Opening, path: Path) -> Opening:
    """The session's shipped opening with the fixture merged after it: only the fixture's chapter is parsed and checked."""
    return merge_chapters(shipped, (path,))


def test_two_chain_rows_on_two_group_threats_load_each_on_its_own_runner(shipped_opening: Opening) -> None:
    r = to_rules(load_with(shipped_opening, FIXTURE))
    chains = {c.id: c.chain for c in r.cards if c.chain is not None}
    assert chains[CardId("t2_jump")] == ChainDef(ActionId("t2_head_raid"), 3, (LineKey("t2_link_1"), LineKey("t2_link_next")))
    assert chains[CardId("jump_pack")].runner == ActionId("pack")
    fights = {a.id: a.fight for a in r.standing if a.fight is not None}
    groups = {t.id: t.members for t in r.threats if t.members >= 2}
    assert {fights[c.runner].threat for c in chains.values()} == {ThreatId("wolf_pack"), ThreatId("colony"), ThreatId("t2_colony")} <= set(groups)
    head = fights[ActionId("t2_head_raid")]
    assert head.loses == (Amount(StoreId("post_stores"), Q),) and head.chained == StoreId("t2_chained")
    cards = {c.id: c for c in r.cards}
    assert cards[CardId("t2_jump")].outcome == cards[CardId("jump_pack")].outcome, "the same pair, distance and link"
    assert cards[CardId("t2_torch")].while_running == (WhileRunning(SideId("t2_head"), 20000),)


@pytest.mark.parametrize("edit,message", [
    (('members = 8', 'members = 1'), "card t2_jump: chain names t2_head_raid, whose threat t2_colony is not a group"),
    (('chained = "t2_chained"', 'chained = "pack_chained"'), "action pack: chained tally store pack_chained is another tally too"),
    (('runner = "t2_head_raid"', 'runner = "t2_nobody"'), "card t2_jump: chain names t2_nobody, which is not a standing fight"),
])
def test_a_second_chain_that_cannot_be_exact_is_refused(shipped_opening: Opening, tmp_path: Path, edit: tuple[str, str],
                                                        message: str) -> None:
    with pytest.raises((ValueError, InvalidRulesError), match=message):
        to_rules(load_with(shipped_opening, edited(tmp_path, edit)))
