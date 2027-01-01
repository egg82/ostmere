"""The player's rules over the hand-over (SC75): each stays in its place and theirs, and one whose need, store or job ended with the opening says which."""
from dataclasses import replace

from ashfall_app.design.ids import PLAYER, PersonId, StateId
from ashfall_app.economy.needs.rules_over import Gone
from ashfall_app.economy.state import CardShare, Day, Mix, MixRule, NeedIs, Rule, TapRule
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import Refusal, SetRules, Why
from ashfall_app.game.api import Done, act, advance, view
from ashfall_app.game.save import Save, decode, encode
from tests.game.opening.test_handover import CREW, LUCY, at_most, before, made, over

ROOTS, COLD, HUNGRY = at_most("roots", 500, 900), NeedIs(StateId("cold")), NeedIs(StateId("hungry"))
LAST = Mix(MixId("last"), "Mine", (CardShare(CardId("smoke_catch"), 10_000),))
"""Its one job ends with the opening."""
HOUR = 3_600


def tap(card: str) -> TapRule:
    return TapRule(ROOTS, CardId(card))


RULES: tuple[Rule, ...] = (
    TapRule(COLD, CardId("forage")), TapRule(at_most("flint", 5, 9), CardId("forage")), tap("smoke_catch"), MixRule(ROOTS, LAST.id),
    TapRule(ROOTS, CardId("forage"), HUNGRY), TapRule(at_most("flint", 5, 9), CardId("smoke_catch"), COLD), tap("forage"),
    TapRule(at_most("catch", 5, 9), CardId("woodcutting"), at_most("smoked", 1, 4)))
WHY = ((0, Gone.NEED), (1, Gone.STORE), (2, Gone.JOB), (3, Gone.JOB), (4, Gone.NEED), (5, Gone.NEED))


def handed() -> Save:
    was = before("base")
    day = Day(None, RULES, on=(1, 2, 3, 4, 5, 6), made=(0, 2, 5, 7))
    return over(replace(was, economy=replace(was.economy, mixes=(*was.economy.mixes, LAST), days={PLAYER: day, CREW: day})))


def rules_of(save: Save, who: PersonId = PLAYER) -> tuple[Rule, ...]:
    return save.economy.days[who].rules


def asked(save: Save, rules: tuple[Rule, ...]) -> Done | Refusal:
    return act(save, made(), save.economy.time, SetRules(PLAYER, rules), 0)


def test_rules_that_are_over_keep_their_places_run_nothing_and_are_taken_back() -> None:
    save = handed()
    for who in (PLAYER, LUCY):
        assert len(rules_of(save, who)) == len(RULES) and save.economy.days[who].made == (0, 2, 5, 7), who
    day = view(save, made()).days[0]
    assert day.rules_over == WHY
    assert not {n for n, _ in WHY} & {*day.passed, *day.holding}
    assert 6 in day.holding
    assert rules_of(save)[7] == TapRule(at_most("meat", 5, 9), CardId("cut_wood"), at_most("smoked_strips", 1, 4))
    assert decode(encode(save)) == save

    start = save.economy.time
    away, here = advance(save, made(), start + 8 * HOUR).save, save
    for n in range(1, 4):
        here = advance(here, made(), start + 2 * n * HOUR - n).save
    here = advance(here, made(), start + 8 * HOUR).save
    assert not {n for n, _ in WHY} & {*away.economy.days[PLAYER].on, *away.economy.days[PLAYER].and_on}
    assert away.economy == here.economy and away.story == here.story and view(away, made()).days[0].rules_over == WHY

    rules = rules_of(save)
    assert isinstance(asked(save, rules), Done) and isinstance(asked(save, rules[::-1]), Done)
    flint = at_most("flint", 5, 9)
    for one in (TapRule(flint, CardId("smoke_catch")), TapRule(ROOTS, CardId("smoke_catch"), COLD), TapRule(flint, CardId("dig_roots"), COLD)):
        assert isinstance(asked(save, (*rules[:5], one, *rules[6:])), Done), one
    assert asked(save, (*rules, TapRule(NeedIs(StateId("wet")), CardId("dig_roots")))) == Refusal(Why.BAD_SHAPE)
