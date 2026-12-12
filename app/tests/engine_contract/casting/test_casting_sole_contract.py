"""A cast changes nobody's work; the player's share on a role card takes the role up (api/contract/town/casting.txt, "The
pick"). At the cast the person keeps exactly what they had, a crew member their crew and a person with their own split
that split, and their role card is offered: unlocked, at no share, in no mix. From a share above 0 on one of the role's
cards, the cards whose `requires` hold the cast feature, their split runs the role's cards only and they are in no crew,
so the one-card rule (engine/design/mixes/towns-mix.txt, "One card") reads those alone: with one role card, the lane bar
names it and their share of it is whole, whatever other cards their lane holds; with two, it names none and the split
stands."""
from pathlib import Path

from ashfall_app.engine import CardId, CardShare, Mix, Rules, Save, SaveMix, advance, decide, view
from ashfall_app.engine.mixes.mixes import flatten_shares
from casting_world import CAST_AT, LEAD, TOWN, at, completions, held, kills, role_cards, rules_of

BY = dict(t_a_chop=1000, t_p_chop=2000, t_m_chop=5000)
LATER = CAST_AT + 100


def world(tmp_path: Path, *names: str, unlocked: tuple[str, ...] | None = None, **kw: object) -> Rules:
    """t_m a crew member of t_p, cast as the lead; role cards `names` on every person, the cast unlocking t_m's of
    `unlocked` (default: all of them)."""
    ids = [f"t_m_{n}" for n in (names if unlocked is None else unlocked)]
    gives = ", unlocks = [" + ", ".join(f'{{ unlock_kind = "card", id = "{c}" }}' for c in ids) + "]"
    return rules_of(tmp_path, **{"crew": True, "extra": role_cards(*names), "cast_extra": gives, **kw})


def sole(s: Save, r: Rules, lane: str) -> str | None:
    return next(b.sole_card for b in view(s, r).lanes if b.lane == lane)


def marked(s: Save, r: Rules, lane: str) -> bool | None:
    """The person's LaneBar.own_split: true runs their own split, false leaves them to their group."""
    return next(b.own_split for b in view(s, r).lanes if b.lane == lane)


def share(s: Save, card: str) -> int | None:
    return next((c.share_bp for m in s.mixes if m.id == TOWN for c in m.components
                 if isinstance(c, CardShare) and c.card == card), None)


def given(s: Save, r: Rules, card: str, bp: int) -> Save:
    """The player saves the town mix again with `card` at `bp` and every other share as it stands."""
    kept = tuple(c for c in flatten_shares(s.mixes, TOWN) if c.card != card)
    return decide(s, r, s.time, SaveMix(Mix(TOWN, (*kept, CardShare(CardId(card), bp)))))


def offered(s: Save, r: Rules, card: str) -> bool:
    """`card` is on the page as a new job the player can run: unlocked, held by no mix, at no share and no run, and a tap
    now is ready (the client's new-job mark reads those: client/src/game/town/newjobs.ts)."""
    v = view(s, r)
    found = next((c for c in v.cards if c.card == card), None)
    in_mix = any(isinstance(c, CardShare) and c.card == card for m in s.mixes for c in m.components)
    return found is not None and not in_mix and found.share_bp == 0 and found.run is None and found.blocker is None


@kills(47)
def test_a_cast_leaves_a_crew_members_work_as_it_was_and_offers_the_role_card(tmp_path: Path):
    """t_m stays on t_p's crew: t_p's chop runs on exactly as in the control with no cast, and t_m's role card is offered,
    not run."""
    r = world(tmp_path, "lead")
    control = world(tmp_path, "lead", cast_at=LATER + 1000)
    s, c = at(r, BY, LATER), at(control, BY, LATER)
    assert held(s, r) == ["t_m"] and held(c, control) == []
    assert marked(s, r, "t_m") is False and sole(s, r, "t_m") is None
    assert completions(s, r, "t_p_chop") == completions(c, control, "t_p_chop") > 0
    assert offered(s, r, "t_m_lead") and completions(s, r, "t_m_lead") == 0
    assert flatten_shares(s.mixes, TOWN) == flatten_shares(c.mixes, TOWN)


@kills(47)
def test_a_cast_leaves_an_own_split_persons_split_as_it_was(tmp_path: Path):
    """t_a keeps their own split and leads on chops: after the cast their chop runs on as in the control with no cast, at
    the share they saved, and their role card is offered."""
    gives = ', unlocks = [{ unlock_kind = "card", id = "t_a_lead" }]'
    by = dict(t_a_chop=6000, t_b_chop=1000)
    r = rules_of(tmp_path, extra=role_cards("lead"), cast_extra=gives)
    control = rules_of(tmp_path, extra=role_cards("lead"), cast_extra=gives, cast_at=LATER + 1000)
    s, c = at(r, by, LATER), at(control, by, LATER)
    assert held(s, r) == ["t_a"]
    assert share(s, "t_a_chop") == 6000 and sole(s, r, "t_a") is None
    assert completions(s, r, "t_a_chop") == completions(c, control, "t_a_chop") > 0
    assert offered(s, r, "t_a_lead") and completions(s, r, "t_a_lead") == 0


@kills(47, 49, 50)
def test_a_share_on_the_one_role_card_takes_the_crew_member_out_to_it_whole(tmp_path: Path):
    """From the player's share on t_m's role card, t_m leaves the crew (t_p's chop, with no member left, stops) and the
    card takes all of their time, their own chop dropped from the mix. The control saves the card at 0: nothing moves."""
    r = world(tmp_path, "lead")
    s = at(r, BY, LATER)
    took = advance(given(s, r, "t_m_lead", 2500), r, LATER + 100)
    assert marked(took, r, "t_m") is True and sole(took, r, "t_m") == "t_m_lead"
    assert share(took, "t_m_lead") == 10000 and share(took, "t_m_chop") is None
    assert completions(took, r, "t_m_lead") > 0 and completions(took, r, "t_p_chop") == completions(s, r, "t_p_chop")
    kept = advance(given(s, r, "t_m_lead", 0), r, LATER + 100)
    assert marked(kept, r, "t_m") is False and sole(kept, r, "t_m") is None and share(kept, "t_m_lead") == 0
    assert completions(kept, r, "t_m_lead") == 0 and completions(kept, r, "t_p_chop") > completions(s, r, "t_p_chop")


@kills(48, 49)
def test_with_two_role_cards_a_share_on_one_keeps_the_split_and_their_other_cards_idle(tmp_path: Path):
    """With two role cards no card is named and t_m's chop share is kept, idle; the control unlocks one of the two, and
    that one is named once the player gives it a share."""
    r = world(tmp_path, "lead", "mend")
    took = advance(given(at(r, BY, LATER), r, "t_m_lead", 2500), r, LATER + 100)
    assert sole(took, r, "t_m") is None and share(took, "t_m_chop") == 5000 and share(took, "t_m_lead") == 2500
    assert completions(took, r, "t_m_chop") == 0 and completions(took, r, "t_m_lead") > 0
    control = world(tmp_path, "lead", "mend", unlocked=("mend",))
    assert sole(given(at(control, BY, LATER), control, "t_m_mend", 2500), control, "t_m") == "t_m_mend"


SECOND = ('[[triggers]]\nid = "t_second"\nwhen = { test = "after_time", value = 305 }\noutcome = { casts = [{ role = "second", '
          'label_key = "t_role", patterns = ["{lane}_chop"], lanes = ["t_a", "t_m"] }] }\n\n')
"""A second role at 305, by chops, between t_a and t_m."""


@kills(51)
def test_a_crew_member_who_took_up_a_role_no_longer_splits_the_crews_count(tmp_path: Path):
    """c and m are t_p's crew; c is cast the lead by hauls at CAST_AT (c and m tie on their halves of t_p's, c declared
    first). At 300 t_p's chop has 24 completions, and a's own chop has 18 by 305, when a second role is cast between a and
    m. With c still on the crew m counts half, 12, and a holds it; with c's share on the lead card from 300, m is the crew
    alone and counts the whole 24."""
    lead = LEAD.replace("{lane}_chop", "{lane}_haul")
    gives = ', unlocks = [{ unlock_kind = "card", id = "t_c_lead" }]'
    by = dict(t_a_chop=6000, t_p_chop=4000, t_p_haul=2000)
    r = rules_of(tmp_path, crew=True, casts=lead, cast_extra=gives, members=("t_c", "t_m"), extra=role_cards("lead") + SECOND)
    s = at(r, by, 300)
    assert held(s, r) == ["t_c"] and completions(s, r, "t_p_chop") == 24
    stayed = advance(s, r, 310)
    assert completions(stayed, r, "t_a_chop") == 18 and held(stayed, r, "second") == ["t_a"]
    took = advance(given(s, r, "t_c_lead", 2500), r, 310)
    assert completions(took, r, "t_p_chop") == 24 and held(took, r, "second") == ["t_m"]
