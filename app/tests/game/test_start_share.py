"""765: a job that the running mix has no share of takes a share and starts in one action, all of it or nothing."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, CrewId
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.hands.days import Otherwise
from ashfall_app.economy.state import CardShare, Day, MixRule, MixShare
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game.actions import Action, Refusal, RunMix, SaveMix, SceneShown, Send, SetRules, StartShare, Why
from ashfall_app.game.api import act, advance, forecast, new_save, view, visit
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.screen import View
from ashfall_app.game.work import CardGroup
from tests.economy.small import DAY, HOUR
from tests.game.past_opening import past_opening
from tests.story.conftest import made

__all__ = ["made"]

JOB, WOOD, MAIN = CardId("field_track"), StoreId("damp_wood"), MixId("main")
BEFORE = (CardShare(CardId("cut_wood"), 2_000), CardShare(CardId("scavenge"), 6_000), CardShare(CardId("dig_roots"), 2_000))


def did(save: Save, made: Catalogue, action: Action) -> Save:
    got = act(save, made, save.economy.time, action, save.actions)
    assert not isinstance(got, Refusal), (action, got)
    return got.save


def later(save: Save, made: Catalogue, seconds: int) -> Save:
    save = visit(advance(save, made, save.economy.time + seconds).save, made, save.economy.time + seconds, True).save
    for scene in save.story.unshown:
        save = did(save, made, SceneShown(scene.beat))
    return save


@pytest.fixture(scope="module")
def offered(made: Catalogue) -> Save:
    """The owner's town: the job is on the page and the mix has nothing of it."""
    save = did(past_opening(new_save(made, 1, 6 * HOUR), made), made, Send(CardId("walk_edge"), ()))
    save = later(save, made, DAY)
    save = did(did(save, made, SaveMix(MAIN, BEFORE, "Main")), made, RunMix(PLAYER, MAIN))
    return later(save, made, 3 * DAY)


@pytest.fixture(scope="module")
def paid(offered: Save, made: Catalogue) -> Save:
    return did(offered, made, Send(JOB, ()))


def parts(save: Save, share: int = 2_500) -> tuple[CardShare, ...]:
    """The mix as it is, with the job's share taken out of the largest."""
    had = next(m for m in save.economy.mixes if m.id == MAIN).parts
    assert all(isinstance(p, CardShare) for p in had)
    cards = tuple(p for p in had if isinstance(p, CardShare))
    top = max(cards, key=lambda p: p.share_bp)
    return (*(replace(p, share_bp=p.share_bp - share) if p == top else p for p in cards), CardShare(JOB, share))


def card(shown: View, name: CardId = JOB):
    return next(c for c in shown.cards if c.card == name)


def test_the_job_asks_for_a_share_before_and_after_it_is_paid(offered: Save, paid: Save, made: Catalogue) -> None:
    before = card(view(offered, made))
    assert before.share_ask and not before.nobody_on
    begun = card(view(decode(encode(paid)), made))
    assert begun.share_ask and not begun.nobody_on and begun.ready_at is not None, "the tap has the hands on it, and the keys stay (869)"
    left = card(view(replace(paid, economy=replace(paid.economy, days={**paid.economy.days, PLAYER: replace(paid.economy.days[PLAYER], tap=None)})), made))
    assert left.share_ask and left.nobody_on and left.one_tap is not None and left.group is not CardGroup.UNDER_WAY
    assert not card(view(offered, made), CardId("cut_wood")).share_ask


def test_a_share_for_a_job_that_is_paid_charges_nothing_and_moves_it(paid: Save, made: Catalogue) -> None:
    moving = did(paid, made, StartShare(JOB, MAIN, parts(paid)))
    assert amount_in(moving.economy, WOOD) == amount_in(paid.economy, WOOD)
    seen = card(view(moving, made))
    assert not seen.share_ask and not seen.nobody_on and seen.ready_at is not None
    one = advance(moving, made, moving.economy.time + 10 * HOUR).save
    many = moving
    for hour in range(1, 11):
        many = advance(many, made, moving.economy.time + hour * HOUR).save
    assert state_of(one.economy, JOB) == state_of(many.economy, JOB) != state_of(moving.economy, JOB)


def test_one_action_pays_starts_and_gives_the_share(offered: Save, made: Catalogue) -> None:
    held = offered.economy.cards[JOB]
    offered = replace(offered, economy=replace(offered.economy, cards={**offered.economy.cards, JOB: replace(held, pile={})}))
    going = did(offered, made, StartShare(JOB, MAIN, parts(offered)))
    assert amount_in(going.economy, WOOD) < amount_in(offered.economy, WOOD)
    assert state_of(going.economy, JOB).work is not None and going.actions == offered.actions + 1
    assert going.economy.days[PLAYER].tap is None, "a share takes no hands from the mix"
    assert card(view(going, made)).ready_at is not None
    assert next(m for m in going.economy.mixes if m.id == MAIN).parts == parts(offered)


def test_it_is_refused_whole(offered: Save, made: Catalogue) -> None:
    good = StartShare(JOB, MAIN, parts(offered))
    other = StartShare(JOB, MixId("other"), parts(offered))
    none = StartShare(JOB, MAIN, BEFORE)
    economy = offered.economy
    bare = {**economy.cards, JOB: replace(economy.cards[JOB], pile={})}
    short = replace(offered, economy=replace(economy, cards=bare, stores={**economy.stores, WOOD: replace(economy.stores[WOOD], start_value=0)}))
    for save, action, why, after in ((offered, other, Why.GONE, offered.actions), (offered, none, Why.BAD_SHAPE, offered.actions),
                                     (short, good, Why.SHORT, short.actions), (offered, good, Why.STALE, offered.actions - 1)):
        got = act(save, made, save.economy.time, action, after)
        assert isinstance(got, Refusal) and got.why is why, (action, got)


def test_a_share_saved_in_the_running_mix_starts_the_job(offered: Save, made: Catalogue) -> None:
    mixed = did(offered, made, SaveMix(MAIN, parts(offered), None))
    assert not card(view(mixed, made)).share_ask and state_of(mixed.economy, JOB).work is not None
    got = act(mixed, made, mixed.economy.time, StartShare(JOB, MAIN, parts(offered)), mixed.actions)
    assert isinstance(got, Refusal) and got.why is Why.GONE


def test_a_job_started_short_in_an_older_save_asks_too_and_is_not_tapped_again(offered: Save, made: Catalogue) -> None:
    economy = offered.economy
    bare = {**economy.cards, JOB: replace(economy.cards[JOB], pile={})}
    empty = {**economy.stores, WOOD: replace(economy.stores[WOOD], start_value=0)}
    dry = replace(offered, economy=replace(economy, cards=bare, stores=empty))
    got = act(dry, made, economy.time, Send(JOB, ()), dry.actions)
    assert isinstance(got, Refusal) and got.why is Why.SHORT, "as in the opening (869)"
    tapped = replace(dry, economy=replace(dry.economy, cards={**bare, JOB: replace(bare[JOB], tapped=True)}))
    assert state_of(tapped.economy, JOB).tapped and state_of(tapped.economy, JOB).work is None
    assert card(view(tapped, made)).share_ask
    mixed = did(tapped, made, StartShare(JOB, MAIN, parts(tapped)))
    assert state_of(mixed.economy, JOB) == state_of(tapped.economy, JOB)
    assert amount_in(mixed.economy, WOOD) == amount_in(tapped.economy, WOOD)
    on = advance(mixed, made, mixed.economy.time + 20 * HOUR).save
    assert state_of(on.economy, JOB).work is not None
    seen = card(view(on, made))
    assert not seen.share_ask and not seen.nobody_on


def test_a_job_short_of_a_store_with_no_share_has_no_start(offered: Save, made: Catalogue) -> None:
    """784: the card says what is short, and asks for the share by itself once the store can pay."""
    economy = offered.economy
    bare = {**economy.cards, JOB: replace(economy.cards[JOB], pile={})}
    empty = {**economy.stores, WOOD: replace(economy.stores[WOOD], start_value=0)}
    short = card(view(replace(offered, economy=replace(economy, cards=bare, stores=empty)), made))
    assert short.one_tap is None and not short.share_ask
    mixed = did(offered, made, SaveMix(MAIN, parts(offered), None))
    kept = replace(mixed, economy=replace(mixed.economy, cards=bare, stores={**mixed.economy.stores, WOOD: empty[WOOD]}))
    assert card(view(kept, made)).one_tap is None, "its share is the start (SC81): it waits for the store alone"
    assert card(view(replace(offered, economy=replace(economy, cards=bare)), made)).share_ask


THEIR, COPY = CrewId("n1"), MixId("mix_2")


def also_theirs(save: Save) -> Save:
    """A crew whose day runs the player's mix."""
    economy = save.economy
    return replace(save, economy=replace(economy, days={**economy.days, THEIR: Day(MAIN)}))


def mix(save: Save, name: MixId) -> tuple[CardShare | MixShare, ...]:
    return next(m for m in save.economy.mixes if m.id == name).parts


def test_a_mix_that_somebody_else_runs_is_copied_for_the_player_alone(offered: Save, made: Catalogue) -> None:
    both = also_theirs(offered)
    going = did(both, made, StartShare(JOB, COPY, parts(both)))
    assert mix(going, MAIN) == BEFORE and mix(going, COPY) == parts(both)
    assert going.economy.days[THEIR] == both.economy.days[THEIR] and going.economy.days[PLAYER].active == COPY
    assert going.actions == both.actions + 1 and card(view(going, made)).ready_at is not None
    got = act(both, made, both.economy.time, StartShare(JOB, MAIN, parts(both)), both.actions)
    assert isinstance(got, Refusal) and got.why is Why.GONE, "theirs would change"


def test_a_rule_of_the_players_with_that_mix_on_works_the_job_too(offered: Save, made: Catalogue) -> None:
    ruled = also_theirs(did(offered, made, SetRules(PLAYER, (MixRule(Otherwise(), MAIN),))))
    going = did(ruled, made, StartShare(JOB, COPY, parts(ruled)))
    assert going.economy.days[PLAYER].rules == (MixRule(Otherwise(), COPY),)
    assert going.economy.days[THEIR] == ruled.economy.days[THEIR] and mix(going, MAIN) == BEFORE
    assert card(view(going, made)).ready_at is not None


def test_a_look_for_one_jobs_time_ends_as_the_job_lands_and_says_what_the_whole_look_says(paid: Save, made: Catalogue) -> None:
    """The five keys of a share are answered by one request, and each look stops as soon as it has its answer (801)."""
    trying, to = (StartShare(JOB, MAIN, parts(paid)),), paid.economy.time + 7 * DAY
    whole, one = (forecast(paid, made, to, trying, paced=True, of=of) for of in (None, JOB))
    assert not isinstance(whole, Refusal) and not isinstance(one, Refusal)
    landed = next(x.at for x in whole.landings if x.card == JOB)
    assert landed is not None and next(x.at for x in one.landings if x.card == JOB) == landed
    assert one.until == landed < whole.until
