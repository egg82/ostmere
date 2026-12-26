"""A rule that holds is the one that is on, or the row says why not (SC75): through the player's own actions and time going on, in the
opening and past it."""
import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import CardShare, MixRule, OnStore, Otherwise, ShareMark, Waits
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import SaveMix, SetRules
from ashfall_app.game.api import advance, view
from ashfall_app.game.save import Save
from ashfall_app.game.work import DayView
from tests.game.opening.cut_in.test_ready_starts import done
from tests.game.opening.player import catalogue
from tests.game.opening.rules.test_rule_owners_case import CATCH, SMOKED, opening
from tests.game.past_opening import past_opening

WORK, REST, NONE_OF_IT = MixId("work"), MixId("kept_rest"), MixId("empty")
HELD = OnStore(CATCH, True, ShareMark(5000), ShareMark(4000))
ALSO = OnStore(SMOKED, True, ShareMark(5000), ShareMark(4000))


def ruled(save: Save, mix: MixId, also: Waits | None) -> Save:
    """That mix on the first rule, over one for otherwise."""
    return done(save, SaveMix(WORK, (CardShare(CardId("woodcutting"), 10_000),), "w"), SaveMix(REST, (CardShare(CardId("rest"), 10_000),), "r"),
                SaveMix(NONE_OF_IT, (), "e"), SetRules(PLAYER, (MixRule(HELD, mix, also), MixRule(Otherwise(), REST))))


def free() -> Save:
    """The opening with no job of the player's in hand."""
    save = opening(9200, catch=6, smoked=4)
    assert save.economy.days[PLAYER].tap is None
    return save


def day(save: Save) -> DayView:
    return view(save, catalogue()[0]).days[0]


@pytest.mark.parametrize("also", [ALSO, None], ids=["two things", "one thing"])
def test_it_runs_over_otherwise(also: Waits | None) -> None:
    save = ruled(free(), WORK, also)
    for at in (save, advance(save, catalogue()[0], save.economy.time + 60).save):
        got = day(at)
        assert (got.on, got.running, got.holding, got.and_waits, got.passed) == (0, WORK, (0, 1), (), ())


def test_a_mix_with_no_job_holds_and_runs() -> None:
    got = day(ruled(free(), NONE_OF_IT, ALSO))
    assert (got.on, got.running, got.passed) == (0, NONE_OF_IT, ())


def test_past_the_opening_too() -> None:
    save = past_opening(free(), catalogue()[0])
    anything, also = (OnStore(store, True, ShareMark(0), ShareMark(0)) for store in list(save.economy.stores)[:2])
    got = done(save, SaveMix(WORK, (CardShare(CardId("cut_wood"), 10_000),), "w"), SaveMix(NONE_OF_IT, (), "e"),
               SetRules(PLAYER, (MixRule(anything, NONE_OF_IT, also), MixRule(anything, WORK, also), MixRule(Otherwise(), NONE_OF_IT))))
    assert (day(got).on, day(got).running, day(got).passed) == (0, NONE_OF_IT, ())
