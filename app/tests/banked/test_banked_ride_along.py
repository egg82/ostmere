"""A mix edit carries the trips' shares (tests/dayone/player/sinks.py, ride_along): two trips drawing one store are not
both turned off the same ledger, since each read assumes it alone takes up the line's whole fall and together they
overshoot, the next look reading the opposite way."""
from dataclasses import replace

import pytest

from ashfall_app.engine import (
    Amount, CardDef, CardId, CardShare, Mix, MixId, Rules, Save, SaveMix, SwitchMix, TapCard, Unlock, UnlockKind, advance,
    decide, new_save, view,
)
from tests.banked.chapter import GATHER, HOUR, RATE, WOOD, rules
from tests.dayone.player import sinks
from tests.dayone.player.sinks import Trip

A, B = CardId("trip_a"), CardId("trip_b")
TRIPS = (Trip(A, WOOD), Trip(B, WOOD))


def two_trips() -> Rules:
    """The fixture's gatherer and two trips that each take wood, both open; the fixture's own sinks never show."""
    r = rules(trip_at=10**9, comfort_at=10**9, offer_at=10**9)
    extra = tuple(CardDef(c, HOUR, inputs=(Amount(WOOD, 4 * RATE * HOUR),)) for c in (A, B))
    return replace(r, cards=(*r.cards, *extra), opening=(*(r.opening or ()), *(Unlock(UnlockKind.CARD, str(c)) for c in (A, B))))


def falling(r: Rules) -> Save:
    """A stocked wood store under a mix whose two trips draw it down."""
    s = advance(decide(new_save(r), r, 0, TapCard(GATHER)), r, 10 * HOUR)
    mix = Mix(MixId("m"), (CardShare(GATHER, 5000), CardShare(A, 2500), CardShare(B, 2500)))
    s = decide(decide(s, r, s.time, SaveMix(mix)), r, s.time, SwitchMix(mix.id))
    return advance(s, r, s.time + 60)


def shares(mix: Mix) -> dict[CardId, int]:
    return {c.card: c.share_bp for c in mix.components if isinstance(c, CardShare)}


@pytest.mark.xfail(strict=True, reason="ride_along turns every trip off one ledger")
def test_one_edit_turns_one_of_two_trips_on_a_falling_shared_line():
    r = two_trips()
    s = falling(r)
    v = view(s, r)
    assert next(ln for ln in v.ledger if ln.store == WOOD).net_per_hour < 0, "the fixture's line must fall, or no trip turns"
    active = next(m for m in s.mixes if m.id == s.active)
    out = sinks.ride_along(v, r, s, (SaveMix(active),), TRIPS)
    assert isinstance(out[0], SaveMix)
    edited = shares(out[0].mix)
    turned = [t.card for t in TRIPS if shares(sinks.with_share(active, t.card, edited[t.card])) == edited]
    assert edited != shares(active), "a trip on the falling line must still be turned"
    assert turned, f"both trips were turned off one ledger: {shares(active)} -> {edited}"
