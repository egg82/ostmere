"""A mix taken off a person who had no row of their own leaves none behind: an empty row would be silent, and hours later the town would
hold less than where nothing was ever set (EN81)."""
from pathlib import Path

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PersonId
from ashfall_app.economy.state import CardShare
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import Action, Refusal, RunMix, SaveMix
from ashfall_app.game.api import act, advance
from ashfall_app.game.save import Save, decode
from tests.design.design_sheets import compiled

LATER = 6 * 3_600


@pytest.fixture(scope="module")
def made() -> Catalogue:
    return compiled()


def test_a_mix_taken_off_leaves_the_town_as_it_was(made: Catalogue) -> None:
    start = decode((Path(__file__).parent / "bridge-late.save").read_text())
    who, mix = PersonId("lucy"), MixId("probe")

    def done(save: Save, action: Action) -> Save:
        got = act(save, made, save.economy.time, action, save.actions)
        assert not isinstance(got, Refusal), got
        return got.save

    never = done(start, SaveMix(mix, (CardShare(CardId("cut_wood"), 10_000),)))
    on = done(never, RunMix(who, mix))
    off = done(on, RunMix(who, None))
    assert who not in off.economy.days
    later = [advance(s, made, s.economy.time + LATER).save.economy.stores for s in (never, off, on)]
    assert later[0] == later[1] != later[2]
