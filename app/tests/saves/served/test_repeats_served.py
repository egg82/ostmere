"""Repeats through the saves service and the API's Step (contract/time/repeats.txt, "Repeats"): each decision's context is logged
as it is made, and every written Step serves the counts read back from the log. Rules: the opening's with everything
unlocked, and its own [repeat_offers]."""
from dataclasses import replace

import pytest
from sqlalchemy import Engine

from ashfall_app import engine as e
from ashfall_app.api import models as w
from ashfall_app.api.service import Game
from ashfall_app.db import saves as rows
from ashfall_app.rules.schema import Opening
from ashfall_app.saves.interface import Played, Ruleset
from ashfall_app.saves.service import PgSaves
from tests.fake_clock import FakeClock

A, B = e.CardId("gather_wood"), e.CardId("scavenge")
M0, M1 = e.MixId("m0"), e.MixId("m1")


@pytest.fixture
def open_rs(rs: Ruleset) -> Ruleset:
    return replace(rs, rules=replace(rs.rules, opening=None))


@pytest.fixture(scope="module")
def open_game(rs: Ruleset, shipped_opening: Opening) -> Game:
    """Built once for the module's tests; they only read it."""
    return Game(shipped_opening, replace(rs, rules=replace(rs.rules, opening=None)))


@pytest.fixture
def open_saves(engine: Engine, open_rs: Ruleset, clock: FakeClock) -> PgSaves:
    return PgSaves(engine, open_rs, clock)


def decide(saves: PgSaves, account: int, played: Played, clock: FakeClock, verb: e.Verb, wait: int = 30) -> Played:
    clock.tick(wait)
    return saves.decide(account, played.save_id, verb, after=played.decisions)


def test_the_nth_tap_outside_the_running_mix_is_served(open_rs: Ruleset, open_game: Game, account: int,
                                                       clock: FakeClock, engine: Engine):
    assert open_rs.repeats is not None
    r = replace(open_rs.repeats, hand_taps=2)   # two taps are counted as any number are
    open_saves = PgSaves(engine, replace(open_rs, repeats=r), clock)
    _, p = open_saves.create(account)
    p = decide(open_saves, account, p, clock, e.SaveMix(e.Mix(M0, (e.CardShare(A, e.BP),))))
    p = decide(open_saves, account, p, clock, e.SwitchMix(M0))
    for _ in range(r.hand_taps - 1):
        p = decide(open_saves, account, p, clock, e.TapCard(B))
    p = decide(open_saves, account, p, clock, e.TapCard(A))   # in the mix: never counted
    assert p.failed is None and p.repeats.taps == ()
    p = decide(open_saves, account, p, clock, e.TapCard(B))
    assert p.repeats.taps == ((B, r.hand_taps),)
    step = open_game.step(p)
    assert step.repeats == w.Repeats(taps=[w.RepeatedTap(card=B, count=r.hand_taps)], switches=[])
    with engine.connect() as conn:
        logged = rows.decisions_after(conn, p.save_id, 0)
    assert len(logged) == p.decisions and all(d.context is not None for d in logged)
    clock.tick(r.hand_taps_within_s)
    assert open_saves.advance(account, p.save_id).repeats.taps == ()   # the window moved past the first tap


def test_a_repeated_switch_under_a_chip_is_served(open_saves: PgSaves, open_rs: Ruleset, account: int,
                                                  clock: FakeClock):
    r = open_rs.repeats
    assert r is not None
    _, p = open_saves.create(account)
    for m, card in ((M0, A), (M1, B)):
        p = decide(open_saves, account, p, clock, e.SaveMix(e.Mix(m, (e.CardShare(card, e.BP),))))
    for _ in range(r.switches):
        p = decide(open_saves, account, p, clock, e.SwitchMix(M0), wait=5)
        p = decide(open_saves, account, p, clock, e.SwitchMix(M1), wait=5)
    chips = e.view(p.save, open_rs.rules).chips
    assert chips   # control: a chip shows, so the switches count
    assert {(chip, mix) for chip, mix, n in p.repeats.switches if n == r.switches} >= {(chips[0], M0), (chips[0], M1)}


def test_a_card_tapped_on_enough_visits_apart_is_served(engine: Engine, open_rs: Ruleset, account: int,
                                                        clock: FakeClock):
    assert open_rs.repeats is not None
    r = replace(open_rs.repeats, visits=3, visit_taps=2, visit_gap_s=60)   # the log read numbers visits of any length
    open_saves = PgSaves(engine, replace(open_rs, repeats=r), clock)
    _, p = open_saves.create(account)
    p = decide(open_saves, account, p, clock, e.SaveMix(e.Mix(M0, (e.CardShare(A, e.BP),))))
    p = decide(open_saves, account, p, clock, e.SwitchMix(M0))
    apart = r.visit_gap_s + 1   # a new visit each time
    p = decide(open_saves, account, p, clock, e.TapCard(B), wait=apart)
    p = decide(open_saves, account, p, clock, e.TapCard(B))   # inside the last visit: still that one
    assert p.repeats.taps == (), "taps inside one visit count as one"
    p = decide(open_saves, account, p, clock, e.TapCard(B), wait=apart)
    assert p.repeats.taps == ((B, r.visit_taps),)
    assert open_saves.advance(account, p.save_id).repeats.taps == ((B, r.visit_taps),)   # a read counts the same
