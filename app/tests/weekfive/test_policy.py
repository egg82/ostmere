"""Week five's route policies (policy.py) on fixtures: the data `later` builds from a chapter's table for each route, and the
cast notable's card put on the line by the casting contract's fixture world. Ids are the fixtures' own."""
from collections.abc import Callable
from pathlib import Path

from ashfall_app.engine import (
    BP, AfterTime, AnswerId, CardId, CardShare, ChipId, Mix, OfferId, Order, Rules, Save, SaveMix, StoreId, TapCard, Unlock, UnlockKind, decide,
    view,
)
from ashfall_app.engine.mixes.mixes import flatten_shares
from ashfall_app.engine.mixes.mixruns import running_town_mix
from tests.daythree.play.chapter import ChipRule, Keep, Later
from tests.dayone.player.policy import Move
from tests.weekfive import fixtures, policy
from tests.weekfive.policy import CastCard, RouteShare, TwoAnswer, Week
from ashfall_app.rules.schema import Opening
from tests.weektwo import weekfour as w4
from tests.weektwo.weekeight import READER
from tests.weektwo.weekfive import TRACK
from tests.weektwo.weekseven import SMITH

casting = fixtures.world("casting_world", "casting")
CHIP = ChipRule(ChipId("c1"), CardId("cure1"))
ORDER = (Unlock(UnlockKind.CARD, CardId("b1")), Order(AfterTime(0), TapCard(CardId("b1"))))


def _no_story(save: Save, rules: Rules) -> set[str]:
    return set()


WEEK = Week(
    start="Y0", stop="Y9", landed=_no_story, news=("Y1",), chips=(CHIP,),
    shares=(RouteShare(CardId("fill"), {"typical": 1500, "sharp": 2500}), RouteShare(CardId("trip2"), {"typical": 1000, "sharp": 0})),
    two_answers=(TwoAnswer(OfferId("o_two"), {"typical": AnswerId("o_two_yes"), "sharp": AnswerId("o_two_other")}),),
    order_cards=(ORDER,), arrivals=((OfferId("o_arr"), AnswerId("o_arr_stay")),),
    asks=((OfferId("o_ask"), AnswerId("o_ask_yes")),), steps=(CardId("glow"),), queued=(CardId("night"),),
    keeps=((Keep(CardId("make_input"), StoreId("input"), 5), frozenset({"sharp"})),))


def built(route: str) -> Later:
    return policy.later(w4.day_twenty_seven(route), WEEK, route)


def test_a_chapter_is_played_on_from_the_one_before():
    prev, now = w4.day_twenty_seven("typical"), built("typical")
    assert (now.start, now.stop) == ("Y0", "Y9") and now.news == ("Y1",)
    assert now.shares[:len(prev.shares)] == prev.shares and now.chip_rules[:len(prev.chip_rules)] == prev.chip_rules
    assert now.answers[:len(prev.answers)] == prev.answers and now.sinks.comforts == prev.sinks.comforts


def test_a_two_answer_offer_is_answered_each_way_across_the_routes():
    given = {r: dict(built(r).answers)[OfferId("o_two")] for r in ("typical", "sharp", "whenever")}
    assert given == {"typical": "o_two_yes", "sharp": "o_two_other", "whenever": "o_two_yes"}


def test_shares_follow_the_route_and_a_zero_share_is_not_in_the_mix():
    ours = {r: {s.card: s.share_bp for s in built(r).shares if s.card in ("fill", "trip2")} for r in ("typical", "sharp")}
    assert ours == {"typical": {"fill": 1500, "trip2": 1000}, "sharp": {"fill": 2500}}


def test_a_lazy_route_writes_no_chip_rule_and_the_others_write_it():
    assert policy.lazy("lazy") and not policy.lazy("typical") and not policy.lazy("whenever")
    assert CHIP in built("typical").chip_rules and CHIP not in built("lazy").chip_rules


def test_the_input_store_is_kept_only_by_the_routes_that_make_it():
    keeps = {r: [k for k in built(r).keeps if k.card == "make_input"] for r in ("typical", "sharp")}
    assert keeps["typical"] == [] and len(keeps["sharp"]) == 1


def test_orders_arrivals_asks_and_steps_come_through():
    now = built("typical")
    assert ORDER in now.order_cards and ((OfferId("o_arr"), AnswerId("o_arr_stay")) in now.sinks.arrivals)
    assert (OfferId("o_ask"), AnswerId("o_ask_yes")) in now.answers
    assert now.steps == (CardId("glow"),) and now.queued == (CardId("night"),)


HAUL = CastCard("lead", "{lane}_haul", {"typical": 2500, "sharp": 0})


def cast_scene(tmp_path: Path, at: int) -> tuple[Rules, Save]:
    """The casting fixture with t_b ahead on chops (the lead is cast on it), the haul card not in the town mix."""
    r = casting.rules_of(tmp_path)
    return r, casting.at(r, dict(t_a_chop=1000, t_b_chop=3000, t_c_chop=1000, t_m_chop=1000), at)


def own(route: str) -> Callable[..., Move | None]:
    return policy.cast_move((HAUL,), route)


def test_the_cast_lanes_card_is_put_in_the_mix_at_the_routes_share_once_cast(tmp_path: Path):
    r, before = cast_scene(tmp_path, casting.CAST_AT - 5)
    assert own("typical")(view(before, r), before, r) is None, "nothing is put on the line before the cast"
    r, after = cast_scene(tmp_path, casting.CAST_AT + 5)
    kind, verbs = own("typical")(view(after, r), after, r) or ("", ())
    mix = next(v.mix for v in verbs if isinstance(v, SaveMix))
    assert kind == "decision" and CardShare(CardId("t_b_haul"), 2500) in mix.components
    town = running_town_mix(after, r)
    assert town is not None and mix.id == town.id, "a card on a person's lane goes in the running town mix"
    for verb in verbs:   # the engine takes it: no mix holds the player's time and the town's together
        after = decide(after, r, after.time, verb)


def test_a_route_at_zero_share_keeps_the_card_off_the_line(tmp_path: Path):
    r, after = cast_scene(tmp_path, casting.CAST_AT + 5)
    assert own("sharp")(view(after, r), after, r) is None


def test_a_town_split_that_resets_the_cast_lane_keeps_the_cast_card_and_settles(tmp_path: Path):
    """The week-two splits save a lane's town shares whole; on the cast lane that would drop the cast card, and the cast
    move would put it back, one move each, for ever. With keep_casts the pair settles with the card on at its share."""
    r, s = cast_scene(tmp_path, casting.CAST_AT + 5)
    town = running_town_mix(s, r)
    assert town is not None
    split = SaveMix(Mix(town.id, flatten_shares(s.mixes, town.id)))

    def resets(v: object, save: Save, rules: Rules) -> Move | None:
        now = running_town_mix(save, rules)
        return None if now is not None and now == split.mix else ("decision", (split,))
    own_moves = policy.keep_casts(resets, (HAUL,), "typical")
    found: Move | None = None
    for _ in range(6):
        found = own_moves(view(s, r), s, r)
        if found is None:
            break
        for verb in found[1]:
            s = decide(s, r, s.time, verb)
    assert found is None, "the split and the cast card kept undoing each other"
    now = running_town_mix(s, r)
    assert now is not None and CardShare(CardId("t_b_haul"), 2500) in now.components


def test_a_town_mix_saved_again_as_it_stands_leaves_the_cast_lane_alone(tmp_path: Path):
    """An earlier week's move that saves the running town mix again unchanged (its shares listed in another order), with
    the cast card already on: the cast lane's other shares were scaled once to leave the card its share, keeping the card
    on scales nothing again, and the same shares in another order are no move."""
    r, s = cast_scene(tmp_path, casting.CAST_AT + 5)
    for verb in (own("typical")(view(s, r), s, r) or ("", ()))[1]:
        s = decide(s, r, s.time, verb)
    town = running_town_mix(s, r)
    assert town is not None and CardShare(CardId("t_b_haul"), 2500) in town.components
    settled = flatten_shares(s.mixes, town.id)

    def saves_again(v: object, save: Save, rules: Rules) -> Move | None:
        now = running_town_mix(save, rules)
        return None if now is None else ("decision", (SaveMix(Mix(now.id, flatten_shares(save.mixes, now.id)[::-1])),))
    found = policy.keep_casts(saves_again, (HAUL,), "typical")(view(s, r), s, r)
    assert found is None, f"keeping the cast card on moved the town mix: {found}"
    assert flatten_shares(s.mixes, town.id) == settled



def test_a_town_mix_saved_again_leaves_a_cast_card_its_person_works_whole_alone(tmp_path: Path):
    """t_m cast as the lead with one role card, which the cast move puts on the line and so takes the role up: the page
    shows them working it (LaneBar.sole_card) and the engine gives it their whole time after any save (the control: a save
    at the route's share comes back whole). Keeping the cast card on at the route's share would be saved again at every
    glance, so a town mix saved again as it stands is no move."""
    gives = ', unlocks = [{ unlock_kind = "card", id = "t_m_lead" }]'
    r = casting.rules_of(tmp_path, crew=True, extra=casting.role_cards("lead"), cast_extra=gives)
    s = casting.at(r, dict(t_a_chop=1000, t_p_chop=2000, t_m_chop=5000), casting.CAST_AT + 100)
    lead = CastCard("lead", "{lane}_lead", {"typical": 2500})
    _, verbs = policy.cast_move((lead,), "typical")(view(s, r), s, r) or ("", ())
    for verb in verbs:
        s = decide(s, r, s.time, verb)
    assert next(b.sole_card for b in view(s, r).lanes if b.lane == "t_m") == "t_m_lead"
    town = running_town_mix(s, r)
    assert town is not None and CardShare(CardId("t_m_lead"), BP) in town.components
    resaved = decide(s, r, s.time, SaveMix(policy.with_share(Mix(town.id, flatten_shares(s.mixes, town.id)), r,
                                                             CardId("t_m_lead"), "t_m", 2500)))
    assert running_town_mix(resaved, r) == town

    def saves_again(v: object, save: Save, rules: Rules) -> Move | None:
        now = running_town_mix(save, rules)
        return None if now is None else ("decision", (SaveMix(Mix(now.id, flatten_shares(save.mixes, now.id))),))
    found = policy.keep_casts(saves_again, (lead,), "typical")(view(s, r), s, r)
    assert found is None, f"the cast card's share was saved over its person's whole time: {found}"


def test_a_candidate_not_cast_left_working_one_card_is_not_taken_off_the_line(tmp_path: Path):
    """t_a holds only t_a_chop and t_b is cast as the lead. Before the cast t_a's chop is a count the cast reads, and a
    route holding the card on t_b takes it off t_a's line (the control: that is a move). After the cast t_a's split holds
    one card (LaneBar.sole_card) and the engine gives it their whole time after any save (the control: a save at 0 comes
    back whole), so taking it off would be saved again at every glance: neither the cast move nor a town mix saved again
    as it stands is a move."""
    r = casting.rules_of(tmp_path, withheld=("t_a_haul",))
    chops = dict(t_a_chop=1000, t_b_chop=3000, t_c_chop=1000, t_m_chop=1000)
    chop = CastCard("lead", "{lane}_chop", {"typical": 2500}, {"typical": "t_b", "sharp": "t_a"})
    before = casting.at(r, chops, casting.CAST_AT - 5)
    _, verbs = policy.cast_move((chop,), "typical")(view(before, r), before, r) or ("", ())
    assert CardShare(CardId("t_a_chop"), 0) in next(v.mix for v in verbs if isinstance(v, SaveMix)).components
    s = casting.at(r, chops)
    assert casting.held(s, r) == ["t_b"]
    assert next(b.sole_card for b in view(s, r).lanes if b.lane == "t_a") == "t_a_chop"
    town = running_town_mix(s, r)
    assert town is not None
    off = decide(s, r, s.time, SaveMix(policy.without(Mix(town.id, flatten_shares(s.mixes, town.id)), frozenset({CardId("t_a_chop")}))))
    assert CardShare(CardId("t_a_chop"), BP) in flatten_shares(off.mixes, town.id)
    found = policy.cast_move((chop,), "typical")(view(s, r), s, r)
    assert found is None, f"the card its person works whole was taken off the line: {found}"

    def saves_again(v: object, save: Save, rules: Rules) -> Move | None:
        now = running_town_mix(save, rules)
        return None if now is None else ("decision", (SaveMix(Mix(now.id, flatten_shares(save.mixes, now.id))),))
    own_moves = policy.keep_casts(saves_again, (chop,), "typical")
    for _ in range(6):
        found = own_moves(view(s, r), s, r)
        if found is None:
            break
        for verb in found[1]:
            s = decide(s, r, s.time, verb)
    assert found is None, f"the card its person works whole kept being saved at no share: {found}"
    assert CardShare(CardId("t_a_chop"), BP) in flatten_shares(s.mixes, town.id)


def test_each_cast_card_waits_on_a_line_the_outcome_casting_its_role_writes(shipped_opening: Opening):
    """A route puts the person to the role when the line naming them fires (CastCard.line): a key no outcome casting the
    role writes would leave the card off for good."""
    writes = {c.role: set(t.outcome.line_keys) for t in shipped_opening.triggers for c in t.outcome.casts}
    for c in (TRACK, SMITH, READER):
        assert c.line in writes.get(c.role, set()), (c.role, c.line)


def test_a_cast_card_with_a_line_is_held_once_a_fired_trigger_wrote_that_line(tmp_path: Path):
    """The cast trigger writes t_l_cast: the card naming it is held on the cast lane from the cast, as one naming no line
    is; one naming a line nothing has written is held nowhere, and before the cast neither is."""
    r = casting.rules_of(tmp_path, extra_text='t_l_cast = "cast"\n')
    before, s = casting.at(r, dict(t_a_chop=6000), casting.CAST_AT - 5), casting.at(r, dict(t_a_chop=6000))
    lane = casting.held(s, r)[0]
    cards = [CastCard("lead", "{lane}_chop", {"typical": 2500}, line=x) for x in (None, "t_l_cast", "t_l_t_a")]
    assert [policy.held_lane(c, before, r, "typical") for c in cards] == [None, None, None]
    assert [policy.held_lane(c, s, r, "typical") for c in cards] == [lane, lane, None]


RETIRE_CHOP = ('[[triggers]]\nid = "t_retire_chop"\nwhen = { test = "after_time", value = 207 }\n'
               'outcome = { unlocks = [{ unlock_kind = "retired", id = "t_b_chop" }] }\n\n')


def test_a_card_retired_in_the_town_mix_is_left_out_when_the_role_card_is_put_in(tmp_path: Path):
    """t_b, cast as the lead, holds t_b_chop in the town mix and no other card to run; it retires after the cast, so the
    engine serves it as completed and the mix keeps it, idle. Putting the role card in saves the mix as the page edits it,
    the retired card left out: the engine refuses a saved mix holding a completed card. The control: with no retirement
    the same move keeps t_b_chop, scaled to leave the role card its share."""
    gives = ', unlocks = [{ unlock_kind = "card", id = "t_b_lead" }]'
    chops = dict(t_a_chop=1000, t_b_chop=3000, t_c_chop=1000, t_m_chop=1000)
    lead = CastCard("lead", "{lane}_lead", {"typical": 2500})
    found: dict[bool, Mix] = {}
    for retired in (False, True):
        r = casting.rules_of(tmp_path, withheld=("t_b_haul",), extra=casting.role_cards("lead") + RETIRE_CHOP * retired,
                             cast_extra=gives)
        s = casting.at(r, chops)
        assert casting.held(s, r) == ["t_b"]
        assert any(c.card == "t_b_chop" for c in view(s, r).completed) is retired
        _, verbs = policy.cast_move((lead,), "typical")(view(s, r), s, r) or ("", ())
        found[retired] = next(v.mix for v in verbs if isinstance(v, SaveMix))
        for verb in verbs:
            s = decide(s, r, s.time, verb)
        assert next(b.sole_card for b in view(s, r).lanes if b.lane == "t_b") == "t_b_lead", "the role is taken up"
    assert CardShare(CardId("t_b_chop"), 7500) in found[False].components
    assert not any(isinstance(c, CardShare) and c.card == "t_b_chop" for c in found[True].components)


def test_a_cast_card_retired_in_the_town_mix_is_not_kept_on_when_an_earlier_move_saves_the_mix(tmp_path: Path):
    """t_b, cast as the lead, holds the cast card t_b_chop in the town mix and no other card to run; it retires after the
    cast and the mix keeps it, idle, so t_b works no card and keep_casts reads their lane as one to hold the card on. An
    earlier week's move saves the mix again as the page edits it (t_b_chop left out, t_a_chop turned): keep_casts must
    not put the retired card back at the route's share, which the engine refuses. The control: with no retirement the
    same move keeps t_b_chop in the mix."""
    chop = CastCard("lead", "{lane}_chop", {"typical": 2500})
    found: dict[bool, Mix] = {}
    for retired in (False, True):
        r = casting.rules_of(tmp_path, withheld=("t_b_haul",), extra=RETIRE_CHOP * retired)
        s = casting.at(r, dict(t_a_chop=1000, t_b_chop=3000, t_c_chop=1000, t_m_chop=1000))
        assert casting.held(s, r) == ["t_b"]

        def turns_t_a(v: object, save: Save, rules: Rules) -> Move | None:
            now = running_town_mix(save, rules)
            assert now is not None
            edited = policy.as_edited(save, rules, flatten_shares(save.mixes, now.id))
            return "decision", (SaveMix(Mix(now.id, tuple(CardShare(c.card, 500) if c.card == "t_a_chop" else c
                                                          for c in edited))),)
        _, verbs = policy.keep_casts(turns_t_a, (chop,), "typical")(view(s, r), s, r) or ("", ())
        found[retired] = next(v.mix for v in verbs if isinstance(v, SaveMix))
        for verb in verbs:
            s = decide(s, r, s.time, verb)
        assert CardShare(CardId("t_a_chop"), 500) in flatten_shares(s.mixes, found[retired].id)
    assert any(isinstance(c, CardShare) and c.card == "t_b_chop" for c in found[False].components)
    assert not any(isinstance(c, CardShare) and c.card == "t_b_chop" for c in found[True].components)
