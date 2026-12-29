"""Who set each mix, read from a save of before a day said so (EN81)."""
import json
from dataclasses import replace

import pytest

from ashfall_app.design.ids import CrewId
from ashfall_app.economy.state import CardShare, Day, Mix
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.save import decode, encode
from tests.game.late_save import small_save

CREW, FORAGE = CrewId("n1"), CardId("n1_forage")
START = Mix(MixId("n1_forage.1"), "", (CardShare(FORAGE, 10_000),))
CHANGED = replace(START, parts=(CardShare(FORAGE, 9000),))
OWN = replace(START, id=MixId("mine"))


@pytest.mark.parametrize(("mix", "given"), [(START, True), (CHANGED, False), (OWN, False)], ids=["its start", "changed", "another"])
def test_only_the_crews_unchanged_start_is_the_storys(mix: Mix, given: bool) -> None:
    save = small_save()
    kept = replace(save, economy=replace(save.economy, mixes=(mix,), days={CREW: Day(mix.id), CrewId("n2"): Day(mix.id)}))
    doc = json.loads(encode(kept))
    for day in doc["economy"]["days"].values():
        del day["given"]
    days = decode(json.dumps(doc)).economy.days
    assert days == {CREW: Day(mix.id, given=given), CrewId("n2"): Day(mix.id)}


def test_what_a_save_says_itself_stands() -> None:
    save = small_save()
    kept = replace(save, economy=replace(save.economy, mixes=(START,), days={CREW: Day(START.id)}))
    assert decode(encode(kept)) == kept
