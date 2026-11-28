"""The loader's refusals and acceptances for a cast (api/contract/town/casting.txt, "CASTING", "Content" and "Loader
refusals"). Written blind from that part; the plain chapter loads in every test (the control the refusal edits)."""
from pathlib import Path
from typing import Any

import pytest

from ashfall_app.engine import Unlock, UnlockKind, new_save, view

from casting_world import LEAD, PEOPLE, at, held, kills, opening_of, refused, rules_of

OTHER_OUTCOME = ('[[triggers]]\nid = "t_second"\nwhen = {{ test = "after_time", value = 400 }}\n'
                 'outcome = {{ casts = [{casts}] }}\n\n')


def second(casts: str) -> str:
    return OTHER_OUTCOME.format(casts=casts)


@kills(15)
@pytest.mark.parametrize("role, why", [("t_a", "a lane"), ("n", "a slot"), ("card", "a slot"), ("pct", "a slot")])
def test_a_role_that_is_a_lane_id_or_a_slot_the_page_fills_is_refused(tmp_path: Path, role: str, why: str):
    refused(tmp_path, rf"casts {role}, which names a lane or a slot the page fills elsewhere",
            casts=f'{{ role = "{role}", label_key = "t_role", patterns = ["{{lane}}_chop"] }}')


@kills(15)
def test_a_role_named_for_the_hands_lane_is_refused(tmp_path: Path):
    refused(tmp_path, r"casts hands, which names a lane or a slot the page fills elsewhere",
            casts='{ role = "hands", label_key = "t_role", patterns = ["{lane}_chop"] }')


@kills(16)
def test_a_role_cast_by_a_second_outcome_is_refused_naming_it(tmp_path: Path):
    refused(tmp_path, r"casts lead, which another outcome already casts", extra=second(LEAD))


@kills(16)
def test_a_role_named_twice_in_one_outcome_is_refused(tmp_path: Path):
    refused(tmp_path, r"casts lead, which another outcome already casts", casts=f"{LEAD}, {LEAD}")


@kills(17)
def test_a_pattern_that_is_no_town_cards_id_is_refused_naming_role_and_pattern(tmp_path: Path):
    refused(tmp_path, r"casts lead by \{lane\}_nothing, which is no town card's id pattern",
            casts='{ role = "lead", label_key = "t_role", patterns = ["{lane}_nothing"] }')


@kills(17)
def test_a_pattern_is_the_town_cards_id_written_exactly_so_a_lanes_own_card_id_is_no_pattern(tmp_path: Path):
    refused(tmp_path, r"casts lead by t_a_chop, which is no town card's id pattern",
            casts='{ role = "lead", label_key = "t_role", patterns = ["t_a_chop"] }')


@kills(18)
def test_a_pattern_named_twice_is_refused(tmp_path: Path):
    refused(tmp_path, r"casts lead by \{lane\}_chop twice",
            casts='{ role = "lead", label_key = "t_role", patterns = ["{lane}_chop", "{lane}_haul", "{lane}_chop"] }')


def test_a_cast_with_no_patterns_is_refused_at_the_entry(tmp_path: Path):
    refused(tmp_path, "patterns", casts='{ role = "lead", label_key = "t_role", patterns = [] }')


@kills(15)
@pytest.mark.parametrize("role", ["1lead", "le-ad", "_lead"])
def test_a_role_that_is_not_a_word_starting_with_a_letter_is_refused_naming_it(tmp_path: Path, role: str):
    refused(tmp_path, rf"casts {role}, which is not a word of letters, digits and underscores",
            casts=f'{{ role = "{role}", label_key = "t_role", patterns = ["{{lane}}_chop"] }}')


def test_an_empty_role_is_refused(tmp_path: Path):
    refused(tmp_path, "which is not a word of letters, digits and underscores", casts='{ role = "", label_key = "t_role", patterns = ["{lane}_chop"] }')


@kills(19)
def test_a_cards_outcome_may_not_cast(tmp_path: Path):
    card = ('[[cards]]\nid = "t_odd"\npresentation = "action"\nlabel_key = "t_c_chop"\nupside_key = "t_up"\nwork_s = 10\n'
            'makes = [{ store = "t_heap", items_per_hour = 2 }]\noutcome = { casts = [' + LEAD + '] }\n\n')
    refused(tmp_path, r"only a trigger's or an answer's outcome casts a role", casts=None, extra=card)


XTEXT = 't_l_x = "Here."\n'
GATE = '{ test = "at_least", subject_kind = "unlocked", unlock_kind = "feature", id = "%s", value = 1 }'


def after_cast(feature: str, key: str = "t_l_x") -> dict[str, str]:
    """A trigger gated on `feature` whose line is `key`."""
    return dict(extra=f'[[triggers]]\nid = "t_after"\nwhen = {GATE % feature}\noutcome = {{ line_keys = ["{key}"] }}\n\n',
                extra_kinds=f'{key} = "story"\n')


@kills(22)
def test_the_loader_accepts_a_cast_feature_of_a_candidate_lane_wherever_a_feature_is_read(tmp_path: Path):
    """An `unlocked` condition and a lane's later label, before the lane has joined."""
    rules_of(tmp_path, extra_text=XTEXT, **after_cast("lead_t_a"))
    later = '{ after = { unlock_kind = "feature", id = "lead_t_c" }, label_key = "t_later" }'
    rules_of(tmp_path, later=later, extra_text='t_later = "Elder"\n')


@kills(22)
@pytest.mark.parametrize("feature", ["lead_t_p", "lead_t_pot", "lead_hands", "lead_t_none", "other_t_a"])
def test_a_cast_feature_of_a_lane_that_is_not_a_single_person_is_unknown(tmp_path: Path, feature: str):
    rules_of(tmp_path, extra_text=XTEXT, **after_cast("lead_t_a"))
    with pytest.raises(ValueError):
        rules_of(tmp_path, extra_text=XTEXT, **after_cast(feature))


def test_a_role_nothing_casts_declares_no_feature(tmp_path: Path):
    with pytest.raises(ValueError):
        rules_of(tmp_path, casts=None, extra_text=XTEXT, **after_cast("lead_t_a"))


SLOT_TEXT = 't_l_x = "{lead} is here."\n'


def test_the_outcomes_own_lines_may_hold_the_slot(tmp_path: Path):
    opening_of(tmp_path, extra_text='t_l_cast = "{lead} takes it up."\n')


@kills(5, 20)
def test_a_text_elsewhere_that_holds_the_slot_is_refused_naming_key_and_slot(tmp_path: Path):
    plain = dict(extra='[[triggers]]\nid = "t_after"\nwhen = { test = "after_time", value = 400 }\n'
                       'outcome = { line_keys = ["t_l_x"] }\n\n', extra_kinds='t_l_x = "story"\n')
    opening_of(tmp_path, extra_text='t_l_x = "Nobody is here."\n', **plain)
    with pytest.raises(ValueError, match=r"text t_l_x: holds the slot \{lead\}, which can show before lead is cast \(in trigger t_after\)"):
        opening_of(tmp_path, extra_text=SLOT_TEXT, **plain)


@kills(5, 20)
def test_a_label_a_lane_takes_once_a_feature_of_the_role_is_unlocked_may_hold_the_slot(tmp_path: Path):
    later = '{ after = { unlock_kind = "feature", id = "lead_t_c" }, label_key = "t_later" }'
    opening_of(tmp_path, later=later, extra_text='t_later = "{lead} the elder"\n')
    elsewhere = '{ after = { unlock_kind = "card", id = "t_a_chop" }, label_key = "t_later" }'
    with pytest.raises(ValueError, match=r"text t_later: holds the slot \{lead\}"):
        opening_of(tmp_path, later=elsewhere, extra_text='t_later = "{lead} the elder"\n')


@kills(5, 20)
def test_a_text_gated_on_a_feature_of_the_role_may_hold_the_slot_and_one_gated_on_another_role_may_not(tmp_path: Path):
    scout = '{ role = "scout", label_key = "t_role", patterns = ["{lane}_haul"] }'
    opening_of(tmp_path, casts=f"{LEAD}, {scout}", extra_text=SLOT_TEXT, **after_cast("lead_t_a"))
    with pytest.raises(ValueError, match=r"text t_l_x: holds the slot \{lead\}"):
        opening_of(tmp_path, casts=f"{LEAD}, {scout}", extra_text=SLOT_TEXT, **after_cast("scout_t_a"))


# Case (d), an owner gated after the cast. `after_d` builds a chapter where the casting outcome unlocks `by_cast` (features
# declared in FEATS) and a trigger t_after, gated by `owner` (default: t_gift unlocked), shows the slot in t_l_x; `more` is
# more TOML (the other givers) and `plain` more text, both with and without the slot.
FEATS = "".join(f'[[features]]\nid = "t_{n}"\n\n' for n in ("gift", "gift2", "gift3", "open")) + ('[[cards]]\nid = "t_gcard"\npresentation = "action"\nlabel_key = "t_c_chop"\nupside_key = "t_up"\nwork_s = 10\n'
          'makes = [{ store = "t_heap", items_per_hour = 1 }]\n\n')
HERE = 't_l_x = "Here."\n'
MISMATCH = r"text t_l_x: holds the slot \{lead\}, which can show before lead is cast"
LATE = '{ test = "after_time", value = 100 }'


def cond(kind: str, id: str, value: int = 1, unlock_kind: str = "feature") -> str:
    ref = f'unlock_kind = "{unlock_kind}", ' if kind == "unlocked" else ""
    return f'{{ test = "at_least", subject_kind = "{kind}", {ref}id = "{id}", value = {value} }}'


def unlocks(*ids: str, kind: str = "feature") -> str:
    return "unlocks = [" + ", ".join(f'{{ unlock_kind = "{kind}", id = "{i}" }}' for i in ids) + "]"


def trigger(id: str, when: str, outcome: str) -> str:
    return f'[[triggers]]\nid = "{id}"\nwhen = {when}\noutcome = {{ {outcome} }}\n\n'


def after_d(owner: str = "", more: str = "", by_cast: tuple[str, ...] = ("t_gift",), slot: bool = True, plain: str = "",
            cast_kind: str = "feature") -> dict[str, str]:
    when = owner or cond("unlocked", "t_gift")
    return dict(cast_extra=(", " + unlocks(*by_cast, kind=cast_kind)) if by_cast else "",
                extra=FEATS + more + trigger("t_after", when, 'line_keys = ["t_l_x"]'), extra_kinds='t_l_x = "story"\n',
                extra_text=(SLOT_TEXT if slot else HERE) + plain, end_feature="t_open")


def allowed(tmp_path: Path, **kw: Any) -> None:
    opening_of(tmp_path, **after_d(**kw))


def shows_before_cast(tmp_path: Path, **kw: Any) -> None:
    """The same chapter with the slot's text made plain loads (the control); with the slot it is refused."""
    opening_of(tmp_path, **after_d(slot=False, **kw))
    with pytest.raises(ValueError, match=MISMATCH):
        opening_of(tmp_path, **after_d(**kw))


def early(*ids: str, kind: str = "feature", id: str = "t_early") -> str:
    """A trigger giving `ids` at a time that is not after the cast."""
    return trigger(id, LATE, unlocks(*ids, kind=kind))


@kills(29)
def test_a_text_of_an_owner_gated_on_an_unlock_only_the_casting_outcome_gives_may_hold_the_slot(tmp_path: Path):
    allowed(tmp_path)


@kills(23)
def test_an_unlock_given_by_a_trigger_that_is_not_gated_after_the_cast_is_not_after_it(tmp_path: Path):
    shows_before_cast(tmp_path, more=early("t_gift"))


@kills(23)
def test_every_giver_of_an_unlock_must_be_after_the_cast_not_only_one_of_them(tmp_path: Path):
    """t_gift3 is given by the owners gated on t_gift and on t_gift2 (both from the cast): after it; add one loose giver: not."""
    chain = trigger("t_mid", cond("unlocked", "t_gift"), unlocks("t_gift3")) + trigger("t_mid2", cond("unlocked", "t_gift2"), unlocks("t_gift3"))
    own = dict(owner=cond("unlocked", "t_gift3"), by_cast=("t_gift", "t_gift2"))
    allowed(tmp_path, more=chain, **own)
    shows_before_cast(tmp_path, more=chain + early("t_gift3"), **own)


@kills(24)
def test_the_reading_runs_to_a_fixed_point_through_a_chain_of_owners(tmp_path: Path):
    two = trigger("t_mid", cond("unlocked", "t_gift"), unlocks("t_gift2"))
    three = two + trigger("t_mid2", cond("unlocked", "t_gift2"), unlocks("t_gift3"))
    allowed(tmp_path, owner=cond("unlocked", "t_gift2"), more=two)
    allowed(tmp_path, owner=cond("unlocked", "t_gift3"), more=three)
    shows_before_cast(tmp_path, owner=cond("unlocked", "t_gift3"), more=three + early("t_gift2"))


@kills(25)
def test_an_unlock_the_opening_starts_with_is_never_after_the_cast(tmp_path: Path):
    r = rules_of(tmp_path)
    start = next(u.id for u in view(new_save(r), r).unlocked if u.kind == UnlockKind.CARD)
    for owner in (cond("unlocked", start, unlock_kind="card"), cond("card_count", start)):
        shows_before_cast(tmp_path, owner=owner, by_cast=(start,), cast_kind="card")


@kills(26, 33)
@pytest.mark.parametrize("kind", ["card_count", "running"])
def test_a_card_count_or_running_condition_on_a_card_unlocked_only_after_the_cast_is_after_it(tmp_path: Path, kind: str):
    own = dict(owner=cond(kind, "t_gcard"), by_cast=("t_gcard",), cast_kind="card")
    allowed(tmp_path, **own)
    shows_before_cast(tmp_path, more=early("t_gcard", kind="card"), **own)
    shows_before_cast(tmp_path, owner=cond(kind, "t_gcard"), by_cast=())


OFFER = ('[[offers]]\nid = "t_ask"\ntext_key = "t_o_ask"\ngate = %s\n\n[[offers.answers]]\nid = "t_yes"\nlabel_key = "t_a_yes"\n'
         'cost_key = "t_a_cost"\n[offers.answers.outcome]\nstores = [{ store = "t_heap", items = 1 }]\n\n[[offers.answers]]\nid = "t_no"\n'
         'label_key = "t_a_no"\ncost_key = "t_a_cost"\n[offers.answers.outcome]\nstores = [{ store = "t_heap", items = 2 }]\n\n')
OFFER_TEXT = 't_o_ask = "A question"\nt_a_yes = "Yes"\nt_a_no = "No"\nt_a_cost = "takes {d}"\n'


@kills(27)
def test_an_answered_unlock_is_after_the_cast_only_when_its_offer_is_gated_after_it(tmp_path: Path):
    owner = cond("unlocked", "t_ask", unlock_kind="answered")
    allowed(tmp_path, owner=owner, more=OFFER % cond("unlocked", "t_gift"), plain=OFFER_TEXT)
    loose = OFFER % cond("unlocked", "t_open") + early("t_open")
    shows_before_cast(tmp_path, owner=owner, more=loose, plain=OFFER_TEXT)
    shows_before_cast(tmp_path, owner=owner, more=OFFER % LATE, plain=OFFER_TEXT)


@kills(27)
def test_an_unlock_an_answers_outcome_gives_follows_its_offers_gate(tmp_path: Path):
    def offer(gate: str) -> str:
        return (OFFER % gate).replace("stores = [{ store = \"t_heap\", items = 1 }]", unlocks("t_gift2"), 1)
    own = dict(owner=cond("unlocked", "t_gift2"), plain=OFFER_TEXT)
    allowed(tmp_path, more=offer(cond("unlocked", "t_gift")), **own)
    shows_before_cast(tmp_path, more=offer(LATE), **own)


@kills(30)
def test_an_unlock_nothing_gives_is_not_after_the_cast(tmp_path: Path):
    shows_before_cast(tmp_path, owner=cond("unlocked", "t_open"))


@kills(31)
def test_the_outcome_of_another_roles_cast_is_not_the_cast_of_this_one(tmp_path: Path):
    other = trigger("t_scout", LATE, 'casts = [{ role = "scout", label_key = "t_role", patterns = ["{lane}_haul"] }], ' + unlocks("t_gift2"))
    shows_before_cast(tmp_path, owner=cond("unlocked", "t_gift2"), more=other)


@kills(32)
@pytest.mark.parametrize("giver", ["outcome", "finished"])
def test_a_card_gives_an_unlock_by_its_outcome_or_finish_and_is_an_owner_gated_after_the_cast_or_not(tmp_path: Path, giver: str):
    def card(requires: str) -> str:
        part = f"{giver} = {{ {unlocks('t_gift2')} }}"
        req = f"requires = [{requires}]\n" if requires else ""
        return (f'[[cards]]\nid = "t_giver"\npresentation = "action"\nlabel_key = "t_c_chop"\nupside_key = "t_up"\nwork_s = 10\n'
                f'cap = 1\n{req}{part}\n\n')
    own = dict(owner=cond("unlocked", "t_gift2"))
    allowed(tmp_path, more=card(cond("unlocked", "t_gift")), **own)
    shows_before_cast(tmp_path, more=card(""), **own)
    shows_before_cast(tmp_path, more=card(cond("unlocked", "t_open")), **own)


@kills(34)
def test_an_owner_gated_on_a_feature_of_the_role_counts_as_after_the_cast_for_the_next_one(tmp_path: Path):
    """(c) then (d): a trigger gated on the role's own feature gives t_gift; the text's owner is gated on t_gift."""
    gate = trigger("t_by_c", cond("unlocked", "lead_t_a"), unlocks("t_gift"))
    allowed(tmp_path, more=gate, by_cast=())


@kills(35)
@pytest.mark.parametrize("value", [0, -1])
def test_a_condition_that_needs_less_than_one_is_not_after_the_cast(tmp_path: Path, value: int):
    shows_before_cast(tmp_path, owner=cond("unlocked", "t_gift", value))


@kills(28)
def test_a_when_on_a_store_is_not_after_the_cast(tmp_path: Path):
    """A giver gated on a store (a clock) is not after the cast, and neither is an owner gated on one."""
    clock = trigger("t_clock", cond("store", "t_heap"), unlocks("t_gift2"))
    shows_before_cast(tmp_path, owner=cond("unlocked", "t_gift2"), more=clock)
    shows_before_cast(tmp_path, owner=cond("store", "t_heap"))


@kills(36)
def test_the_answers_and_the_text_of_an_offer_gated_after_the_cast_may_hold_the_slot_and_a_loose_offers_may_not(tmp_path: Path):
    both = 't_o_ask = "{lead} asks"\nt_a_yes = "{lead} agrees"\nt_a_no = "No"\nt_a_cost = "takes {d}"\n'
    opening_of(tmp_path, **after_d(more=OFFER % cond("unlocked", "t_gift"), plain=both))
    with pytest.raises(ValueError, match=r"text t_o_ask: holds the slot \{lead\}"):
        opening_of(tmp_path, **after_d(more=OFFER % LATE, plain=both))
    with pytest.raises(ValueError, match=r"text t_a_yes: holds the slot \{lead\}"):
        opening_of(tmp_path, **after_d(more=OFFER % LATE, plain=both.replace("{lead} asks", "Asks")))


@kills(37)
def test_when_no_candidate_has_joined_the_outcomes_other_unlocks_still_land_and_no_one_holds_the_role(tmp_path: Path):
    """Known gap: the cast picks no one; the unlock a text allowed by (d) waits on is given all the same."""
    r = rules_of(tmp_path, joins={p: -1 for p in PEOPLE}, **after_d())
    s = at(r, {})
    assert Unlock(UnlockKind.FEATURE, "t_gift") in view(s, r).unlocked and held(s, r) == []
