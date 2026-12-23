"""The seasons on the real catalogue, by id only (EN63)."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact
from ashfall_app.design.ids import BeatId, StateId
from ashfall_app.story import seasons
from ashfall_app.story.state import Season, SeasonClock, Since
from tests.story.small import look, names
from tests.story.test_story_real import at

SIGN, NEEDS, TURN = BeatId("ulric_sign"), BeatId("copy_fails"), BeatId("still_turn")
COUNTED_ELSEWHERE = {"I1", "clear_in", "fog_turn", "still_in", "turn_drift"}
"""Scenes that turn a season and name no sign's days in their own `when`."""


def test_every_scene_that_turns_a_season_is_found_with_its_count(made: Catalogue) -> None:
    turning = {b.id for b in made.beats.values() if seasons.SEASON in b.sets}
    counted = {beat.id for beat, _ in seasons.counts(made)}
    assert len(turning) > 10 and turning - counted == COUNTED_ELSEWHERE


def test_a_count_missed_waits_a_day_and_one_kept_does_not(made: Catalogue) -> None:
    beat, order = made.beats[TURN], {s.id: s.order for s in made.stretches}
    alone = replace(made, beats={n: made.beats[n] for n in (SIGN, NEEDS, TURN)}, questions={})
    save, then = at(made, order[beat.stretch]), Since(0, 0)
    story = replace(save.story, seen={SIGN: then, NEEDS: then}, states={StateId("season"): "clear"},
                    season=SeasonClock(then, None, Season.HELD, 0, 0))
    for looked, plays in ((2, True), (1, False)):
        now = replace(save, story=replace(story, season=replace(story.season, looked_in=looked)),
                      calendar=replace(save.calendar, dawns=3, days=3, visited_days=(0, looked)))
        got = look(now, alone, days=0)
        assert (names(got) == [TURN]) is plays
        assert seasons.SEASON in made.beats[TURN].sets and (Fact.DAYS, SIGN) in beat.when.reads
