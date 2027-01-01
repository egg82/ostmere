"""Where i-0's own records put the player, from the first second on: never in a bed before there is a roof over it."""
from collections.abc import Collection
from fractions import Fraction
from typing import Any

import pytest

from ashfall_app.design.conditions import Fact
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.limits.floors import backings_now
from ashfall_app.economy.loop import Asks
from ashfall_app.economy.plan import NIGHTFALL
from ashfall_app.economy.shares import Worker
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.calendar import Calendar
from ashfall_app.game.drawn import Layer, Light
from ashfall_app.game.town import town_light
from ashfall_app.game.town.now import now_of
from ashfall_app.story.steps import begin
from tests.design.design_sheets import compiled
from tests.economy.small import Played, counted, leaves
from tests.economy.test_split_spans import FACTS
from tests.economy.towns import holding
from tests.town import sheets

UP = {"stage__stand_up": 3, "done__stand_up": True}
LIT = UP | {"done__strike_fire": True}


def player(state: dict[str, Any], light: Light, monkeypatch: pytest.MonkeyPatch,
           running: Collection[str] = ()) -> list[tuple[str | None, int, int]]:
    monkeypatch.setattr(sheets, "STRETCHES", ("i-0",))
    held: dict[str, Any] = {f"state__{card}_running": True for card in running}
    seen = sheets.look(compiled(), light=light, running={"player": running}, state__player_is="town", **state, **held)
    assert seen is not None
    return [(f.pose, f.x, f.y) for f in seen.figures if f.person == "player"]


@pytest.mark.parametrize("light", [Light.DARK, Light.DAY, Light.DUSK, Light.NIGHT])
@pytest.mark.parametrize(("state", "stands"), [({}, ("first_lying", 56, 152)), (UP, ("stood_up", 56, 152))])
def test_until_the_fire_is_lit_the_player_is_where_they_lay(state: dict[str, Any], stands: tuple[str, int, int], light: Light,
                                                            monkeypatch: pytest.MonkeyPatch) -> None:
    assert player(state, light, monkeypatch) == [stands]


@pytest.mark.parametrize("light", [Light.DARK, Light.DAY])
@pytest.mark.parametrize(("pushes", "drawn"), [(1, "on_arm"), (2, "on_knees")])
def test_each_push_of_getting_up_is_drawn(pushes: int, drawn: str, light: Light, monkeypatch: pytest.MonkeyPatch) -> None:
    assert player({"stage__stand_up": pushes}, light, monkeypatch) == [(drawn, 56, 152)]


STOOL = LIT | {"done__make_stool": True}
GIVEN = STOOL | {"done__give_stool": True}


@pytest.mark.parametrize("roof", [{}, {"stage__build_lean_to": 1, "done__build_lean_to": True}])
@pytest.mark.parametrize(("state", "idle"), [
    (LIT, ("by_fire", 196, 236)), (STOOL, ("on_stool", 358, 262)), (GIVEN, ("by_fire_stool_away", 230, 280))])
def test_with_nothing_in_hand_they_sit_on_the_stool_only_while_its_theirs(state: dict[str, Any], idle: tuple[str, int, int],
                                                                          roof: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    """Ruling 538: by the fire before there is one, and at the edge of the light once it is given away."""
    assert player(state | roof, Light.DAY, monkeypatch) == [idle]


@pytest.mark.parametrize("state", [LIT, STOOL, GIVEN])
def test_by_night_they_sleep_under_the_ruins_roof_until_there_is_a_lean_to(state: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    built = state | {"stage__build_lean_to": 1, "done__build_lean_to": True}
    assert [[(x, y) for _, x, y in player(s, Light.NIGHT, monkeypatch)] for s in (state, built)] == [[(56, 152)], [(38, 247)]]
    assert [[pose for pose, _, _ in player(s, Light.NIGHT, monkeypatch)] for s in (state, built)] == [["first_lying"], ["asleep"]]


@pytest.mark.parametrize("light", [Light.DARK, Light.DUSK])
@pytest.mark.parametrize("state", [LIT, STOOL, GIVEN])
def test_they_are_up_in_the_dark_and_at_dusk_as_by_day(state: dict[str, Any], light: Light, monkeypatch: pytest.MonkeyPatch) -> None:
    """Ruling 547a."""
    built = state | {"stage__build_lean_to": 1, "done__build_lean_to": True}
    assert player(built, light, monkeypatch) == player(built, Light.DAY, monkeypatch) != player(built, Light.NIGHT, monkeypatch)


BUILT_LEAN_TO = {"stage__build_lean_to": 1, "done__build_lean_to": True}
LOOKED = LIT | BUILT_LEAN_TO
ROOMED = GIVEN | {"done__make_room": True}
AT_WORK = [
    pytest.param(UP, "gather_wood", ("carrying", 261, 171), id="gathering"),
    pytest.param(LIT, "woodcutting", ("carrying", 261, 171), id="cutting"),
    pytest.param(UP, "scavenge_opening", ("picking", 384, 160), id="scavenging"),
    pytest.param(LIT, "forage", ("picking", 384, 160), id="foraging"),
    pytest.param(UP, "rest", ("against_wall", 91, 162), id="resting"),
    pytest.param(UP, "clear_spot", ("kneeling_work", 282, 246), id="clearing"),
    pytest.param(LIT, "knap_edge", ("knapping", 196, 236), id="knapping"),
    pytest.param(STOOL, "knap_edge", ("knapping_seated", 358, 262), id="knapping-on-the-stool"),
    pytest.param(LIT, "roast_roots", ("roasting", 196, 236), id="roasting"),
    pytest.param(STOOL, "roast_roots", ("roasting_seated", 358, 262), id="roasting-on-the-stool"),
    pytest.param(GIVEN, "roast_roots", ("roasting", 196, 236), id="roasting-once-the-stool-is-given"),
    pytest.param(LIT, "read_by_fire", ("reading", 196, 236), id="reading"),
    pytest.param(STOOL, "read_by_fire", ("reading_seated", 358, 262), id="reading-on-the-stool"),
    pytest.param(LIT, "sit_up", ("sitting_up_low", 196, 236), id="sitting-up"),
    pytest.param(STOOL, "sit_up", ("sitting_up", 358, 262), id="sitting-up-on-the-stool"),
    pytest.param(LIT, "look_out", ("looking_out", 306, 157), id="looking-out"),
    pytest.param(LIT, "set_snare", ("snaring", 428, 244), id="snaring"),
    pytest.param(LOOKED, "build_lean_to", ("building", 78, 256), id="lean-to"),
    pytest.param(LOOKED, "build_larder", ("building", 158, 204), id="larder"),
    pytest.param(LOOKED, "build_smoke_rack", ("building", 136, 301), id="smoke-rack"),
    pytest.param(ROOMED, "build_shelter", ("building", 478, 352), id="shelter"),
    pytest.param(ROOMED, "build_woodstack", ("building", 400, 162), id="woodstack"),
    pytest.param(STOOL, "give_stool", ("giving", 398, 265), id="giving-the-stool"),
]


@pytest.mark.parametrize("light", [Light.DAY, Light.DUSK, Light.NIGHT])
@pytest.mark.parametrize(("state", "card", "there"), AT_WORK)
def test_while_a_card_runs_the_player_is_at_the_work(state: dict[str, Any], card: str, there: tuple[str, int, int], light: Light,
                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    """By night too, as today's figure is: ruling 538 puts them to bed with nothing in hand and says nothing of a card running."""
    assert player(state, light, monkeypatch, (card,)) == [there]


@pytest.mark.parametrize(("cards", "there"), [
    (("gather_wood", "scavenge_opening"), ("picking", 384, 160)), (("scavenge_opening", "woodcutting"), ("carrying", 261, 171)),
    (("woodcutting", "forage"), ("picking", 384, 160)), (("give_stool", "build_shelter"), ("building", 478, 352)),
    (("build_lean_to", "give_stool"), ("giving", 398, 265))])
def test_of_two_cards_in_hand_the_pose_is_of_the_one_whose_spot_they_are_at(cards: tuple[str, ...], there: tuple[str, int, int],
                                                                            monkeypatch: pytest.MonkeyPatch) -> None:
    assert player(STOOL | {"done__make_room": True}, Light.DAY, monkeypatch, cards) == [there]


OPENED = {(Fact.DONE, "search_coat"): True, (Fact.DONE, "knap_edge"): True, (Fact.SEEN, "t_hungry"): True}


@pytest.mark.parametrize("card", ["gather_wood", "forage", "woodcutting"])
def test_a_card_on_its_mix_turn_takes_the_player_to_it(card: str, monkeypatch: pytest.MonkeyPatch) -> None:
    made = compiled()
    mixed = (Worker(((PLAYER, Fraction(1)),), ({CardId(card): Fraction(1)},)),)
    loop = Played(holding(), made, {**FACTS, **OPENED}, Asks(lambda _: mixed, backings_now, leaves))
    hands = now_of(made, begin(made), loop.now()).running[PLAYER]
    assert card in hands and counted(loop, f"{card}_running") is True
    at = {"gather_wood": ("carrying", 261, 171), "forage": ("picking", 384, 160), "woodcutting": ("carrying", 261, 171)}
    assert player(LIT, Light.DAY, monkeypatch, hands) == [at[card]]


NOON, NINE = 7 * 3_600, 16 * 3_600
"""After a dawn at five."""
STORY = (("done__look_around", Light.COLD), ("done__strike_fire", Light.DAY), ("seen__t_settled", Light.DUSK), ("seen__t_nightfall", Light.NIGHT), ("seen__t_morning", Light.DAY),
         ("seen__t_dusk_2", Light.DUSK), ("seen__t_night_2", Light.NIGHT), ("seen__t_morning_3", Light.DAY))
"""What each step of the opening leaves the light at (ruling 547a)."""


def lit(after_dawn: int, **known: Any) -> Light:
    made, dawn = compiled(), 50_000
    return town_light(made, sheets.facts(made, **known), Calendar(first_dawn=dawn, dawns=1), dawn + after_dawn)


@pytest.mark.parametrize("begun", [NOON, NINE])
def test_the_opening_is_lit_by_its_story_whatever_the_hour(begun: int) -> None:
    steps = [dict.fromkeys((name for name, _ in STORY[:n]), True) for n in range(len(STORY) + 1)]
    assert [lit(begun, **known) for known in steps] == [Light.DARK, *(light for _, light in STORY)]


@pytest.mark.parametrize(("after_dawn", "clock"), [(0, Light.DAY), (NIGHTFALL, Light.NIGHT)])
def test_after_the_opening_it_is_lit_by_the_clock(after_dawn: int, clock: Light) -> None:
    assert lit(after_dawn, state__cart_news=True) is clock



@pytest.mark.parametrize("light", [Light.DAY, Light.NIGHT])
@pytest.mark.parametrize("news", [{}, {"state__cart_news": True}], ids=["both_open", "opening_over"])
def test_the_player_is_still_there_once_the_opening_is_over(news: dict[str, Any], light: Light, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sheets, "STRETCHES", ("i-0", "i-1"))
    seen = sheets.look(compiled(), light=light, state__player_is="town", done__build_lean_to=True, **LIT, **news)
    assert seen is not None
    assert [f.person for f in seen.figures].count(PLAYER) == 1


@pytest.mark.parametrize("backed", [False, True])
@pytest.mark.parametrize(("evening", "light", "state"), [(False, Light.DUSK, "fire"), (True, Light.DUSK, "evening"), (True, Light.NIGHT, "evening")])
def test_the_fire_lights_more_once_the_evening_is_over_and_not_as_dusk_begins(evening: bool, light: Light, state: str, backed: bool,
                                                                              monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sheets, "STRETCHES", ("i-0",))
    known: dict[str, Any] = LIT | {"seen__t_settled": True, "done__evening": evening, "done__build_fireback": backed}
    seen = sheets.look(compiled(), light=light, state__player_is="town", **known)
    assert seen is not None
    want = {"fire": "backed", "evening": "evening_backed"}[state] if backed else state
    assert [p.state for p in seen.pieces if p.piece == "fire_light"] == [want]


DUSKED = LIT | {"done__evening": True, "seen__t_settled": True}


@pytest.mark.parametrize(("state", "light", "there"), [
    (LIT, Light.DAY, False), (DUSKED, Light.DUSK, True), (DUSKED | {"seen__t_nightfall": True}, Light.NIGHT, True),
    (DUSKED | {"seen__t_nightfall": True, "seen__t_morning": True}, Light.MORNING, False),
    (DUSKED | {"seen__t_morning": True, "seen__t_dusk_2": True, "seen__t_night_2": True}, Light.NIGHT, False)])
def test_the_grounds_glow_and_the_light_on_the_ridge_are_there_from_the_first_dusk_until_its_morning(state: dict[str, Any], light: Light, there: bool,
                                                                               monkeypatch: pytest.MonkeyPatch) -> None:
    """Both lie in the ground's light, under the wash, and what glows itself is laid once more over the night."""
    monkeypatch.setattr(sheets, "STRETCHES", ("i-0",))
    seen = sheets.look(compiled(), light=light, state__player_is="town", **state)
    assert seen is not None
    for piece in ("crack_glow", "ridge_light"):
        assert [p.layer for p in seen.pieces if p.piece == piece] == ([Layer.GROUND_LIGHT, Layer.FLAME] if there else []), piece


@pytest.mark.parametrize("roof", [{}, {"stage__build_lean_to": 1, "done__build_lean_to": True}])
@pytest.mark.parametrize("state", [LIT, STOOL, GIVEN])
def test_by_night_hands_with_work_are_where_they_are_by_day(state: dict[str, Any], roof: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    """Ruling 1147: a job with no record of its own is still a job."""
    by_night, by_day = (player(state | roof, light, monkeypatch, ("weave_wattle",)) for light in (Light.NIGHT, Light.DAY))
    assert by_night == by_day != player(state | roof, Light.NIGHT, monkeypatch)
