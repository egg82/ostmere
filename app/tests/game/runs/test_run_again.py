"""The trade run goes by itself (EN89), and not for a town that nobody looks in on (EN90): iii-8's card over the real sheets."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, BeatId, EffectId, PersonId
from ashfall_app.economy.cards import Wait, waits
from ashfall_app.economy.state import Hurt, Trip
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.actions import Send
from ashfall_app.game.calendar import Asks
from ashfall_app.game.doing import Given, do
from ashfall_app.game.going import go
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.visits import visit
from ashfall_app.story.state import Since
from tests.economy.small import DAY, HOUR
from tests.game.joined import start
from tests.story import small as story
from tests.story.conftest import made

__all__ = ["made"]

RUN = CardId("trade_run")
TWO = (PersonId("william"), PersonId("ralph"))


def sent_once(made: Catalogue, clay: int = 500, roots: int = 900) -> Save:
    """The player has looked in, and has just gone on the first run."""
    save = start(made, clay=clay, roots=roots, meals=900, dry_wood=900)
    save = story.with_states(save, price_way="stand", trade_pay="two", william_is="town", ralph_is="town")
    seen = {**save.story.seen, BeatId("B35"): Since(0, 0), BeatId("price_asked"): Since(0, 0)}
    save = replace(save, story=replace(save.story, opened=save.story.opened | {"iii-1", "iii-8"}, seen=seen))
    save = looked_in(save, made)
    given = do(save, made, Send(RUN, TWO), Seam())
    assert isinstance(given, Given)
    return go(given.save, made, save.economy.time, Seam()).save


def looked_in(save: Save, made: Catalogue) -> Save:
    return visit(save, made, save.calendar.last_seen + 2 * HOUR, Asks.OPENS, Seam()).save


def on(save: Save, made: Catalogue, seconds: int) -> Save:
    return go(save, made, save.economy.time + seconds, Seam()).save


def trip(save: Save) -> Trip | None:
    return save.economy.cards[RUN].trip


def left(save: Save, made: Catalogue, days: int) -> list[int]:
    """When each run left, over so long with nobody looking in. The economy alone: its dawns are no part of this."""
    end, times = save.economy.time + days * DAY, list[int]()
    while True:
        step = Seam().run(save.economy, made, facts_of(save, made, Seam()), end, save.seed, None, None)
        save = replace(save, economy=step.economy)
        if (one := trip(save) or save.economy.cards[RUN].last_trip) and one.left_at not in times:
            times.append(one.left_at)
        if not step.stopped:
            return times


def without(save: Save, store: str) -> Save:
    """None of it in the store, and none set aside for the run."""
    economy = save.economy
    stores = {**economy.stores, StoreId(store): put(0, economy.time)}
    cards = {**economy.cards, RUN: replace(economy.cards[RUN], pile={})}
    return replace(save, economy=replace(economy, stores=stores, cards=cards))


def hurt(save: Save, person: PersonId, until: int) -> Save:
    case = Hurt(person, EffectId("test"), save.economy.time, until, until)
    return replace(save, economy=replace(save.economy, hurts=(*save.economy.hurts, case)))


def test_thirty_days_away_gives_two_runs_three_days_apart(made: Catalogue) -> None:
    save = sent_once(made)
    first = trip(save)
    assert first is not None and first.people == TWO and first.along == (PLAYER,)

    times = left(save, made, 30)

    assert [t - first.left_at for t in times] == [0, 3 * DAY, 6 * DAY]


def test_a_later_run_has_the_two_carriers_and_a_quarter_of_the_players_day(made: Catalogue) -> None:
    save = on(sent_once(made), made, 3 * DAY + HOUR)

    second = trip(save)

    assert second is not None and second.people == TWO and second.along == ()
    assert [c.source for c in save.economy.claims].count(EffectId("iii-8/r_run_share")) == 1


def test_a_carrier_hurt_between_two_runs_holds_the_run_until_they_are_up(made: Catalogue) -> None:
    save = on(sent_once(made), made, 2 * DAY)
    save = looked_in(hurt(save, TWO[1], save.economy.time + 2 * DAY), made)

    waiting = on(save, made, DAY + HOUR)

    town = Seam().town(waiting.economy, made, facts_of(waiting, made, Seam()))
    assert trip(waiting) is None and Wait.PARTY in waits(town, made.cards[RUN])
    went = trip(on(looked_in(on(waiting, made, DAY), made), made, HOUR))
    assert went is not None and went.people == TWO


def test_the_carriers_taken_off_the_card_stop_the_runs(made: Catalogue) -> None:
    save = on(sent_once(made), made, DAY)

    given = do(save, made, Send(RUN, ()), Seam())

    assert isinstance(given, Given)
    assert left(given.save, made, 6) == left(save, made, 0)


def test_a_later_run_short_of_clay_waits(made: Catalogue) -> None:
    save = without(on(sent_once(made), made, 3 * DAY - HOUR), "clay")
    save = on(save, made, 2 * HOUR)

    town = Seam().town(save.economy, made, facts_of(save, made, Seam()))

    assert trip(save) is None and Wait.PILE in waits(town, made.cards[RUN])
