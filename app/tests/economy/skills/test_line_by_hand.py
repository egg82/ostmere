"""What a rate gives `per: hand_hour` on a line of the mix (ruling 520): by the hands on it alone, whatever makes its work go faster or
yield more, in a mix by its share and tapped, with the page open and closed."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import CardTarget, Do, Effect, On, Per
from ashfall_app.design.ids import OPENING, PLAYER, EffectId
from ashfall_app.economy.state import CardShare, Day, Learned, Mix, QueuedRun
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.state import Segment
from ashfall_app.game.actions import SetQueue
from ashfall_app.game.api import Done, act, advance, visit
from ashfall_app.game.save import Save
from tests.economy.skills.test_skills import CRAFT, lift
from tests.economy.small import HOUR, begun, line, rate, small, there
from tests.economy.towns import holding
from tests.game.joined import book, start

LINE, BESIDE = CardId("line"), CardId("beside")
LEVELS = Fraction(11, 10) ** 3
"""What three levels make an hour worth."""
THREE_UP = {CRAFT: Learned(Segment(0, 19 * HOUR, 0), (EffectId("first"),))}
BY_HAND = replace(rate("fills", On.STORE, "camp", 3600, Per.HAND_HOUR), each=(CardTarget(LINE),))


def lines() -> tuple[Card, ...]:
    """Neither ends within the hour that is played."""
    return tuple(replace(line(name, makes), stretch=OPENING, work_hh=(Case(ALWAYS, Fraction(50)),), skill=(Case(ALWAYS, CRAFT),))
                 for name, makes in (("line", {"stones": 4}), ("beside", {"roots": 4})))


def made() -> Catalogue:
    town = book(*lines())
    room = rate("room", On.CAP, "camp", 5000, Per.STANDING, Do.SET)
    return replace(town, people={}, effects={**town.effects, **{e.id: e for e in (lift("first"), BY_HAND, room)}})


def played(save: Save, catalogue: Catalogue, opened: bool) -> Save:
    """An hour, in one piece with the page closed, and looked at every ten minutes with it open."""
    at = save.economy.time
    if not opened:
        return advance(save, catalogue, at + HOUR).save
    for n in range(1, 7):
        save = visit(save, catalogue, at + n * HOUR // 6, n == 1).save
    return save


@pytest.mark.parametrize("opened", [False, True])
@pytest.mark.parametrize(("shares", "hands"), [({"line": 10_000}, Fraction(1)), ({"line": 2_500, "beside": 7_500}, Fraction(1, 4)), (None, Fraction(1))])
def test_an_hour_fills_it_by_the_hands_and_not_by_the_levels(shares: Mapping[str, int] | None, hands: Fraction, opened: bool) -> None:
    """None is the line tapped, while a mix without it runs."""
    catalogue = made()
    save = start(catalogue, dry_wood=12)
    save = replace(save, economy=replace(save.economy, skills=THREE_UP))
    mix = Mix(MixId("m"), "m", tuple(CardShare(CardId(c), n) for c, n in (shares or {"beside": 10_000}).items()))
    save = replace(save, economy=replace(save.economy, mixes=(mix,), days={PLAYER: Day(mix.id)}))
    if shares is None:
        sent = act(save, catalogue, save.economy.time, SetQueue((QueuedRun(LINE),)), save.actions)
        assert isinstance(sent, Done)
        save = sent.save
    after = played(save, catalogue, opened).economy
    assert there(after, "stones") == pytest.approx(4 * LEVELS * hands, abs=1e-3)
    assert there(after, "camp") == pytest.approx(3600 * hands, abs=1e-3)


@pytest.mark.parametrize("on", [
    replace(rate("twice", On.YIELD, "camp", 2, Per.STANDING, Do.TIMES), within=(CardTarget(LINE),)),
    rate("more", On.YIELD, "camp", 2, Per.DAY, Do.TIMES), rate("double", On.YIELD, "stones", 2, Per.STANDING, Do.TIMES)])
def test_no_rate_on_the_work_makes_it_more(on: Effect) -> None:
    table = begun(holding(), small(BY_HAND, on, cards=lines()), hands={"line": Fraction(1, 2)}).now().table
    assert table.rates[StoreId("camp")] == 1800
    assert table.hands[LINE] == Fraction(1, 2)


def test_a_line_that_is_closed_fills_nothing() -> None:
    shut = tuple(replace(c, standing=replace(c.standing, retired_by=ALWAYS)) for c in lines() if c.standing)
    assert not begun(holding(), small(BY_HAND, cards=shut), hands={"line": 1}).now().table.rates.get(StoreId("camp"))


def test_a_line_that_waits_for_room_fills_nothing() -> None:
    """Main pauses a card that would lose what it makes, and the hands on it do nothing until there is room."""
    takes = tuple(replace(c, standing=replace(c.standing, takes=((StoreId("roots"), Fraction(1)),))) for c in lines() if c.standing)
    now = begun(holding(stones=36, roots=9), small(BY_HAND, cards=takes[:1]), hands={"line": 1}).now().table
    assert not now.rates.get(StoreId("stones")) and not now.rates.get(StoreId("camp"))
