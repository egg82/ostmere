"""The rebase's step 5 (`_reshape`, engine design/savefile/saves-across-releases.txt, "Rebase", invariants 49 and 50) taken
on its own output, before step 6 resolves the instant: the golden saves test only what the whole rebase returns, and
step 6 repairs a plant in how `unlocked`, `xp` or `fired` is carried over. The expected values come from the saved text
itself (read without the rebase), so a plant in the rebase cannot move them."""
import json
from pathlib import Path

import pytest

from ashfall_app.engine import FORMAT, Save, StoreId, Unlock, UnlockKind
from ashfall_app.engine.loop.handlers import ignore
from ashfall_app.engine.prestige.phases import xp_ceiling
from ashfall_app.engine.savefile.codec import save_from_json
from ashfall_app.engine.savefile.manifest import read_manifest
from ashfall_app.engine.savefile.rebase import rebased
from ashfall_app.engine.unlocks.unlocks import unlock_key
from tests.saves.builds.test_golden import GOLDEN, changed_rules, text

ROOTS = StoreId("roots")
LATE = sorted((GOLDEN / f"f{FORMAT}").glob("*end*.json"))


def _shaped(path: Path) -> Save:
    return rebased(text(path), changed_rules(), ignore)[0]


@pytest.mark.parametrize("path", LATE, ids=lambda p: p.stem)
def test_the_reshaped_save_carries_unlocked_xp_and_fired_over(path: Path):
    envelope = json.loads(text(path))
    manifest, saved = read_manifest(envelope["manifest"]), save_from_json(envelope["save"])
    shaped, rules = _shaped(path), changed_rules()
    assert saved.unlocked and any(s.xp.start_value for s in saved.skills) and any(saved.fired)
    assert shaped.unlocked == tuple(sorted((u for u in saved.unlocked if u != Unlock(UnlockKind.STORE, ROOTS)), key=unlock_key))
    xp = {s.skill: s for s in saved.skills}
    assert [s.xp.start_value for s in shaped.skills] == [
        min(xp[d.id].xp.start_value, xp_ceiling(rules.curve, rules.prestige, xp[d.id].phase.phase)) if d.id in xp else 0
        for d in rules.skills]
    was = dict(zip(manifest.triggers, saved.fired))
    assert shaped.fired == tuple(was.get(t.id, False) for t in rules.triggers)
