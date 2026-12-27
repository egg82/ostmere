"""What an hour of work takes and makes: on the row of a line that has no round (SC23), and under "Add job" for a job whose round
comes again and again (SC46). It is the player's hour with nothing else to do, so the job's share of a mix doesn't move it."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.api.game.work import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.cards import ByParty
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.hands.line_runs import whole
from ashfall_app.economy.hands.times import WORKED
from ashfall_app.economy.loads.lying import by_load
from ashfall_app.economy.state import CardShare, CardState, Mix
from ashfall_app.game.api import view
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.desk import desk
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


HOURLY = {"burn_charcoal", "dig_ore", "dig_stone", "dress_stone", "make_iron"}


def lines_in(save: Save, made: Catalogue) -> list[Card]:
    return [c for c in wire_view(view(save, made)).cards if (line := made.cards[CardId(c.card)].standing) and not line.meets]


def says(card: Card) -> bool:
    return bool(card.price or card.makes or card.hour and (card.hour.price or card.hour.makes))


def test_every_line_says_a_round_or_an_hour(made: Catalogue, late: Save, kept: tuple[Save, ...]) -> None:
    by_hour = set[str]()
    for save, made in ((late, made), *((save, catalogue()[0]) for save in kept)):
        town = desk(save, made, Seam()).at.town
        for card in lines_in(save, made):
            assert says(card), card.card
            has_round = whole(town, made.cards[CardId(card.card)]) > 0 or by_load(made.cards[CardId(card.card)])
            assert (card.hour is None) is has_round, card.card
            by_hour |= set() if has_round else {card.card}
    assert by_hour == HOURLY, by_hour


@pytest.fixture(scope="module")
def by_the_hour(made: Catalogue, late: Save) -> list[str]:
    """The late save's lines that say an hour."""
    return [c.card for c in lines_in(late, made) if c.hour]


def test_the_hour_does_not_move_with_the_jobs_share_of_the_mix(made: Catalogue, late: Save, by_the_hour: list[str]) -> None:
    lines = by_the_hour

    def hours(share: int) -> list[object]:
        mixes = tuple(replace(m, parts=tuple(CardShare(CardId(c), share) for c in lines)) for m in late.economy.mixes)
        assert mixes and PLAYER in late.economy.days
        return [c.hour for c in lines_in(replace(late, economy=replace(late.economy, mixes=mixes)), made) if c.card in lines]

    little = hours(100)
    assert little == hours(9_000) and len(little) == len(lines)
    assert set(lines) == HOURLY


@pytest.mark.parametrize("share", [10_000, 5_000], ids=["all_of_the_day", "half"])
def test_the_hour_is_what_the_stores_move_in_an_hour_of_all_the_players_day(made: Catalogue, kept: tuple[Save, ...], share: int) -> None:
    """A mix of the one line: the stores move by the share of the hour that the row says whole, of a round where it has one (854)."""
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

    by_hand = [c.card for c in lines_in(on("", 0), made) if (c.hour or c.round_hour) and made.cards[CardId(c.card)].stretch != OPENING and not ((work := made.cards[CardId(c.card)].standing) and work.by_itself)]
    for line in by_hand:
        done = on(line, share)
        [card] = [c for c in wire_view(view(done, made)).cards if c.card == line]
        hour = card.hour or card.round_hour
        assert hour
        said = {**{p.store: -p.need_units for p in hour.price}, **{m.store: m.units for m in hour.makes}}
        before, after = moved(on(line, 0), line), moved(done, line)
        for store, rate in after.items():
            assert rate - before.get(store, 0) == pytest.approx(said[store] * share / 10_000, abs=7_200), (line, store)   # a rate is whole units a second
        checked |= {line} if after != before else set()
    assert checked, "no line moved a store"


def test_a_job_that_comes_round_again_and_again_says_an_hour_of_its_round(made: Catalogue, late: Save, kept: tuple[Save, ...]) -> None:
    """One that ends says nothing, and neither does a party's, which "Add job" never offers."""
    said, ends = set[str](), set[str]()
    for save, of in ((late, made), *((save, catalogue()[0]) for save in kept)):
        town = desk(save, of, Seam()).at.town
        for card in wire_view(view(save, of)).cards:
            kind = of.cards[CardId(card.card)]
            again = (kind.standing is not None or kind.stages is None) and not isinstance(kind.doer, ByParty)
            assert (card.round_hour is not None) is (again and whole(town, kind) > 0), card.card
            (said if card.round_hour else ends if kind.stages else set[str]()).add(card.card)
    assert said and ends


@pytest.fixture(scope="module")
def offered(kept: tuple[Save, ...]) -> list[tuple[Save, list[Card]]]:
    """Each kept save with the rows that say an hour of a round that takes or makes."""
    made = catalogue()[0]
    return [(save, [c for c in wire_view(view(save, made)).cards if c.round_hour and (c.price or c.makes)]) for save in kept]


def test_the_round_by_the_hour_is_the_round_over_the_time_a_mix_takes_for_it(offered: list[tuple[Save, list[Card]]]) -> None:
    """A mix of the one job, begun from nothing: the row's figures for as long as the round lasts come to what the round takes and makes."""
    checked, mix, made = dict[str, int](), MixId("one"), catalogue()[0]
    for save, cards in offered:
        day = replace(save.economy.days[PLAYER], tap=None, active=mix, rules=(), bars={})
        orders = replace(save.economy.orders, queue=())
        for card in cards:
            ident = CardId(card.card)
            begun = {} if made.cards[ident].standing else {ident: CardState(work=Segment(save.economy.time, 0, 0))}
            economy = replace(save.economy, days={**save.economy.days, PLAYER: day}, orders=orders,
                              mixes=(Mix(mix, "one", (CardShare(ident, 10_000),)),), cards={**save.economy.cards, **begun},
                              tallies={k: n for k, n in save.economy.tallies.items() if k != WORKED + ident})
            done = wire_view(view(replace(save, economy=economy), made))
            [mixed] = [c for c in done.cards if c.card == card.card]
            if mixed.ready_at is None or not card.round_hour:
                continue
            took = mixed.ready_at - done.at
            figures = [(p.store, p.need_units, "takes") for p in card.price], [(m.store, m.units, "makes") for m in card.makes]
            by_hour = {p.store: p.need_units for p in card.round_hour.price}, {m.store: m.units for m in card.round_hour.makes}
            for round_, each in zip(figures, by_hour, strict=True):
                for store, units, sign in round_:
                    # the mix's end is in whole seconds, rounded up
                    assert each[store] * (took - 1) / 3600 < units * 1.001 and each[store] * took / 3600 > units * 0.999, (card.card, sign, store, took)
                    checked[card.card] = max(took, checked.get(card.card, 0))
    assert max(checked.values(), default=0) > 60, ("no long round was worked", checked)
