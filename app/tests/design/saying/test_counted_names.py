"""EN73 on the real catalogue: names that are counted from what the save holds already."""
from dataclasses import replace

from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import BeatId, EffectId, PersonId, StateId
from ashfall_app.design.saying.sums import Answer, NoNumber
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.state import CardState, Hurt
from ashfall_app.engine.core.ids import CardId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import numbers
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since

HOUR = 3600
DAY = 24 * HOUR


def begun(made: Catalogue) -> Save:
    return new_save(made, 7, 20 * HOUR)


def asked(made: Catalogue, save: Save, name: str) -> Answer | None:
    kept = facts_of(save, made, Seam())
    assert isinstance(kept, KeptFacts)
    try:
        return numbers(save, made, Seam())(kept)(Ref("game", (name,), f"game:{name}"))
    except NoNumber:
        return None


def test_the_days_until_somebody_hurt_can_work_are_the_dawns_until_their_days_off_it_are_over(made: Catalogue) -> None:
    save = begun(made)
    first = save.economy.dusk + 12 * HOUR
    hurts = tuple(Hurt(PersonId(who), EffectId(f"ii-2/r_caught_{who}"), save.economy.time, first, first + after * DAY,
                       clears=(StateId(f"{who}_cant"),)) for who, after in (("martin", 8), ("edith", 3)))
    hurt = replace(save, economy=replace(save.economy, hurts=hurts))
    assert [asked(made, hurt, f"rest_days_{who}") for who in ("martin", "edith")] == [9, 4]
    one = replace(hurt, economy=replace(hurt.economy, hurts=hurts[1:]))
    assert [asked(made, one, f"rest_days_{who}") for who in ("martin", "edith")] == [None, 4]


def test_the_days_since_the_posts_first_stage_count_from_the_site_that_stands(made: Catalogue) -> None:
    save = begun(made)
    now = replace(save, calendar=replace(save.calendar, days=20))
    done = {**now.story.since, "post_road": Since(6, 0), "post_elk": Since(13, 0), "post_patch": Since(9, 0)}
    for site, dawn in (("road", 6), ("elk", 13), ("patch", 9)):
        stood = replace(now, story=replace(now.story, since=done))
        assert asked(made, story.with_states(stood, site=site), "days_since_post_stage") == 20 - dawn
    assert asked(made, story.with_states(now, site="elk"), "days_since_post_stage") is None


def test_the_pack_is_as_many_as_its_state_says_and_none_before_it_comes(made: Catalogue) -> None:
    save = begun(made)
    came = [story.with_states(replace(save, story=replace(save.story, seen={**save.story.seen, **{BeatId(b): Since(0, 0) for b in seen}})))
            for seen in ((), ("wolves_1",), ("wolves_1", "count_1"), ("wolves_1", "count_1", "count_2", "count_3"))]
    assert [asked(made, at, "pack_size") for at in came] == [None, 5, 7, 11]


def test_the_sheets_of_the_map_are_the_first_nights_and_one_for_each_that_the_map_says(made: Catalogue) -> None:
    assert asked(made, begun(made), "map_sheets") == 5


def worked(save: Save, **stages: int) -> Save:
    cards = {**save.economy.cards, **{CardId(card): CardState(stage=n) for card, n in stages.items()}}
    return replace(save, economy=replace(save.economy, cards=cards))


def test_the_deer_are_one_for_each_stage_left_and_twice_that_from_the_next_clears_first_scene(made: Catalogue) -> None:
    save = begun(made)
    assert [asked(made, worked(save, hunt_deer=n), "herd_deer") for n in (0, 2, 6)] == [6, 4, 0]
    two = worked(save, hunt_deer=2)
    assert asked(made, two, "deer_now") == 8
    back = replace(two, story=replace(two.story, seen={**two.story.seen, BeatId("X1"): Since(0, 0)}))
    assert [asked(made, back, name) for name in ("herd_deer", "deer_now")] == [8, 8]


def test_the_pool_has_what_it_holds_less_what_each_stage_of_fishing_took(made: Catalogue) -> None:
    save = begun(made)
    fished = [worked(save, fish_all=a, fish_some=s) for a, s in ((0, 0), (2, 0), (0, 3), (1, 2), (5, 0))]
    assert [asked(made, at, "beds_dead_pool") for at in fished] == [60, 36, 30, 28, 0]
    again = replace(worked(save, fish_all=2), economy=replace(save.economy, cards={
        CardId("fish_all"): CardState(stage=2), CardId("fish_some"): CardState(turns=1)}))
    assert asked(made, again, "beds_dead_pool") is None


def test_the_loads_of_wood_near_the_camp_are_those_not_yet_cut(made: Catalogue) -> None:
    save = begun(made)
    cut = [replace(save, economy=replace(save.economy, tallies={**save.economy.tallies, "made:cut_wood": units(n)})) for n in (0, 23, 24, 1000, 1440, 9000)]
    assert [asked(made, at, "near_trees_left") for at in cut] == [60, 60, 59, 19, 0, 0]
