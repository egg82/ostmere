"""A cast crew member keeps their own split (api/contract/town/casting.txt, "The pick"), so the one-card rule
(engine/design/mixes/towns-mix.txt, "One card") reads them from the cast on: with one own card to run, the lane bar names it
and their share of it is whole; with two, it names none and the split stands."""
from pathlib import Path

from ashfall_app.engine import CardShare, Rules, Save, view
from casting_world import CAST_AT, TOWN, at, held, rules_of

BY = dict(t_a_chop=1000, t_p_chop=2000, t_m_chop=5000)


def sole(s: Save, r: Rules, lane: str) -> str | None:
    return next(b.sole_card for b in view(s, r).lanes if b.lane == lane)


def share(s: Save, card: str) -> int:
    return next(c.share_bp for m in s.mixes if m.id == TOWN for c in m.components
                if isinstance(c, CardShare) and c.card == card)


def test_a_cast_crew_member_with_one_card_to_run_works_it_whole(tmp_path: Path):
    r = rules_of(tmp_path, crew=True, withheld=("t_m_haul",))
    before = at(r, BY, CAST_AT - 5)
    assert held(before, r) == [] and sole(before, r, "t_m") is None and share(before, "t_m_chop") == 5000
    after = at(r, BY, CAST_AT + 100)
    assert held(after, r) == ["t_m"]
    assert sole(after, r, "t_m") == "t_m_chop" and share(after, "t_m_chop") == 10000


def test_a_cast_crew_member_with_two_cards_to_run_keeps_the_split(tmp_path: Path):
    r = rules_of(tmp_path, crew=True)
    after = at(r, BY, CAST_AT + 100)
    assert held(after, r) == ["t_m"]
    assert sole(after, r, "t_m") is None and share(after, "t_m_chop") == 5000
