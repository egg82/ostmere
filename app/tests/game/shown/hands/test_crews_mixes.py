"""No day but a crew's own names a mix that holds that crew's job, straight or through another mix. The player counts as their own
crew's. An old save loses such a share once as it is brought up to date, and an action that would name one is refused."""
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.design.cards import ByCrew, Crew, Member
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Fact, Op
from ashfall_app.design.effects import CrewTarget, PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER, CrewId, PersonId, StretchId
from ashfall_app.economy.state import CardShare, Day, Mix, MixRule, MixShare, Otherwise, QueuedMix, StoreAt
from ashfall_app.engine.core.ids import MixId
from ashfall_app.game.actions import Action, Refusal, RunMix, SaveMix, SetQueue, SetRules, Why
from ashfall_app.game.api import act, advance
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.story.state import CREWS_JOBS
from tests.game.shown.test_people_listed import ANN, DIG, HEARTH, SAW, WALK, game, listed, met
from tests.game.shown.test_view_small import WOOD, begun

YARD = CrewId("yard")
A, B, C = MixId("a"), MixId("b"), MixId("c")


@cache
def made() -> Catalogue:
    """SAW is the job of a crew that the player isn't in, WALK of the one they are in, and DIG is anybody's."""
    small = game(DIG, SAW, WALK)
    cards = {c: replace(small.cards[c], stretch=OPENING) for c in (DIG, SAW, WALK)}
    cards[SAW] = replace(cards[SAW], doer=ByCrew(CrewTarget(HEARTH), None))
    cards[WALK] = replace(cards[WALK], doer=ByCrew(CrewTarget(YARD), None))
    crews = tuple(Crew(crew, ALWAYS, None, (Member(PersonTarget(who), ALWAYS),), None, (), StretchId("i-0"))
                  for crew, who in ((HEARTH, ANN), (YARD, PLAYER)))
    return replace(small, cards={**small.cards, **cards}, crews=crews)


def holding(mixes: tuple[Mix, ...], days: dict[PersonId | CrewId, Day] | None = None) -> Save:
    save = up_to_date(met(begun(made()), ANN))
    return replace(save, economy=replace(save.economy, mixes=mixes, days=days or {}))


def old(save: Save) -> Save:
    """As saved by a build that didn't look for these yet."""
    since = {k: v for k, v in save.story.since.items() if k != CREWS_JOBS}
    return replace(save, story=replace(save.story, since=since))


def up_to_date(save: Save) -> Save:
    return advance(decode(encode(save)), made(), save.economy.time).save


def parts(save: Save) -> dict[MixId, tuple[CardShare | MixShare, ...]]:
    return {m.id: m.parts for m in save.economy.mixes}


def test_alone_in_a_mix_its_share_goes_to_idle() -> None:
    save = up_to_date(old(holding((Mix(A, "a", (CardShare(SAW, 10_000),)),), {PLAYER: Day(A)})))
    assert parts(save) == {A: ()} and save.economy.days[PLAYER].active == A


def test_beside_others_its_share_goes_to_them_in_proportion() -> None:
    save = up_to_date(old(holding((Mix(A, "a", (CardShare(SAW, 5_000), CardShare(DIG, 2_000), CardShare(WALK, 1_000))),))))
    assert parts(save)[A] == (CardShare(DIG, 5_334), CardShare(WALK, 2_666))


def test_a_mix_inside_another_loses_it_too() -> None:
    save = up_to_date(old(holding((Mix(A, "a", (MixShare(B, 4_000), CardShare(DIG, 6_000))),
                                   Mix(B, "b", (CardShare(SAW, 5_000), CardShare(DIG, 5_000)))), {PLAYER: Day(A)})))
    assert parts(save) == {A: (MixShare(B, 4_000), CardShare(DIG, 6_000)), B: (CardShare(DIG, 10_000),)}


@pytest.mark.parametrize("hers", [Day(A), Day(None, (MixRule(Otherwise(), A),)), Day(C)], ids=["runs", "rule", "inside"])
def test_a_mix_that_the_crews_own_day_names_stays_as_it_is(hers: Day) -> None:
    mixes = (Mix(A, "a", (CardShare(SAW, 6_000), CardShare(DIG, 4_000))), Mix(C, "c", (MixShare(A, 10_000),)))
    save = up_to_date(old(holding(mixes, {HEARTH: hers, PLAYER: Day(A)})))
    assert parts(save)[A] == mixes[0].parts


def test_it_is_dropped_once_and_a_second_load_changes_nothing() -> None:
    save = up_to_date(old(holding((Mix(A, "a", (CardShare(SAW, 5_000), CardShare(DIG, 5_000))),))))
    assert up_to_date(save) == save
    later = replace(save, economy=replace(save.economy, mixes=(Mix(B, "b", (CardShare(SAW, 10_000),)),)))
    assert parts(up_to_date(later))[B] == (CardShare(SAW, 10_000),)


def answered(save: Save, action: Action) -> Why | None:
    got = act(save, made(), save.economy.time, action, save.actions)
    return got.why if isinstance(got, Refusal) else None


def mixed(of: str, days: dict[PersonId | CrewId, Day] | None = None) -> Save:
    """A holds that job, C holds A, and B holds DIG."""
    job = {"theirs": SAW, "own": WALK}[of]
    return holding((Mix(A, "a", (CardShare(job, 10_000),)), Mix(B, "b", (CardShare(DIG, 10_000),)), Mix(C, "c", (MixShare(A, 10_000),))), days)


def puts(who: PersonId | CrewId, mix: MixId) -> list[Action]:
    queued = [SetQueue((QueuedMix(mix, StoreAt(WOOD, 100)),))] if who == PLAYER else []
    return [RunMix(who, mix), SetRules(who, (MixRule(Otherwise(), mix),)), *queued]


@pytest.mark.parametrize("mix", [A, C], ids=["straight", "inside"])
@pytest.mark.parametrize("action", [0, 1, 2], ids=["run", "rule", "queue"])
def test_no_action_puts_it_on_the_players_day(action: int, mix: MixId) -> None:
    assert answered(mixed("theirs"), puts(PLAYER, mix)[action]) == Why.NOT_OFFERED
    assert answered(mixed("own"), puts(PLAYER, mix)[action]) is None


def test_a_crews_job_goes_on_its_own_day_and_no_other_crews() -> None:
    for action in puts(HEARTH, A):
        assert answered(mixed("theirs"), action) is None
    for action in puts(YARD, A):
        assert answered(mixed("theirs"), action) == Why.NOT_OFFERED
    for action in puts(HEARTH, A):
        assert answered(mixed("own"), action) == Why.NOT_OFFERED


@pytest.mark.parametrize("edited", [B, A], ids=["the-mix", "inside-it"])
def test_a_save_of_a_mix_that_is_on_a_day_is_held_to_it(edited: MixId) -> None:
    held = {B: B, A: C}[edited]
    for job, player, hearth in ((SAW, Why.NOT_OFFERED, None), (WALK, None, Why.NOT_OFFERED)):
        action = SaveMix(edited, (CardShare(job, 10_000),))
        empty = (Mix(A, "a", ()), Mix(B, "b", ()), Mix(C, "c", (MixShare(A, 10_000),)))
        assert answered(holding(empty, {PLAYER: Day(held)}), action) == player
        assert answered(holding(empty, {HEARTH: Day(held)}), action) == hearth
        assert answered(holding(empty), action) is None


def test_what_was_there_before_refuses_nothing() -> None:
    save = mixed("theirs", {PLAYER: Day(A)})
    assert answered(save, SaveMix(A, (CardShare(SAW, 5_000),))) is None
    assert answered(save, RunMix(PLAYER, B)) is None
    assert answered(save, SetRules(PLAYER, (MixRule(Otherwise(), B),))) is None


@pytest.mark.parametrize("given", [False, True], ids=["the player's", "the story's"])
def test_whoever_stands_idle_is_marked_on_their_tile_and_their_day_and_so_is_the_player(given: bool) -> None:
    """SC72. The one job of the mix that both are on is shut, and so are those of their crews."""
    shut = replace(made(), cards={**made().cards, **{c: replace(made().cards[c], when=Atom(Fact.SEEN, "never", Op.TRUE)) for c in (DIG, SAW, WALK)}})
    day = Day(MixId("a"), given=given)
    save = met(begun(shut), ANN)
    save = replace(save, economy=replace(save.economy, mixes=(Mix(MixId("a"), "a", (CardShare(DIG, 10_000),)),), days={PLAYER: day, ANN: day}))
    view, people = listed(save, shut)
    assert people[ANN].idle is not given
    assert [d.idle for d in view.days if d.who in (PLAYER, ANN, HEARTH)] == [not given] * 2
