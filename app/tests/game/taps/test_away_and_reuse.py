"""854: time away in mid-round, and the reuse of settled towns with a tap's bar and the mix's under way."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.settling import alike
from ashfall_app.economy.settling.instant import Instant
from ashfall_app.economy.state import Economy
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.taps.test_tap_a_round import MIX, later, made, tap, town, whole

__all__ = ["made", "town", "whole"]


@pytest.mark.parametrize(("card", "span"), [("cook_pot", HOUR // 3), ("hand_on_stone", HOUR + 600)], ids=["line", "job"])
def test_time_away_in_mid_round_is_the_same_in_one_step_and_in_thirty(town: Save, made: Catalogue, card: str, span: int) -> None:
    run = later(tap(town, made, card), made, 100)
    assert view(run, made).days[0].job == card
    one, thirty = later(run, made, span), later(run, made, span, 30)
    assert one.economy == thirty.economy and view(one, made).days[0].running == MIX


def test_a_town_that_is_reused_comes_to_the_same(town: Save, made: Catalogue, monkeypatch: pytest.MonkeyPatch) -> None:
    """A tap's bar with the mix after it, asked every minute, with settled towns reused and with every one settled anew."""
    used = list[object]()
    like = alike.Settled.like

    def counted(self: alike.Settled, economy: Economy, stands: object) -> Instant | None:
        if (got := like(self, economy, stands)) is not None:
            used.append(got)
        return got

    def never(*_: object) -> None:
        return None

    def played() -> Save:
        return later(tap(town, made, "dig_roots"), made, 720, 12)
    monkeypatch.setattr(alike.Settled, "like", counted)
    reused = played()
    assert used, "nothing was reused, so this shows nothing"
    monkeypatch.setattr(alike.Settled, "like", never)
    monkeypatch.setattr(alike.Rested, "like", never)
    assert played().economy == reused.economy
