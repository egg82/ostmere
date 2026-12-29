"""478: raw meat and smoked strips share the cellar's cap one for one, however both move, and cutting the span changes nothing."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.parts.kept import Holder
from ashfall_app.economy.loop import Instant
from ashfall_app.economy.state import Economy
from tests.economy.small import Played, begun, line, rate, small, there, through
from tests.economy.towns import holding

HOUR, OWN, ROOM = 3600, 36, 48
CELLAR = replace(rate("cellar", On.CAP, "meat", ROOM, Per.STANDING, Do.SET), held_in=Holder.CELLAR)
SNARES, SMOKE = line("snares", {"meat": 5}), line("smoke", {"smoked_strips": 6}, {"meat": 1})
POT = line("pot", {"meals": 1}, {"meat": Fraction(7, 3)})
WALKS = line("walks", {"cord": 1}, {"smoked_strips": Fraction(11, 7)})


class Looked(Played):
    looks = 0
    most = Fraction(0)

    def now(self) -> Instant:
        self.looks += 1
        over = [max(Fraction(0), there(self.economy, s) - OWN) for s in ("meat", "smoked_strips")]
        self.most = max(self.most, sum(over, Fraction(0)))
        return super().now()


def went(cards: tuple[Card, ...], stops: list[int], meat: int, strips: int) -> tuple[Economy, int, Fraction]:
    economy, looks, most = holding(meat=meat, smoked_strips=strips), 0, Fraction(0)
    first = begun(economy, small(CELLAR, cards=cards), hands={c.id: 1 for c in cards})
    for stop in stops:
        loop = Looked(economy, first.plan.catalogue, first.given, first.asks)
        through(loop, stop)
        economy, looks, most = loop.economy, looks + loop.looks, max(most, loop.most)
    return economy, looks, most


@pytest.mark.parametrize("cards", [(SNARES, SMOKE), (SNARES, SMOKE, POT), (SMOKE, POT), (SMOKE, POT, WALKS), (SNARES, SMOKE, POT, WALKS)])
@pytest.mark.parametrize(("meat", "strips"), [(50, 50), (60, 60), (84, 20), (30, 80)])
def test_r478_both_stores_never_hold_more_than_the_cellar_over_their_own(cards: tuple[Card, ...], meat: int, strips: int) -> None:
    end = 30 * HOUR
    whole, looks, most = went(cards, [end], meat, strips)
    assert most <= ROOM and looks < 250
    assert went(cards, [*(n * 7919 for n in range(1, 13)), end], meat, strips)[0] == whole
    assert went(cards, [*(n * 1801 + 1 for n in range(1, 55)), end], meat, strips)[0] == whole


def test_r478_what_fills_both_fills_the_cellar() -> None:
    cards = SNARES, line("racks", {"smoked_strips": 6})
    whole, _, most = went(cards, [30 * HOUR], 30, 30)
    assert most == ROOM == there(whole, "meat") + there(whole, "smoked_strips") - 2 * OWN
    assert went(cards, [4 * HOUR, 9 * HOUR, 30 * HOUR], 30, 30)[0] == whole
