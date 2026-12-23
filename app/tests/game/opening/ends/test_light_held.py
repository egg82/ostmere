"""At the hand-over the light doesn't jump (ruling 547a): it stays as the story left it until the clock's next dawn or nightfall."""
from collections.abc import Iterable
from dataclasses import replace

import pytest

from ashfall_app.design.ids import BeatId, StretchId
from ashfall_app.economy.plan import NIGHTFALL
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import advance, view
from ashfall_app.game.calendar import DAY
from ashfall_app.game.drawn import Light
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.story.state import Since
from tests.game.opening.test_handover import PLAYS, before, made

MORNING, EVENING = 4 * 3_600, NIGHTFALL + 4 * 3_600
"""After a dawn: nine o'clock, both times."""
TOLD = ("t_settled", "t_nightfall", "t_morning", "t_dusk_2", "t_night_2")


def about_to_end(after_dawn: int, story: Light) -> Save:
    """A recorded play a moment before its last scene lands, its story at that light, the dawns moved so that it lands so long after one."""
    save = before(PLAYS[0], o_cart_opening="go")
    seen = (*TOLD, "t_morning_3") if story is Light.DAY else TOLD
    night = CardState(stage=20 if story is Light.DAY else 1)
    first = (save.economy.time - after_dawn - 1) % DAY + 1
    dawns = (save.economy.time - first) // DAY + 1
    ends = first + dawns * DAY - NIGHTFALL
    return replace(
        save, calendar=replace(save.calendar, first_dawn=first, dawns=dawns, days=dawns, visited_days=(dawns,)),
        economy=replace(save.economy, dusk=ends, cards={**save.economy.cards, CardId("night_2"): night}),
        story=replace(save.story, seen={**save.story.seen, **{BeatId(b): Since(0, 1) for b in seen}}))


def light(save: Save) -> Light:
    got = view(save, made()).picture
    assert got is not None
    return got.light


def lights(save: Save, hours: Iterable[int], watched: bool) -> list[Light]:
    """At each of these hours after the save's: by a visit every ten minutes, or by one that plays it all back."""
    start, out, now = save.economy.time, list[Light](), save
    for hour in hours:
        if watched:
            while now.economy.time < start + hour * 3_600:
                now = decode(encode(advance(now, made(), now.economy.time + 600).save))
        else:
            now = advance(save, made(), start + hour * 3_600).save
        assert StretchId("i-0") in now.story.ended
        out.append(light(now))
    return out


@pytest.mark.parametrize("watched", [False, True])
@pytest.mark.parametrize(("ends", "story", "want"), [
    (EVENING, Light.DAY, {1: Light.DAY, 7: Light.DAY, 8: Light.DAY, 19: Light.DAY, 20: Light.NIGHT}),
    (MORNING, Light.DAY, {1: Light.DAY, 7: Light.DAY, 8: Light.NIGHT, 19: Light.NIGHT, 20: Light.DAY}),
    (MORNING, Light.NIGHT, {1: Light.NIGHT, 7: Light.NIGHT, 8: Light.NIGHT, 19: Light.NIGHT, 20: Light.DAY}),
    (EVENING, Light.NIGHT, {1: Light.NIGHT, 7: Light.NIGHT, 8: Light.DAY, 19: Light.DAY, 20: Light.NIGHT})])
def test_the_light_holds_until_the_clocks_next_dawn_or_nightfall(ends: int, story: Light, want: dict[int, Light], watched: bool) -> None:
    save = about_to_end(ends, story)
    assert StretchId("i-0") not in save.story.ended
    assert dict(zip(want, lights(save, want, watched), strict=True)) == want
