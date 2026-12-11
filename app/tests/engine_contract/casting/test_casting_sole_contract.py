"""A cast person works their role, not their whole lane (api/contract/town/casting.txt, "The pick"): their split runs the
role's cards only, the cards whose `requires` hold the cast feature, so the one-card rule (engine/design/mixes/towns-mix.txt,
"One card") reads those alone: with one role card to run, the lane bar names it and their share of it is whole, whatever
other cards their lane holds; with two, it names none and the split stands."""
from pathlib import Path

from ashfall_app.engine import CardShare, Rules, Save, view
from casting_world import CAST_AT, TOWN, at, completions, held, kills, role_cards, rules_of

BY = dict(t_a_chop=1000, t_p_chop=2000, t_m_chop=5000)
def world(tmp_path: Path, *names: str, unlocked: tuple[str, ...] | None = None) -> Rules:
    """t_m a crew member of t_p, cast as the lead; role cards `names` on every person, the cast unlocking t_m's of
    `unlocked` (default: all of them)."""
    ids = [f"t_m_{n}" for n in (names if unlocked is None else unlocked)]
    gives = ", unlocks = [" + ", ".join(f'{{ unlock_kind = "card", id = "{c}" }}' for c in ids) + "]"
    return rules_of(tmp_path, crew=True, extra=role_cards(*names), cast_extra=gives)


def sole(s: Save, r: Rules, lane: str) -> str | None:
    return next(b.sole_card for b in view(s, r).lanes if b.lane == lane)


def share(s: Save, card: str) -> int | None:
    return next((c.share_bp for m in s.mixes if m.id == TOWN for c in m.components
                 if isinstance(c, CardShare) and c.card == card), None)


@kills(49)
def test_a_cast_person_with_one_role_card_and_other_lane_cards_works_the_role_card_whole(tmp_path: Path):
    """The control is the moment before the cast: t_m's own chop and haul are unlocked and chop holds a share, so the
    lane has other cards to run; from the cast, the role card alone is theirs."""
    r = world(tmp_path, "lead")
    before = at(r, BY, CAST_AT - 5)
    assert held(before, r) == [] and sole(before, r, "t_m") is None and share(before, "t_m_chop") == 5000
    after = at(r, BY, CAST_AT + 100)
    assert held(after, r) == ["t_m"]
    assert sole(after, r, "t_m") == "t_m_lead" and share(after, "t_m_lead") == 10000
    assert completions(after, r, "t_m_lead") > 0 and completions(after, r, "t_m_chop") == 0


@kills(48, 49)
def test_a_cast_person_with_two_role_cards_keeps_the_split_and_their_other_cards_idle(tmp_path: Path):
    """With two role cards no card is named and t_m's chop share is kept, idle; the control unlocks one of the two, and
    that one is named."""
    r = world(tmp_path, "lead", "mend")
    after = at(r, BY, CAST_AT + 100)
    assert held(after, r) == ["t_m"]
    assert sole(after, r, "t_m") is None and share(after, "t_m_chop") == 5000
    assert completions(after, r, "t_m_chop") == 0
    control = world(tmp_path, "lead", "mend", unlocked=("mend",))
    assert sole(at(control, BY, CAST_AT + 100), control, "t_m") == "t_m_mend"
