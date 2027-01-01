"""SC81: a job with stages that anyone may do, or that takes something from the stores, starts only when the player starts it, by its tile or
by a share of it in a mix, and one start is for all its stages. An answer never sends the player out either. Over the real catalogue, with full stores."""
from dataclasses import replace
from functools import reduce

import pytest

from ashfall_app.design.cards import ByCrew, ByParty
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact, atoms_of
from ashfall_app.design.ids import OPENING, PLAYER, BeatId, CrewId, PersonId, StateId, StretchId
from ashfall_app.economy.cardlife.parties import party_now
from ashfall_app.economy.cards import Wait, send, state_of, waits
from ashfall_app.economy.hands.people import Folk
from ashfall_app.economy.state import CardShare, CardState
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Action, Refusal, RunMix, SaveMix, Send, Why
from ashfall_app.game.api import act, advance, new_save, view
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.economy.small import DAY, HOUR
from tests.game.past_opening import no_needs, past_opening
from tests.story.conftest import made as whole

__all__ = ["whole"]


@pytest.fixture(scope="module")
def made(whole: Catalogue) -> Catalogue:
    return no_needs(whole)

FOUR = tuple(CardId(c) for c in ("clay_hearth", "larder_floor", "rack_roof", "watch_fire"))
LARGEST = 10_000 * QUANTITY_SCALE
MIX = MixId("mine")
BLOOM = CardId("pick_bloom")
"""Four loads that anyone may do and that take nothing."""


def jobs(made: Catalogue) -> tuple[CardId, ...]:
    """The rule in the sheets' own terms, apart from the code that keeps it."""
    return tuple(c.id for c in made.cards.values() if c.stages and isinstance(c.doer, ByCrew) and not c.passes and not c.at_dawn
                 and c.stretch != OPENING and (c.doer.crew is None or any(n and s != "own_days" for case in c.inputs for s, n in case.value.items())))


def town_of(save: Save, made: Catalogue):
    seam = Seam()
    return seam.town(save.economy, made, facts_of(save, made, seam))


def filled(save: Save, made: Catalogue, *names: CardId, n: int = LARGEST) -> Save:
    """Every store that one of them takes from holds so much, over its cap or not, and none of it goes by the hour."""
    stores = {s for name in names for case in made.cards[name].inputs for s in case.value if s != "own_days"}
    return replace(save, economy=replace(save.economy, stores={**save.economy.stores, **{s: Segment(save.economy.time, n, 0) for s in stores}}))


def dried(save: Save, made: Catalogue, name: CardId) -> Save:
    save = filled(save, made, name, n=0)
    return replace(save, economy=replace(save.economy, cards={**save.economy.cards, name: replace(state_of(save.economy, name), pile={})}))


def did(save: Save, made: Catalogue, action: Action) -> Save:
    got = act(save, made, save.economy.time, action, save.actions)
    assert not isinstance(got, Refusal), (action, got)
    return got.save


def later(save: Save, made: Catalogue, seconds: int) -> Save:
    return advance(save, made, save.economy.time + seconds).save


@pytest.fixture(scope="module")
def town(made: Catalogue) -> Save:
    """The four are open by the scenes that open them, and nobody has started one."""
    save = past_opening(new_save(made, 1, 6 * HOUR), made)
    then = Since(0, 0)
    return replace(save, story=replace(save.story, seen={**save.story.seen, **{BeatId(b): then for b in ("K1", "K2", "SL1")}}))


@pytest.fixture(scope="module")
def bloom(town: Save) -> Save:
    """Its stretch is open and the scene that shows it has played."""
    story = town.story
    return replace(town, story=replace(story, opened=story.opened | {StretchId("i-3")}, states={**story.states, StateId("o_bloom"): True}))


@pytest.fixture(scope="module")
def idle(bloom: Save, made: Catalogue) -> Save:
    """A day on, and nobody has started it."""
    return later(bloom, made, DAY)


def stood(save: Save, name: CardId) -> bool:
    """It is as it was before anybody started it, but for what a full store has put by for it."""
    return replace(state_of(save.economy, name), pile={}, first_shown=None) == CardState()


def days_of(save: Save, made: Catalogue, n: int) -> list[Save]:
    """Each day's end, with the stores filled again."""
    out = [filled(save, made, *FOUR)]
    for _ in range(n):
        out.append(filled(later(out[-1], made, DAY), made, *FOUR))
    return out[1:]


@pytest.fixture(scope="module")
def week(town: Save, made: Catalogue) -> list[Save]:
    return days_of(town, made, 7)


def test_the_four_stand_for_a_week_with_full_stores_and_have_no_hands(week: list[Save], made: Catalogue) -> None:
    for save in week:
        there = town_of(save, made)
        for name in FOUR:
            assert stood(save, name) and waits(there, made.cards[name]) == (Wait.TAP,), name
        day = {card for plan in Folk(there).day_of(PersonId("lucy")) for card in plan}
        assert day and not day & {*FOUR}, "she has other work meanwhile"
    seen = {c.card: c for c in view(week[-1], made).cards if c.card in FOUR}
    assert all(c.one_tap or c.share_ask for c in seen.values()) and len(seen) == 4
    assert all(not c.theirs for c in seen.values()), "a crew's too is on Tasks until it is started"


@pytest.mark.parametrize("name", FOUR)
def test_one_tap_starts_it_and_every_stage_follows_over_a_store_that_ran_dry(name: CardId, town: Save, made: Catalogue) -> None:
    card = made.cards[name]
    if isinstance(card.doer, ByCrew) and card.doer.crew is None:
        short = act(dried(town, made, name), made, town.economy.time, Send(name, ()), town.actions)
        assert isinstance(short, Refusal) and short.why is Why.SHORT, "as in the opening (869)"
    save = did(filled(town, made, name), made, Send(name, ()))
    for stage in range(card.stages or 0):
        assert state_of(save.economy, name).stage == stage and (stage == 0 or state_of(save.economy, name).work is None)
        save = later(filled(save, made, name), made, 1)
        assert state_of(save.economy, name).work is not None, "it begins by itself once the stores can pay"
        for _ in range(60):
            if state_of(save.economy, name).stage == stage:
                save = dried(later(dried(save, made, name), made, 4 * HOUR), made, name)
    assert state_of(save.economy, name).stage == card.stages


@pytest.mark.parametrize(("who", "name"), ((PLAYER, "larder_floor"), (PersonId("lucy"), "rack_roof"), (CrewId("hearth"), "clay_hearth")))
def test_a_share_in_a_mix_on_anybodys_day_starts_it_for_good(who: PersonId | CrewId, name: str, town: Save, made: Catalogue) -> None:
    job = CardId(name)
    save = did(filled(town, made, *FOUR), made, SaveMix(MIX, (CardShare(job, 5_000),), "Mine"))
    assert stood(save, job), "nobody has the mix on"
    save = did(save, made, RunMix(PersonId(who), MIX))
    assert state_of(save.economy, job).work is not None and state_of(save.economy, job).tapped
    assert all(stood(save, other) for other in FOUR if other != job)


@pytest.fixture(scope="module")
def older(town: Save, made: Catalogue) -> Save:
    """A stage of larder_floor under way that nobody has tapped, six days on."""
    began = CardState(work=Segment(town.economy.time, 0, 0))
    save = replace(town, economy=replace(town.economy, cards={**town.economy.cards, CardId("larder_floor"): began}))
    return days_of(save, made, 6)[-1]


def test_a_stage_under_way_from_an_older_save_is_finished_and_no_more_is(older: Save, made: Catalogue) -> None:
    job, save = CardId("larder_floor"), older
    state = state_of(save.economy, job)
    assert (state.stage, state.work, state.tapped) == (1, None, False)
    assert state_of(did(save, made, Send(job, ())).economy, job).work is not None


@pytest.fixture(scope="module")
def all_open(town: Save, made: Catalogue) -> tuple[Catalogue, Save]:
    """All of them at once, as open as can be, with nothing to wait for but the player, half a day on."""
    names = jobs(made)
    opened = {n: replace(made.cards[n], when=ALWAYS, needs={}, settings=(), full_heat=False, takes_over=()) for n in names}
    bare = replace(made, cards={**made.cards, **opened})
    return bare, later(filled(town, bare, *names), bare, 12 * HOUR)


def test_none_of_them_starts_by_itself(all_open: tuple[Catalogue, Save], made: Catalogue) -> None:
    (bare, save), names = all_open, jobs(made)
    assert {"wall_gap", "steep_roofs", "hall", "road_start", "pick_bloom", "fish_all"} <= {*names} and len(names) > 100
    begun = [n for n in names if not stood(save, n)]
    assert begun == []
    there = town_of(save, bare)
    assert [n for n in names if waits(there, bare.cards[n]) != (Wait.TAP,)] == []


def test_each_of_them_starts_by_its_tap(all_open: tuple[Catalogue, Save], made: Catalogue) -> None:
    (bare, save), names = all_open, jobs(made)
    sent = replace(save, economy=reduce(lambda economy, name: send(economy, name, ()), names, save.economy))
    after = later(filled(sent, bare, *names), bare, 1)
    late = town_of(after, bare)
    left = {n: waits(late, bare.cards[n]) for n in names if state_of(after.economy, n).work is None and not state_of(after.economy, n).stage}
    assert set(left.values()) <= {(Wait.DAY,)}, "only another that has the whole day keeps one back"


def test_a_job_that_takes_nothing_stands_until_one_tap_runs_all_its_loads(idle: Save, made: Catalogue) -> None:
    assert stood(idle, BLOOM) and waits(town_of(idle, made), made.cards[BLOOM]) == (Wait.TAP,)
    save = later(did(idle, made, Send(BLOOM, ())), made, 2 * DAY)
    assert state_of(save.economy, BLOOM).stage == made.cards[BLOOM].stages == 4


def test_a_share_of_a_job_that_takes_nothing_runs_all_its_loads(idle: Save, made: Catalogue) -> None:
    save = did(idle, made, SaveMix(MIX, (CardShare(BLOOM, 10_000),), "Mine"))
    assert stood(save, BLOOM), "nobody has the mix on"
    save = did(save, made, RunMix(PLAYER, MIX))
    assert state_of(save.economy, BLOOM).tapped
    assert state_of(later(save, made, DAY).economy, BLOOM).stage == 4


def test_a_load_under_way_from_an_older_save_is_finished_and_the_next_waits(bloom: Save, made: Catalogue) -> None:
    began = CardState(work=Segment(bloom.economy.time, 0, 0))
    save = later(replace(bloom, economy=replace(bloom.economy, cards={**bloom.economy.cards, BLOOM: began})), made, 2 * DAY)
    state = state_of(save.economy, BLOOM)
    assert (state.stage, state.work, state.tapped) == (1, None, False)
    assert waits(town_of(save, made), made.cards[BLOOM]) == (Wait.TAP,)


def test_an_answer_never_sends_the_player_out(town: Save, made: Catalogue) -> None:
    opened = [c for c in made.cards.values() if isinstance(c.doer, ByParty) and PLAYER in c.doer.if_empty and not c.at_share
              and any(a.fact is Fact.STATE and a.name in made.questions for a in atoms_of(c.when))]
    assert {"walk_2", "walk_5"} <= {c.id for c in opened}
    there = town_of(town, made)
    assert [c.id for c in opened if not party_now(there, c).unsent] == []
