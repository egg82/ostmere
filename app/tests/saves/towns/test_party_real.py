"""The party board of every card with a party on the compiled sheets, asked over HTTP (SC27)."""
from dataclasses import dataclass, replace
from typing import Any

import pytest

from ashfall_app.api.game import routes
from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import ByParty
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.economy.stages import goes
from ashfall_app.game.api import new_save, view
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show import party
from ashfall_app.game.screen import View
from ashfall_app.game.show.desk import Desk, desk
from ashfall_app.saves.towns.service import Now
from tests.economy.small import HOUR
from tests.saves.towns.conftest import EVENING, Town
from tests.story.conftest import made

__all__ = ["made"]


class Still:
    """The towns service for one save that doesn't move: what it costs to bring a town up to now isn't the board's."""

    def __init__(self, save: Save, catalogue: Catalogue) -> None:
        self.save, self.held = save, catalogue

    def catalogue(self) -> Catalogue:
        return self.held

    def read(self, account_id: int, after: int) -> Now:
        return Now(self.save)


@dataclass(frozen=True)
class Full:
    """Every card with a party on screen with its odds known and everybody in town, so that the board has the most to name."""
    game: Catalogue
    save: Save
    once: Desk
    shown: View


@pytest.fixture(scope="module")
def full(made: Catalogue) -> Full:
    cards = {c.id: replace(c, when=ALWAYS, odds_known=ALWAYS) for c in made.cards.values() if isinstance(c.doer, ByParty)}
    game = replace(made, cards={**made.cards, **cards}, people={p: (Case[bool](ALWAYS, True),) for p in made.people})
    save = new_save(game, 7, 20 * HOUR)
    return Full(game, save, desk(save, game, Seam()), view(save, game))


def test_every_card_with_a_party_answers_for_its_usual_party_and_for_nobody(town: Town, full: Full, monkeypatch: pytest.MonkeyPatch) -> None:
    game, save, once, shown = full.game, full.save, full.once, full.shown
    cards = [c for c in game.cards.values() if isinstance(c.doer, ByParty)]
    assert town.post("", EVENING).status_code == 200
    town.game.app.state.services = replace(town.game.app.state.services, towns=Still(save, game))

    def the_desk(*_: object) -> Desk:
        return once

    monkeypatch.setattr(party, "desk", the_desk)   # one town for all the asking, so it is worked out once

    def the_view(*_: object) -> View:
        return shown

    monkeypatch.setattr(routes, "_view", the_view)   # and one view for every refusal, which carries it
    usual = {c.card: c.usual for c in wire_view(shown).cards}
    answered, odds = {c.id for c in cards if goes(c) and not c.at_share}, 0   # the rest take nobody who is picked
    for card in cards:
        for people in {tuple(usual.get(card.id, ())), ()}:
            got: Any = town.post("/party", {"after": save.actions, "card": card.id, "person_ids": people})
            assert got.status_code == 200, (card.id, people, got.text)
            assert got.json()["kind"] == ("party" if card.id in answered else "refused"), (card.id, got.text)
            odds += any(o["odds"] and o["odds"]["chances"] for o in got.json().get("party", {}).get("others", ()))
    assert len(answered) > 200 and odds > 20, (len(cards), len(answered), odds)
