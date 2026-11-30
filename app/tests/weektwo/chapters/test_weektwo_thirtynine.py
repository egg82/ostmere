"""Day thirty-nine's checks on its played routes (docs/design/weeks/week-six-plan.md, items 7, 9, 12 and 16; verdicts.py):
each push route plays from B28's visit through B29 and night 42 to X15's, week six's last chapter; SL45, X11, X12,
SL46, X13, A48, B29, O-first-iron and X14 land before X15, with the tier opened, the notable and the skilled joined and
the second role cast on a lane the first role does not hold; O-first-iron and Lucy's last job are answered both ways
across the routes; every chip shown has a cure, none opening before its chip; the babysitter ends level with the
whenever player; and typical's save at day thirty-eight's end, written under the rules without day thirty-nine, loads
under today's and plays on with nobody deciding. The bands and the rhythm are the readouts' and the shared band checks'.
The edge check is day forty-three's. Ids only (CLAUDE.md, "Never spoil the owner")."""
import pytest

from ashfall_app.engine import AnswerOffer, Unlock, UnlockKind
from ashfall_app.engine.loop.work import completions
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weekfive import spans
from tests.weekfive.reads import cast_lane
from tests.weektwo import weeksix as w6
from tests.weektwo.rebased import Rebased, fired, rules38
from tests.weektwo.routes import THIRTY_NINE_PUSH_ROUTES, built_in_b

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
B29_GIVES = (Unlock(UnlockKind.FEATURE, "esteem"), Unlock(UnlockKind.FEATURE, "forge_lit"),
             Unlock(UnlockKind.JOINED, "n26"), Unlock(UnlockKind.JOINED, "n29"), Unlock(UnlockKind.JOINED, "n30"))
"""What B29's outcome opens and who it brings in."""
IRON = {"o_first_iron_pins": w6.IRON_PINS, "o_first_iron_gate": w6.IRON_GATE}


def test_a_save_from_day_thirty_eights_end_loads_under_day_thirty_nine_and_plays_on(rebased_thirtyeight: Rebased):
    r = rebased_thirtyeight
    assert fired(r.before, rules38(), "t_b28"), "the replay under day thirty-eight's rules reached B28"
    assert all(fired(r.later, rules3(), t) for t in ("t_laid_up", "t_burners_trade")), "the mending ran on from B28"
    assert not fired(r.later, rules3(), "t_b29"), "t_b29 waits on A48, which nobody tapped"


@pytest.mark.parametrize("thirtynine_route", built_in_b("thirtynine", THIRTY_NINE_PUSH_ROUTES), indirect=True)
def test_the_route_plays_day_thirty_nine_to_x15(thirtynine_route: Route):
    name, p = thirtynine_route
    assert p.stop_beat() == "X15" and "X15" in p.seen_at, f"{name} saw X15"
    assert {"SL45", "X11", "X12", "SL46", "X13", "A48", "B29", "O-first-iron", "X14"} <= set(p.landed_at), name
    assert completions(p.save, p.rules, w6.BIND_FORGE) == 1, name
    assert all(u in p.save.unlocked for u in B29_GIVES), f"{name}: B29's tier and joins"


@pytest.mark.parametrize("thirtynine_route", THIRTY_NINE_PUSH_ROUTES, indirect=True)
def test_the_second_role_is_cast_on_a_lane_the_first_does_not_hold(thirtynine_route: Route):
    name, p = thirtynine_route
    smith, tracker = cast_lane(p.save, p.rules, "smith"), cast_lane(p.save, p.rules, "tracker")
    assert smith is not None and tracker is not None and smith != tracker, (name, smith, tracker)


def test_typical_and_sharp_answer_the_first_iron_and_the_water_each_way():
    assert {str(w6.FIRST_IRON.answers[r]) for r in ("typical", "sharp")} == {"o_first_iron_pins", "o_first_iron_gate"}
    assert {str(w6.water(r)[1]) for r in ("typical", "sharp")} == {"j_tracker_water_yes", "j_tracker_water_no"}


@pytest.mark.parametrize("thirtynine_route", ("typical", "sharp"), indirect=True)
def test_the_route_answers_the_first_iron_and_the_water_its_way(thirtynine_route: Route):
    name, p = thirtynine_route
    given = {(str(v.offer), str(v.answer)) for _, _, v in p.decisions if isinstance(v, AnswerOffer)}
    answer = str(w6.FIRST_IRON.answers[name])
    assert ("o_first_iron", answer) in given, name
    assert completions(p.save, p.rules, IRON[answer]) == 1, f"{name}: the answer's iron was forged"
    assert all(completions(p.save, p.rules, c) == 0 for a, c in IRON.items() if a != answer), name
    offer, water = w6.water(name)
    if (str(offer), str(water)) in given:
        assert completions(p.save, p.rules, w6.CARRY_WATER) == (0 if str(water).endswith("_no") else 1), name


@pytest.mark.parametrize("thirtynine_route", ["typical"], indirect=True)
def test_no_cure_of_the_laid_up_chip_opens_before_it(thirtynine_route: Route):
    """Week-six plan item 11: the laid-up chip's cures, on the hands and the town's lanes, open no earlier than it."""
    _, p = thirtynine_route
    pairs = [(w6.MENDING.chip, c) for c in spans.cures_of(p.rules, w6.MENDING.chip)]
    assert len(pairs) > 1, "the laid-up chip has cures on the hands and on the town's lanes"
    assert spans.cure_order((s for s, _ in p.history), pairs) == []


def test_every_chip_shown_in_day_thirty_nine_has_a_cure(thirtynine_cures: list[str]):
    assert thirtynine_cures == []


def test_the_babysitter_ends_level_across_day_thirty_nine(two_am_thirtynine_run: tuple[Measured, Measured]):
    assert compare(*two_am_thirtynine_run) == []
