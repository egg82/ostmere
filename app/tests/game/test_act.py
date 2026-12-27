"""`act`, from the words of its docstring and of game/actions.py."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import ByCrew, ByParty, Mark, Setting
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import On, PersonTarget
from ashfall_app.design.ids import PLAYER, BeatId, BillId, ConsumerId, CrewId, EffectId, PersonId, StateId
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import AmountMark, CardShare, MixRule, MixShare, OnStore, Otherwise, QueuedMix, ShareMark
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import AnswerId, CardId, MixId, OfferId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import (Action, ChangeSetting, DeleteMix, GiveAnswer, OrderList, PayBill, PlacePerson, Refusal, RunMix, SaveMix,
                                      SceneShown, Send, SetOrder, SetRules, SplitStore, Why)
from ashfall_app.game.api import Done, act, advance, visit
from ashfall_app.game.save import Save
from ashfall_app.story.state import Result
from tests.economy.small import DAY, HOUR, line, rate, there
from tests.game.joined import FIRST, book, job, stands, start
from tests.story.questions.asking import costs, question, reply
from tests.story.small import beat, flag, sets

WAY = StateId("way")
MINE = ByCrew(PersonTarget(PLAYER))
ASK = question("ask", answers=(reply("yes", cost=(Case(ALWAYS, costs("ore", 8)),)), reply("no", refuses=True)))
MADE = book(
    job("chore", 1, doer=MINE, stages=1, marks=(Mark(ALWAYS, sets(done=True)),)),
    job("fork", 1, when=flag("never"), settings=(Setting(WAY, (Case(ALWAYS, ("near", "deep")),)),)),
    job("plot", 1, doer=MINE, settings=(Setting(WAY, (Case(ALWAYS, ("near", "deep")),)),)),
    job("walk", 1, doer=ByParty((Case(ALWAYS, 2),), 1, (PersonId("worker"),), (), ALWAYS, ())),
    beats=(beat("built_scene", stage=("wall", 2)),), questions=(ASK,),
    states=(StateDef(WAY, StateKind.CHOICE, ("near", "deep", "shut"), "near", None),))
NOON = 9 * HOUR
A, B = MixId("a"), MixId("b")
ALL = (CardShare(CardId("chore"), 10_000),)


def opened(**stores: int) -> Save:
    """Looked in at nine hours, so the question is asked and the wall's scene has been picked."""
    return visit(start(MADE, **stores), MADE, NOON, True).save


def done(save: Save, *actions: Action, now: int = NOON) -> Save:
    for action in actions:
        got = act(save, MADE, now, action, save.actions)
        assert isinstance(got, Done), got
        assert got.save.actions == save.actions + 1
        save = got.save
    return save


def why(save: Save, action: Action, now: int = NOON) -> Why:
    got = act(save, MADE, now, action, save.actions)
    assert isinstance(got, Refusal), got
    return got.why


def read(**stores: int) -> Save:
    """And read to the end of its scene, which holds a new question back."""
    return done(opened(**stores), SceneShown(BeatId("built_scene")))


YES = GiveAnswer(OfferId("ask"), AnswerId("yes"))


def test_an_answer_is_given_and_paid_for() -> None:
    save = read(ore=10)
    after = done(save, YES)
    assert OfferId("ask") in after.story.answered and there(save.economy, "ore") - there(after.economy, "ore") == 8


def test_a_refusal_says_what_is_short_and_keeps_nothing() -> None:
    save = read()
    got = act(save, MADE, NOON, YES, save.actions)
    assert isinstance(got, Refusal) and got.why is Why.SHORT and got.short[0][0] == "ore" and got.short[0][1] > 0


def test_another_count_is_stale_and_the_last_action_again_is_done_and_changes_nothing() -> None:
    save = read(ore=10)
    after = done(save, YES)
    assert act(after, MADE, NOON + HOUR, YES, save.actions) == Done(after, (), ())
    for action, count in ((GiveAnswer(OfferId("ask"), AnswerId("no")), save.actions), (YES, 5)):
        got = act(after, MADE, NOON, action, count)
        assert isinstance(got, Refusal) and got.why is Why.STALE


def test_the_first_action_after_a_dawn_begins_a_visit_and_what_it_tells_is_kept() -> None:
    save, now = opened(), FIRST + 60
    after = done(replace(save, calendar=replace(save.calendar, last_seen=now - 60)), SaveMix(A, ALL, "a"), now=now)
    assert (after.calendar.visits, after.calendar.visited_days) == (2, (0, 1)) and after.economy.time == now


def test_a_visit_comes_first_and_its_scenes_are_told() -> None:
    got = act(start(MADE), MADE, NOON, SaveMix(A, ALL, "a"), 0)
    assert isinstance(got, Done) and [s.beat for s in got.scenes] == ["built_scene"]
    assert [e.result.finish.stage for e in got.save.page.last.ended if isinstance(e.result, Result)] == [1, 2]


def test_a_mix_is_saved_run_ruled_and_deleted() -> None:
    save = done(opened(), SaveMix(A, ALL, "first"), RunMix(PLAYER, A), Send(CardId("chore"), ()))
    assert stands(advance(save, MADE, NOON + HOUR).save, "done") is True
    save = done(save, SaveMix(B, (MixShare(A, 5_000),), "half"), SaveMix(A, ALL))
    assert [(m.id, m.name) for m in save.economy.mixes] == [("a", "first"), ("b", "half")]
    save = done(save, SetRules(PLAYER, (MixRule(OnStore(StoreId("ore"), False, AmountMark(5), AmountMark(9)), A), MixRule(Otherwise(), B))), DeleteMix(A))
    assert [r.mix for r in save.economy.days[PLAYER].rules if isinstance(r, MixRule)] == ["b"] and save.economy.days[PLAYER].active is None
    assert [(m.id, m.parts) for m in save.economy.mixes] == [("b", ())]


@pytest.mark.parametrize("action", [
    SaveMix(A, (CardShare(CardId("chore"), 10_001),), "a"), SaveMix(A, (CardShare(CardId("chore"), 0),), "a"),
    SaveMix(A, (MixShare(A, 10),), "a"), SaveMix(A, (CardShare(CardId("chore"), 1),) * 2, "a"),
    SetRules(PLAYER, (MixRule(OnStore(StoreId("ore"), True, AmountMark(5), AmountMark(9)), MixId("kept")),)),
    SetRules(PLAYER, (MixRule(OnStore(StoreId("ore"), True, ShareMark(5), ShareMark(9)), MixId("kept")),)),
    SetRules(PLAYER, (MixRule(OnStore(StoreId("ore"), False, ShareMark(5), ShareMark(10_001)), MixId("kept")),)),
    SplitStore(StoreId("ore"), ((ConsumerId("wall"), 10_001),)), SplitStore(StoreId("ore"), ((ConsumerId("wall"), 1),) * 2)])
def test_a_shape_the_page_cant_make_is_refused(action: Action) -> None:
    assert why(done(opened(), SaveMix(MixId("kept"), (), "kept")), action) is Why.BAD_SHAPE


@pytest.mark.parametrize("when", [OnStore(StoreId("ore"), False, ShareMark(2500), ShareMark(7500)), OnStore(StoreId("ore"), False, AmountMark(5), ShareMark(7500)),
                                  OnStore(StoreId("ore"), False, ShareMark(2500), AmountMark(9))])
def test_a_share_of_a_store_with_no_limit_is_refused_and_one_that_was_saved_stays(when: OnStore) -> None:
    save, rule = done(opened(), SaveMix(A, (), "a")), MixRule(when, A)
    loose = replace(MADE, effects={**MADE.effects, EffectId("loose"): replace(rate("loose", On.CAP, "ore", 0), no_cap=True)})
    asks = SetRules(PLAYER, (rule,))
    got = act(save, loose, NOON, asks, save.actions)
    assert isinstance(got, Refusal) and got.why is Why.BAD_SHAPE
    saved = done(save, asks)
    assert isinstance(act(saved, loose, NOON, SetRules(PLAYER, (rule, MixRule(Otherwise(), A))), saved.actions), Done)


SMELT, IDLE = MixId("smelt"), MixId("idle")
SMITHY = book(line("smelt", {"fat": 1}, {"ore": 3}), line("doze", {"fat": 1}))
LOOSE = replace(SMITHY, effects={**SMITHY.effects, **{EffectId(f"loose_{s}"): replace(rate(f"loose_{s}", On.CAP, s, 0), no_cap=True) for s in ("ore", "fat")}})
"""An ore an hour comes in, the mix takes three for each thing it makes, and neither store has a limit."""


@pytest.mark.parametrize("over,at,until", [(True, 20, 14), (False, 14, 18)])
def test_a_rule_on_a_store_with_no_limit_comes_on_and_lets_go_at_its_amounts(over: bool, at: int, until: int) -> None:
    """The one of the two mixes that the rule runs brings the store back from its mark, and the other takes it there."""
    when = OnStore(StoreId("ore"), over, AmountMark(units(at)), AmountMark(units(until)))
    rules = (MixRule(when, SMELT if over else IDLE), MixRule(Otherwise(), IDLE if over else SMELT))
    save = start(LOOSE, ore=0, fat=0)
    for action in (SaveMix(SMELT, (CardShare(CardId("smelt"), 10_000),), "smelt"), SaveMix(IDLE, (CardShare(CardId("doze"), 10_000),), "idle"), RunMix(PersonId("worker"), IDLE),
                   SetRules(PLAYER, rules)):
        got = act(save, LOOSE, FIRST, action, save.actions)
        assert isinstance(got, Done), got
        save = got.save
    seen: list[tuple[bool, float]] = []
    for step in range(1, 3 * 24 * 12):
        save = advance(save, LOOSE, FIRST + step * HOUR // 12).save
        held, ore = 0 in save.economy.days[PLAYER].on, float(amount_in(save.economy, StoreId("ore"))) / units(1)
        if not seen or seen[-1][0] != held:
            seen.append((held, ore))
    on = [ore for held, ore in seen[1:] if held]
    off = [ore for held, ore in seen[1:] if not held]
    assert len(on) > 1 and len(off) > 1
    assert on == pytest.approx([at] * len(on), abs=0.2) and off == pytest.approx([until] * len(off), abs=0.2)


def test_a_circle_of_mixes_is_refused() -> None:
    save = done(opened(), SaveMix(A, (), "a"), SaveMix(B, (MixShare(A, 10),), "b"))
    assert why(save, SaveMix(A, (MixShare(B, 10),))) is Why.BAD_SHAPE


@pytest.mark.parametrize("action", [
    GiveAnswer(OfferId("nobody"), AnswerId("yes")), GiveAnswer(OfferId("ask"), AnswerId("maybe")), DeleteMix(A), RunMix(PLAYER, A),
    RunMix(PersonId("nobody"), MixId("kept")), SaveMix(A, (CardShare(CardId("fork"), 10),), "a"), Send(CardId("wall"), ()),
    Send(CardId("nothing"), ()), ChangeSetting(CardId("fork"), WAY, "deep"), ChangeSetting(CardId("plot"), StateId("done"), True),
    SceneShown(BeatId("elsewhere")), SetRules(PLAYER, (MixRule(Otherwise(), A),)), SplitStore(StoreId("nothing"), ()),
    PlacePerson(PersonId("nobody"), CrewId("crew")), PayBill(BillId("line")), SetOrder(OrderList.BILL, (BillId("line"),))])
def test_what_isnt_there_is_gone(action: Action) -> None:
    assert why(done(opened(), SaveMix(MixId("kept"), (), "kept")), action) is Why.GONE


@pytest.mark.parametrize("action", [SetOrder(which, ()) for which in OrderList if which not in (OrderList.BILL, OrderList.PARTIES)])
def test_what_isnt_built_yet_is_refused_by_name(action: Action) -> None:
    assert why(opened(), action) is Why.NOT_BUILT


def test_a_setting_is_changed_and_one_that_isnt_offered_isnt() -> None:
    save = opened()
    fell = replace(save.economy, cards={**save.economy.cards, CardId("plot"): replace(state_of(save.economy, CardId("plot")), fell=frozenset({WAY}))})
    after = done(replace(save, economy=fell), ChangeSetting(CardId("plot"), WAY, "deep"))
    assert stands(after, "way") == "deep" and state_of(after.economy, CardId("plot")).fell == frozenset()
    assert why(save, ChangeSetting(CardId("plot"), WAY, "shut")) is Why.NOT_OFFERED


def test_a_card_that_waits_for_its_tap_starts_at_that_instant() -> None:
    save = opened()
    assert state_of(save.economy, CardId("chore")).work is None
    after = done(save, Send(CardId("chore"), ()))
    assert state_of(after.economy, CardId("chore")).work is not None
    assert [entry.times for entry in done(after, Send(CardId("chore"), ())).economy.orders.queue if not isinstance(entry, QueuedMix)] == [2], "one step more"


def test_a_scene_read_to_its_end_isnt_shown_again() -> None:
    save = opened()
    assert [s.beat for s in save.story.unshown] == ["built_scene"] and not done(save, SceneShown(BeatId("built_scene"))).story.unshown


def test_a_store_is_split() -> None:
    after = done(opened(), SplitStore(StoreId("dry_wood"), ((ConsumerId("burn"), 7_000),)))
    assert after.economy.orders.splits == {"dry_wood": {"burn": 7_000}}


def test_cut_by_actions_the_days_go_on_the_same() -> None:
    """A save that has been acted on is still the same wherever time is cut."""
    save = done(opened(), SaveMix(A, ALL, "a"), RunMix(PLAYER, A), Send(CardId("chore"), ()))
    cut = save
    for at in (NOON + 1, NOON + HOUR, FIRST - 1, FIRST, FIRST + DAY):
        cut = advance(cut, MADE, at).save
    assert cut == advance(save, MADE, FIRST + DAY).save




def test_a_question_waits_for_the_end_of_the_scene_before_it() -> None:
    assert why(opened(ore=10), YES) is Why.GONE
