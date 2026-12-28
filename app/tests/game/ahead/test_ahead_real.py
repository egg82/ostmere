"""Both, on the compiled sheets."""
from dataclasses import replace

from ashfall_app.design.cards import ByParty
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.placing.on_crew import in_town
from ashfall_app.economy.stages import goes, only_read
from ashfall_app.economy.steps import Forecast
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Refusal
from ashfall_app.game.api import advance, forecast, new_save, party, visit
from ashfall_app.game.views.choices import Party
from ashfall_app.game.show.desk import desk
from ashfall_app.game.known import Seam
from tests.economy.small import HOUR
from tests.game.late_save import Ids, late_save
from tests.game.past_opening import past_opening
from tests.story.conftest import made

__all__ = ["made"]
HALF = 12 * HOUR


def test_what_it_says_of_a_new_game_is_what_then_happens(made: Catalogue) -> None:
    save = visit(past_opening(new_save(made, 7, 20 * HOUR), made), made, 0, True).save
    stores = dict(save.economy.stores)
    for store in map(StoreId, ("damp_wood", "dry_wood", "stones", "roots")):  # as near to the room of 72 as to 36, so one fills
        stores[store] = put(stores[store].start_value + units(36), save.economy.time)
    save = replace(save, economy=replace(save.economy, stores=stores))
    got = forecast(save, made, HALF)
    assert isinstance(got, Forecast) and got.until == HALF and got.landings and got.fills
    then = advance(save, made, HALF)
    first = {f.card: f.at for f in reversed(then.finished)}
    assert {x.card: x.at for x in got.landings} == {x.card: first.get(x.card) for x in got.landings}
    for store, at in got.fills.items():
        before, there, later = (advance(save, made, t).save.economy.stores[store].start_value for t in (at - 1, at, at + 1))
        assert before < there and later <= there


def test_the_late_save_of_a_catalogue_can_be_looked_ahead_from(made: Catalogue) -> None:
    save = late_save(Ids.of(made))
    got = forecast(save, made, save.economy.time + 1)
    assert isinstance(got, Forecast)


def test_every_party_card_on_the_late_saves_screen_can_be_asked_about(made: Catalogue) -> None:
    jobs = [c for c in made.cards.values() if isinstance(c.doer, ByParty) and goes(c) and c.stages is None]
    made = replace(made, cards={**made.cards, **{c.id: replace(c, when=ALWAYS) for c in jobs}})
    save = late_save(Ids.of(made))
    d = desk(save, made, Seam())
    there = {PLAYER, *in_town(d.at.town)}
    asked = [c for c in d.cards if isinstance(c.doer, ByParty) and not only_read(c) and not c.at_share]
    assert len(asked) > 5
    for card in asked:
        got = party(save, made, card.id, ())
        come = set(card.doer.come if isinstance(card.doer, ByParty) else ())
        assert isinstance(got, Party) and come & there <= {p for p, _ in got.others} | set(got.people)
        assert {p for p, kept in got.others if not isinstance(kept, Refusal)} | set(got.people) <= there  # somebody out of town is only read (1017)
