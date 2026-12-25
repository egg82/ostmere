"""SC40, past the look: a skill's next level by the practice of the day it saw, and a job that waits for its stores by when they
are there and then the hands' work at its share. Each time is held against the town run on to it."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import Do, Effect, On, Per, SkillTarget
from ashfall_app.design.ids import EffectId
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import Learned
from ashfall_app.economy.steps import Forecast
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, SkillId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import advance, forecast, skills
from ashfall_app.game.save import Save
from tests.economy.small import DAY, HOUR, line, rate
from tests.game.joined import FIRST, book, job, start, with_mix

CRAFT, FAT, WALL = SkillId("craft"), StoreId("fat"), CardId("wall")
LIFT = Effect(EffectId("lift"), On.TOP, "craft", Do.ADD, Fraction(3), Per.ONCE, None, (SkillTarget(CRAFT),), sized_hh=Fraction(114))
"""The next level is at twenty-four hand-hours."""
CARVE = replace(line("carve", {"spoons": 1}, {"fat": 1}), skill=(Case(ALWAYS, CRAFT),))


def carving(a_day: int) -> Catalogue:
    """A spoon takes a fat and an hour, and so many fat come in a day."""
    made = book(CARVE)
    effects = {**made.effects, "lift": LIFT, "render": rate("render", On.STORE, "fat", Fraction(a_day, 24))}
    del effects["tallow"]
    named = Screen("ui-words", "skill:craft", ALWAYS, {"kind": "skill", "text": "craft"})
    return replace(made, screens=(*made.screens, named), effects=effects, people={}, stores=made.stores | {StoreId("fat"), StoreId("spoons")})


def walled(needs: int, hours: int) -> Catalogue:
    """An ore an hour, and nobody but the player to build."""
    wall: Card = job("wall", hours, needs={"ore": needs}, stages=2)
    made = book()
    return replace(made, cards={**made.cards, WALL: wall}, people={})


def looked(save: Save, made: Catalogue) -> Forecast:
    got = forecast(save, made, save.economy.time + DAY, paced=True)
    assert isinstance(got, Forecast)
    return got


def practised(save: Save, made: Catalogue, to: int) -> int:
    return advance(save, made, to).save.economy.skills[CRAFT].work.start_value


def stage(save: Save, made: Catalogue, to: int) -> int:
    state = advance(save, made, to).save.economy.cards.get(WALL)
    return state.stage if state else 0


def next_level(stood: Save, tried: Save, made: Catalogue) -> int | None:
    [skill] = skills(stood, tried, made, looked(tried, made))
    return skill.then_at


def carver(made: Catalogue, share: int) -> Save:
    """Past the first day, with a top to rise to and one fat in store."""
    had = start(made)
    later = advance(replace(had, economy=replace(had.economy, stores={})), made, FIRST + 2 * DAY).save
    economy = replace(later.economy, skills={CRAFT: Learned(lifts=(LIFT.id,))}, stores={**later.economy.stores, FAT: put(units(1), later.economy.time)})
    return with_mix(replace(later, economy=economy), "carves", carve=share)


def test_a_skills_next_level_goes_by_the_practice_the_day_brought() -> None:
    """The one fat in store is soon gone, so the hands get less practice than they begin at: before an edit and after it."""
    made = carving(6)
    for share in (10_000, 5_000):
        save = carver(made, share)
        at = next_level(save, save, made)
        assert at is not None and at > save.economy.time + DAY
        assert practised(save, made, at - DAY) < 24 * HOUR <= practised(save, made, at + DAY), share


def test_a_skill_that_gained_nothing_in_the_day_has_no_time() -> None:
    made = carving(0)
    assert next_level(carver(made, 10_000), carver(made, 0), made) is None


def test_a_job_that_waits_for_its_stores_has_the_hands_work_after_them() -> None:
    made = walled(30, 60)
    for share in (5_000, 10_000):
        save = with_mix(start(made), "builds", wall=share)
        [landing] = [x for x in looked(save, made).landings if x.card == WALL]
        assert landing.at is not None and landing.short_of == StoreId("ore")
        assert (stage(save, made, landing.at - DAY), stage(save, made, landing.at + DAY)) == (0, 1), share


def test_a_job_whose_stores_came_late_in_the_day_goes_by_the_hands_on_it() -> None:
    made = walled(20, 60)
    save = with_mix(start(made), "builds", wall=10_000)
    [landing] = [x for x in looked(save, made).landings if x.card == WALL]
    assert landing.at is not None
    assert (stage(save, made, landing.at - DAY), stage(save, made, landing.at + DAY)) == (0, 1)
