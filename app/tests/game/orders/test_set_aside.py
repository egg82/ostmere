"""852: what a started job still wants of a store is set aside before a line that works by itself takes it."""
from dataclasses import replace
from fractions import Fraction
from functools import reduce

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.settling.alike import Known
from ashfall_app.economy.state import CardShare, CardState
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Action, RunMix, SaveMix, Send, StartShare
from ashfall_app.game.api import advance, new_save, view
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.story.state import Since
from tests.economy.hands.test_hands import mix, town
from tests.economy.small import DAY, HOUR, card, line, small, there, went
from tests.game.past_opening import past_opening
from tests.game.test_start_share import BEFORE, JOB, MAIN, PLAYER, did, later, parts
from tests.story.conftest import made

__all__ = ["made"]
DAMP, DRY, WALL = StoreId("damp_wood"), StoreId("dry_wood"), CardId("drying_wall")
STONE = CardId("hand_on_stone")


def emptied(save: Save, *cards: CardId) -> Save:
    """Both woods at nothing, and nothing laid by for these."""
    economy = save.economy
    stores = {**economy.stores, **{s: replace(economy.stores[s], start_value=0) for s in (DAMP, DRY)}}
    bare = {card: replace(state_of(economy, card), pile={}) for card in cards}
    return replace(save, economy=replace(economy, stores=stores, cards={**economy.cards, **bare}))


@pytest.fixture(scope="module")
def offered(made: Catalogue) -> Save:
    """The job is on the page, the woodpile is worked by a share and the wall takes all of it."""
    save = did(past_opening(new_save(made, 1, 6 * HOUR), made), made, Send(CardId("walk_edge"), ()))
    save = later(save, made, DAY)
    save = did(did(save, made, SaveMix(MAIN, BEFORE, "Main")), made, RunMix(PLAYER, MAIN))
    return emptied(later(save, made, 3 * DAY), JOB)


def started(save: Save, made: Catalogue) -> Save:
    """Tapped while short of the store in an older save, which no tap can do now (869), and then given its share."""
    tapped = replace(save, economy=replace(save.economy, cards={**save.economy.cards, JOB: replace(state_of(save.economy, JOB), tapped=True)}))
    return did(tapped, made, StartShare(JOB, MAIN, parts(tapped)))


@pytest.fixture(scope="module")
def waiting(offered: Save, made: Catalogue) -> Save:
    return started(offered, made)


def on(save: Save, made: Catalogue, seconds: int) -> Save:
    return advance(save, made, save.economy.time + seconds).save


def hourly(save: Save, made: Catalogue, store: StoreId, card: CardId) -> int:
    row = next(s for s in view(save, made).stores if s.store == store)
    return sum(rate for name, rate in row.sources if name == card)


def laid(save: Save, card: CardId) -> int:
    return state_of(save.economy, card).pile.get(DAMP, 0) // QUANTITY_SCALE


def begun_after(save: Save, made: Catalogue, hours: int = 48) -> tuple[int, Save]:
    for hour in range(1, hours + 1):
        save = on(save, made, HOUR)
        if state_of(save.economy, JOB).work is not None or state_of(save.economy, JOB).stage:
            return hour, save
    raise AssertionError(("never begun", laid(save, JOB), amount_in(save.economy, DAMP)))


def test_the_wall_leaves_what_the_job_wants_until_it_has_begun(offered: Save, waiting: Save, made: Catalogue) -> None:
    assert hourly(on(offered, made, HOUR), made, DRY, WALL) > 0
    held = on(waiting, made, HOUR)
    assert 0 < laid(held, JOB) < 24 and not amount_in(held.economy, DAMP)
    assert hourly(held, made, DRY, WALL) == 0 and hourly(held, made, DAMP, JOB) < 0
    assert not amount_in(held.economy, DRY)
    card = next(c for c in view(held, made).cards if c.card == JOB)
    assert card.inputs == ((DAMP, state_of(held.economy, JOB).pile[DAMP], 24 * QUANTITY_SCALE),)
    hour, going = begun_after(waiting, made)
    assert hour <= 12
    again = on(going, made, HOUR)
    assert hourly(again, made, DRY, WALL) > 0 or laid(again, JOB) < 24 and state_of(again.economy, JOB).work is None


def test_it_is_finished_and_the_wall_has_all_again(waiting: Save, made: Catalogue) -> None:
    done = on(waiting, made, 5 * DAY)
    assert state_of(done.economy, JOB).stage == 2
    assert hourly(done, made, DRY, WALL) > 0


def test_one_step_and_thirty_come_to_the_same(waiting: Save, made: Catalogue) -> None:
    one = on(waiting, made, 30 * HOUR)
    many = waiting
    for _ in range(30):
        many = on(many, made, HOUR)
    assert one.economy.stores == many.economy.stores and one.economy.cards == many.economy.cards


@pytest.fixture(scope="module")
def shared(offered: Save, made: Catalogue) -> Save:
    """With the store short the tile has no button, so the mix is what starts it."""
    return did(offered, made, SaveMix(MAIN, parts(offered), None))


@pytest.fixture(scope="module")
def at_once(shared: Save, made: Catalogue) -> Save:
    return on(shared, made, 30 * HOUR)


@pytest.fixture(scope="module")
def by_hours(shared: Save, made: Catalogue) -> Save:
    return reduce(lambda save, _: on(save, made, HOUR), range(30), shared)


def test_a_share_alone_has_the_store_before_the_wall(shared: Save, made: Catalogue) -> None:
    held = on(shared, made, HOUR)
    assert 0 < laid(held, JOB) and not amount_in(held.economy, DAMP) and hourly(held, made, DRY, WALL) == 0


def test_a_share_alone_takes_it_through_every_stage(at_once: Save, by_hours: Save, made: Catalogue) -> None:
    assert state_of(at_once.economy, JOB).stage == made.cards[JOB].stages
    assert at_once.economy.stores == by_hours.economy.stores and at_once.economy.cards == by_hours.economy.cards


def never(*_: object) -> None:
    return None


def test_a_town_settled_before_is_reused_to_the_same_end(waiting: Save, made: Catalogue, monkeypatch: pytest.MonkeyPatch) -> None:
    def walked() -> Save:
        save = waiting
        for _ in range(12):
            save = on(save, made, HOUR // 2)
        return save

    reused = walked()
    monkeypatch.setattr(Known, "settles", never)
    fresh = walked()
    assert reused.economy.stores == fresh.economy.stores and reused.economy.cards == fresh.economy.cards


def test_a_save_from_before_the_rule_goes_on_from_its_load(waiting: Save, made: Catalogue) -> None:
    economy = waiting.economy
    old = replace(waiting, economy=replace(economy, tallies={n: t for n, t in economy.tallies.items() if not n.startswith("aside:")}))
    assert begun_after(decode(encode(old)), made)[0] <= 12


def test_what_lies_in_the_store_is_set_aside_too(waiting: Save, made: Catalogue) -> None:
    economy = waiting.economy
    some = {**economy.stores, DAMP: replace(economy.stores[DAMP], start_value=10 * QUANTITY_SCALE)}
    held = on(replace(waiting, economy=replace(economy, stores=some)), made, 60)
    assert laid(held, JOB) >= 10 and not amount_in(held.economy, DAMP)


def with_stone(save: Save) -> Save:
    """A second job that wants damp wood is on the page."""
    story = save.story
    seen = {**story.seen, "B6": Since(0, 0)}
    return replace(save, story=replace(story, seen=seen, opened=story.opened | {"i-2"}))


def stone_shared(save: Save, made: Catalogue) -> Save:
    had = next(m for m in save.economy.mixes if m.id == MAIN).parts
    top = max(had, key=lambda p: p.share_bp)
    mine: Action = SaveMix(MAIN, (*(replace(p, share_bp=p.share_bp - 1_000) if p == top else p for p in had), CardShare(STONE, 1_000)), None)
    return did(save, made, mine)


@pytest.mark.parametrize("first", (JOB, STONE))
def test_the_job_started_first_has_it_first(first: CardId, offered: Save, made: Catalogue) -> None:
    both = emptied(with_stone(offered), JOB, STONE)
    if first == JOB:
        save = stone_shared(on(started(both, made), made, 60), made)
    else:
        save = started(on(stone_shared(both, made), made, 60), made)
    second = STONE if first == JOB else JOB
    had = laid(save, second)
    held = on(save, made, HOUR)
    assert laid(held, first) > laid(save, first) and laid(held, second) == had


def test_the_players_own_line_on_the_store_is_not_held_back() -> None:
    drying = line("wall", {"dry": 1}, {"damp": 1})
    assert drying.standing
    wall = replace(drying, standing=replace(drying.standing, by_itself=Fraction(6)))
    made = small(cards=(line("fell", {"damp": 12}), line("split", {"chips": 2}, {"damp": 1}), wall, card("walk", {"damp": 24})))
    loop = town(made, mix("both", fell=5_000, split=5_000), days={"player": "both"}, damp=0, dry=0, chips=0)
    loop.economy = replace(loop.economy, cards={CardId("walk"): CardState(tapped=True)})
    went(loop, 1)
    assert there(loop.economy, "chips") == 1 and there(loop.economy, "dry") == 0
    assert loop.economy.cards[CardId("walk")].pile == {"damp": 5 * QUANTITY_SCALE}
