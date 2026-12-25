"""What an hour of work takes and makes, on the row of a line that has no round (SC23): the player's hour with nothing else to do, so
the job's share of a mix doesn't move it."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.api.game.work import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.hands.line_runs import whole
from ashfall_app.economy.state import CardShare, Mix
from ashfall_app.game.api import view
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.segments import Segment
from tests.game.late_save import Ids, late_save, segment
from tests.game.opening.player import catalogue
from tests.game.shown.hands.test_takes_and_gives import kept as kept
from tests.story.conftest import made as made


@pytest.fixture(scope="module")
def late(made: Catalogue) -> Save:
    """With every store counted, so that no line makes one that the page has not been shown."""
    save = late_save(Ids.of(made))
    stores = {StoreId(s): segment(n) for n, s in enumerate(sorted(made.stores))}
    return replace(save, economy=replace(save.economy, stores=stores))


def lines_in(save: Save, made: Catalogue) -> list[Card]:
    return [c for c in wire_view(view(save, made)).cards if made.cards[CardId(c.card)].standing]


def says(card: Card) -> bool:
    return bool(card.price or card.makes or card.hour and (card.hour.price or card.hour.makes))


def test_every_line_says_a_round_or_an_hour(made: Catalogue, late: Save, kept: tuple[Save, ...]) -> None:
    by_hour = set[str]()
    for save, made in ((late, made), *((save, catalogue()[0]) for save in kept)):
        facts = facts_of(save, made, Seam())
        for card in lines_in(save, made):
            assert says(card), card.card
            has_round = whole(made.cards[CardId(card.card)], facts) > 0
            assert (card.hour is None) is has_round, card.card
            by_hour |= set() if has_round else {card.card}
    assert len(by_hour) > 5, by_hour


def test_the_hour_does_not_move_with_the_jobs_share_of_the_mix(made: Catalogue, late: Save) -> None:
    lines = [c.card for c in lines_in(late, made) if c.hour]

    def hours(share: int) -> list[object]:
        mixes = tuple(replace(m, parts=tuple(CardShare(CardId(c), share) for c in lines)) for m in late.economy.mixes)
        assert mixes and PLAYER in late.economy.days
        return [c.hour for c in lines_in(replace(late, economy=replace(late.economy, mixes=mixes)), made) if c.card in lines]

    assert hours(100) == hours(9_000) and len(hours(100)) == len(lines) > 5


@pytest.mark.parametrize("share", [10_000, 5_000], ids=["all_of_the_day", "half"])
def test_the_hour_is_what_the_stores_move_in_an_hour_of_all_the_players_day(made: Catalogue, kept: tuple[Save, ...], share: int) -> None:
    """A mix of the one line: the stores move by the share of the hour that the row says whole."""
    checked, mix = set[str](), MixId("one")
    story = replace(kept[-1].story, opened=frozenset(s.id for s in made.stretches))
    save = replace(kept[-1], story=story)
    day = replace(save.economy.days[PLAYER], tap=None, active=mix, rules=())
    orders = replace(save.economy.orders, queue=())

    def on(line: str, parts: int) -> Save:
        mixes = (Mix(mix, "one", (CardShare(CardId(line), parts),) if parts else ()),)
        work = made.cards[CardId(line)].standing if line else None
        stores = dict(save.economy.stores)
        for store, _ in work.makes if work else ():
            stores[store] = Segment(save.economy.time, 0, 0)   # room for what it makes
        return replace(save, economy=replace(save.economy, days={**save.economy.days, PLAYER: day}, orders=orders, mixes=mixes, stores=stores))

    def moved(of: Save, line: str) -> dict[str, int]:
        return {s.store: r.rate * 3600 for s in wire_view(view(of, made)).stores for r in s.sources if r.source == line}

    by_hand = [c.card for c in lines_in(on("", 0), made) if c.hour and not ((work := made.cards[CardId(c.card)].standing) and work.by_itself)]
    for line in by_hand:
        done = on(line, share)
        [card] = [c for c in wire_view(view(done, made)).cards if c.card == line]
        assert card.hour
        said = {**{p.store: -p.need_units for p in card.hour.price}, **{m.store: m.units for m in card.hour.makes}}
        before, after = moved(on(line, 0), line), moved(done, line)
        for store, rate in after.items():
            assert rate - before.get(store, 0) == pytest.approx(said[store] * share / 10_000, abs=7_200), (line, store)   # a rate is whole units a second
        checked |= {line} if after != before else set()
    assert checked, "no line moved a store"
