"""The week-two routes' split move (policy.py) on the casting contract's fixture world: a person the page shows working one
card (LaneBar.sole_card) has no split to set, so a route's split for their lane is left alone; the engine would give the
card their whole time again after every save (engine/design/mixes/towns-mix.txt, "One card"). Ids are the fixture's own."""
from pathlib import Path

from ashfall_app.engine import CardId, CardShare, Mix, Rules, Save, SaveMix, decide, view
from tests.weekfive import fixtures
from tests.weektwo import policy
from tests.weektwo.policy import Split, WeekTwoKnobs, card

casting = fixtures.world("casting_world", "casting")
BY = dict(t_a_chop=1000, t_p_chop=2000, t_m_chop=5000)
KNOBS = WeekTwoKnobs(splits=(Split("t_m", (("t_m_chop", 2500),), card("t_m_chop")),))


def world(tmp_path: Path) -> Rules:
    """t_m a crew member of t_p, cast as the lead at CAST_AT, with one role card t_m_lead the cast unlocks."""
    gives = ', unlocks = [{ unlock_kind = "card", id = "t_m_lead" }]'
    return casting.rules_of(tmp_path, crew=True, extra=casting.role_cards("lead"), cast_extra=gives)


def share(s: Save, card_id: str) -> int | None:
    return next((c.share_bp for m in s.mixes if m.id == casting.TOWN for c in m.components
                 if isinstance(c, CardShare) and c.card == card_id), None)


def test_a_split_for_a_person_working_one_card_is_not_saved(tmp_path: Path):
    """The control is the moment before the cast, when t_m's chop holds 5000 and the split's 2500 is saved; once the player
    has given the role card a share after it, taking the role up, that save drops the role card and sends t_m back to the
    crew, so the route saving it would undo the role the player gave and the cast card put it back at every glance."""
    r = world(tmp_path)
    before = casting.at(r, BY, casting.CAST_AT - 5)
    assert policy.move(view(before, r), before, r, KNOBS) is not None
    cast = casting.at(r, BY, casting.CAST_AT + 100)
    town = next(m for m in cast.mixes if m.id == casting.TOWN)
    after = decide(cast, r, cast.time, SaveMix(Mix(town.id, (*town.components, CardShare(CardId("t_m_lead"), 2500)))))
    assert next(b.sole_card for b in view(after, r).lanes if b.lane == "t_m") == "t_m_lead"
    town = next(m for m in after.mixes if m.id == casting.TOWN)
    kept = (c for c in town.components if isinstance(c, CardShare) and c.card != "t_m_lead")
    split = (*kept, CardShare(CardId("t_m_chop"), 2500))
    resaved = decide(after, r, after.time, SaveMix(Mix(town.id, split)))
    assert share(resaved, "t_m_lead") is None and share(resaved, "t_m_chop") == 2500
    assert next(b.own_split for b in view(resaved, r).lanes if b.lane == "t_m") is False
    assert policy.move(view(after, r), after, r, KNOBS) is None


def test_a_split_saved_after_a_card_in_the_mix_retired_leaves_that_card_out(tmp_path: Path):
    """t_b, cast as the lead, holds t_b_chop in the town mix and no other card to run; it retires after the cast and the
    mix keeps it, idle. A split for t_a saves the mix again as the page edits it, t_b_chop left out: the engine refuses
    a saved mix holding a completed card. The control: with no retirement the same split keeps t_b_chop."""
    retire = ('[[triggers]]\nid = "t_retire_chop"\nwhen = { test = "after_time", value = 207 }\n'
              'outcome = { unlocks = [{ unlock_kind = "retired", id = "t_b_chop" }] }\n\n')
    knobs = WeekTwoKnobs(splits=(Split("t_a", (("t_a_chop", 7500), ("t_a_haul", 2500)), card("t_a_haul")),))
    chops = dict(t_a_chop=1000, t_b_chop=3000, t_c_chop=1000, t_m_chop=1000)
    for retired in (False, True):
        r = casting.rules_of(tmp_path, withheld=("t_b_haul",), extra=casting.role_cards("lead") + retire * retired)
        s = casting.at(r, chops)
        _, verbs = policy.move(view(s, r), s, r, knobs) or ("", ())
        assert verbs, "the split is a move"
        for verb in verbs:
            s = decide(s, r, s.time, verb)
        assert share(s, "t_a_haul") == 2500 and (share(s, "t_b_chop") is not None) is not retired
