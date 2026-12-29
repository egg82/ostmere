"""edits.as_sent, the one place every test player's SaveMix passes through (playthrough.Player.decide), on the casting
contract's fixture world: t_b holds t_b_chop in the town mix, and it retires after the cast. Ids are the fixture's."""
import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

from ashfall_app.engine import BP, CardId, CardShare, Mix, SaveMix, decide
from ashfall_app.engine.mixes.mixes import flatten_shares
from ashfall_app.engine.mixes.mixruns import running_town_mix
from tests.rules.play.edits import as_sent

CONTRACT = Path(__file__).resolve().parents[2] / "engine_contract"


def world(name: str, folder: str) -> ModuleType:
    """`<folder>/<name>.py` of the engine contract suite as a module (kept in sys.modules, so a second load is the first)."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, CONTRACT / folder / f"{name}.py")
    assert spec is not None and spec.loader is not None, name
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


casting = world("casting_world", "casting")
RETIRE_CHOP = ('[[triggers]]\nid = "t_retire_chop"\nwhen = { test = "after_time", value = 207 }\n'
               'outcome = { unlocks = [{ unlock_kind = "retired", id = "t_b_chop" }] }\n\n')
CHOPS = dict(t_a_chop=1000, t_b_chop=3000, t_c_chop=1000, t_m_chop=1000)
CHOP, TURNED = CardShare(CardId("t_b_chop"), BP), CardShare(CardId("t_a_chop"), 500)
"""t_b_chop as the town mix holds it: t_b's only card, worked whole; and t_a_chop turned by a move."""


def scene(tmp_path: Path, retired: bool):
    r = casting.rules_of(tmp_path, withheld=("t_b_haul",), extra=RETIRE_CHOP * retired)
    s = casting.at(r, CHOPS)
    town = running_town_mix(s, r)
    assert town is not None and CHOP in flatten_shares(s.mixes, town.id)
    return r, s, town


def turned(town: Mix, *extra: CardShare) -> SaveMix:
    """The town mix with t_a_chop turned, every other share as saved, then `extra`."""
    kept = tuple(c for c in town.components if not (isinstance(c, CardShare) and c.card in {"t_a_chop", *(e.card for e in extra)}))
    return SaveMix(Mix(town.id, (*kept, TURNED, *extra)))


def test_a_retired_card_the_saved_town_mix_carried_is_left_out_of_the_save(tmp_path: Path):
    """A move copying the saved town mix carries t_b_chop at its saved share; once it has retired the save is sent
    without it and the engine takes it. The control: unretired, the same move is sent as it is."""
    for retired in (False, True):
        r, s, town = scene(tmp_path, retired)
        verb = turned(town)
        sent = as_sent(s, r, verb)
        assert (sent == verb) is not retired
        assert isinstance(sent, SaveMix) and (CHOP in sent.mix.components) is not retired
        after = decide(s, r, s.time, sent)
        assert TURNED in flatten_shares(after.mixes, town.id)


def test_a_move_that_sets_a_retired_cards_share_fails_naming_the_mix(tmp_path: Path):
    """The page's editor never shows a retired card, so a move giving t_b_chop a new share is a player bug, failed here.
    The control: unretired, it is sent as it is."""
    r, s, town = scene(tmp_path, retired=False)
    verb = turned(town, CardShare(CardId("t_b_chop"), 2500))
    assert as_sent(s, r, verb) == verb
    r, s, town = scene(tmp_path, retired=True)
    with pytest.raises(AssertionError, match="sets completed cards"):
        as_sent(s, r, turned(town, CardShare(CardId("t_b_chop"), 2500)))


def test_a_save_that_changes_nothing_but_the_retired_cards_is_sent_without_them(tmp_path: Path):
    """The town mix saved again as it stands is sent without t_b_chop: the page's editor saves it so, once, and the
    saved mix then holds no completed card (a policy's first save after a retirement does this on day fifty-one's typical
    route). The control: unretired, it is sent as it is."""
    r, s, town = scene(tmp_path, retired=False)
    again = SaveMix(town)
    assert as_sent(s, r, again) == again
    r, s, town = scene(tmp_path, retired=True)
    without = SaveMix(Mix(town.id, tuple(c for c in town.components if c != CHOP)))
    assert as_sent(s, r, SaveMix(town)) == without
    assert as_sent(s, r, without) == without
