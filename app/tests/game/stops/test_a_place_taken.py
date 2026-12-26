"""SC43 over the real sheets: a mix of the player's never goes over to another job by itself. One whose job's place is taken stops, and
keeps its parts as they were saved."""
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, BeatId, CrewId, StateId
from ashfall_app.economy.hands.mixes import runs, shares_of
from ashfall_app.economy.hands.people import Folk
from ashfall_app.economy.state import CardShare, CardState, Day, Mix, Otherwise, MixRule
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.economy.stores import Town, put
from ashfall_app.game.actions import Refusal, SaveMix, Send
from ashfall_app.game.api import act, advance, new_save, view
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.story.conftest import made

__all__ = ["made"]
OWN, WOOD, STONES = MixId("own"), CardId("cut_wood"), CardId("scavenge")
HALF = Fraction(1, 2)


@dataclass(frozen=True)
class Goes:
    """What makes the old job's place go to the new one, and what the old one needs before."""

    new: str
    done: str | None = None
    state: Mapping[str, str] = field(default_factory=dict[str, str])
    ready: tuple[str, ...] = ()
    seen: tuple[str, ...] = ()


JOBS = {
    "cook_roots": Goes("cook_pot", done="hang_pot", ready=("clay_hearth",)),
    "cook_pot": Goes("pot_stew", state={"o_kitchen": "stewpot"}, ready=("hang_pot",)),
    "fell_timber": Goes("fell_timber_iron", done="axes_up", ready=("iron_axes",), seen=("first_shift",)),
    "dig_ore": Goes("dig_ore_iron", done="picks_up", ready=("iron_picks",), seen=("first_shift",)),
    "dress_stone": Goes("cut_walls", state={"dig_way": "quarry"}, seen=("door_shut",)),
}


@pytest.fixture(scope="module")
def after(made: Catalogue) -> Save:
    save = past_opening(new_save(made, 1, 6 * HOUR), made)
    return replace(save, story=replace(save.story, opened=frozenset(s.id for s in made.stretches)))


def stood(save: Save, cards: tuple[str, ...] = (), seen: tuple[str, ...] = (), state: Mapping[str, str] | None = None) -> Save:
    economy = replace(save.economy, cards={**save.economy.cards, **{CardId(c): CardState(stage=1) for c in cards}})
    story = replace(save.story, seen={**save.story.seen, **{BeatId(b): Since(0, 0) for b in seen}},
                    states={**save.story.states, **{StateId(k): v for k, v in (state or {}).items()}})
    return replace(save, economy=economy, story=story)


def holding(save: Save, *cards: str, who: str = PLAYER) -> Save:
    mix = Mix(OWN, "", tuple(CardShare(CardId(c), 10_000 // len(cards)) for c in cards))
    return replace(save, economy=replace(save.economy, mixes=(mix,), days={**save.economy.days, CrewId(who): Day(OWN)}))


def town_of(save: Save, made: Catalogue) -> Town:
    return Seam().town(save.economy, made, facts_of(save, made, Seam()))


def before(after: Save, old: str) -> Save:
    return stood(after, JOBS[old].ready, JOBS[old].seen)


def gone(save: Save, old: str) -> Save:
    by = JOBS[old]
    return stood(save, (by.done,) if by.done else (), state=by.state)


@pytest.mark.parametrize("old", JOBS)
def test_the_players_mix_stops_and_keeps_its_parts_and_nobodys_share_is_handed_on(after: Save, made: Catalogue, old: str) -> None:
    save = holding(before(after, old), old, WOOD)
    assert shares_of(town_of(save, made), OWN) == {old: HALF, WOOD: HALF}
    over = gone(save, old)
    assert shares_of(town_of(over, made), OWN) == {}
    shown = view(over, made)
    assert dict(shown.greyed_mixes) == {OWN: (old, JOBS[old].new)}
    assert [p.card for p in shown.mixes[0].parts if isinstance(p, CardShare)] == [old, WOOD]


@pytest.mark.parametrize("old", JOBS)
def test_it_runs_again_once_it_is_saved_without_the_old_job(after: Save, made: Catalogue, old: str) -> None:
    save = gone(holding(before(after, old), old, WOOD), old)
    got = act(save, made, save.economy.time, SaveMix(OWN, (CardShare(CardId(WOOD), 5_000),), ""), save.actions)
    assert not isinstance(got, Refusal)
    assert shares_of(town_of(got.save, made), OWN) == {WOOD: HALF} and not view(got.save, made).greyed_mixes


@pytest.mark.parametrize("old", JOBS)
def test_a_rule_with_the_stopped_mix_is_passed_over(after: Save, made: Catalogue, old: str) -> None:
    save = gone(holding(before(after, old), old), old)
    save = replace(save, economy=replace(save.economy, days={PLAYER: Day(OWN, (MixRule(Otherwise(), OWN),))}))
    assert runs(town_of(save, made), PLAYER).passed == (0,)


@pytest.mark.parametrize("old", ["cook_pot", "fell_timber", "dig_ore"])
def test_somebody_with_no_mix_goes_over_by_themselves(after: Save, made: Catalogue, old: str) -> None:
    """The new job is open to whoever has no mix, and the old one to nobody."""
    town = town_of(gone(before(after, old), old), made)
    names = {card.id for card in Folk(town).open}
    assert JOBS[old].new in names and old not in names


@pytest.mark.parametrize(("tap", "old"), [("hang_pot", "cook_roots"), ("axes_up", "fell_timber"), ("picks_up", "dig_ore")])
def test_the_short_card_is_the_players_tap_and_only_its_end_stops_the_mix(after: Save, made: Catalogue, tap: str, old: str) -> None:
    save = holding(before(after, old), old, WOOD)
    later = advance(save, made, save.economy.time + HOUR).save
    assert not view(later, made).greyed_mixes and state(later, tap) == 0
    got = act(later, made, later.economy.time, Send(CardId(tap), ()), later.actions)
    assert not isinstance(got, Refusal)
    assert not view(got.save, made).greyed_mixes
    ended = advance(got.save, made, later.economy.time + 10).save
    assert state(ended, tap) == 1 and list(view(ended, made).greyed_mixes) == [OWN]


def state(save: Save, card: str) -> int:
    return save.economy.cards.get(CardId(card), CardState()).stage


def test_what_the_heap_leaves_goes_to_the_mixs_others_and_nothing_stops(after: Save, made: Catalogue) -> None:
    save = holding(after, STONES, WOOD)
    empty = replace(save, economy=replace(save.economy, stores={k: v for k, v in save.economy.stores.items() if k != "heap"}))
    town = town_of(empty, made)
    assert Folk(town).day_of(PLAYER) == ({WOOD: Fraction(1)},) and not view(empty, made).greyed_mixes
    assert Folk(town_of(holding(empty, STONES), made)).day_of(PLAYER) == ()


def test_the_heap_runs_out_alike_in_one_absence_and_in_twelve_steps(after: Save, made: Catalogue) -> None:
    save, whole = holding(after, STONES, WOOD), 3 * HOUR
    few = {**save.economy.stores, StoreId("heap"): put(80 * QUANTITY_SCALE, save.economy.time)}
    save = replace(save, economy=replace(save.economy, stores=few))
    once, bit = advance(save, made, save.economy.time + whole).save, save
    assert len(Folk(town_of(save, made)).day_of(PLAYER)[0]) == 2 and Folk(town_of(once, made)).day_of(PLAYER) == ({WOOD: Fraction(1)},)
    for n in range(1, 13):
        bit = advance(bit, made, save.economy.time + whole * n // 12).save
    assert once.economy == bit.economy


def test_a_job_that_waits_for_its_shop_leaves_its_share_to_the_others(after: Save, made: Catalogue) -> None:
    save = stood(after, ("forge",), state={"forge_is": "cracked"})
    save = holding(save, "make_iron", WOOD)
    assert Folk(town_of(save, made)).day_of(PLAYER) == ({WOOD: Fraction(1)},) and not view(save, made).greyed_mixes


def test_a_persons_day_that_the_story_changes_goes_over_and_never_stops(made: Catalogue) -> None:
    save = holding(new_save(made, 1, 6 * HOUR), "n1_gather", "n1_forage", who="n1")
    assert shares_of(town_of(save, made), OWN) == {"n1_gather": HALF, "n1_forage": HALF}
    over = stood(save, seen=("t_n1_cuts",))
    assert shares_of(town_of(over, made), OWN) == {"n1_cut": HALF, "n1_forage": HALF}
    shown = view(over, made)
    assert not shown.greyed_mixes and [p.card for p in shown.mixes[0].parts if isinstance(p, CardShare)] == ["n1_cut", "n1_forage"]
