"""Tasks drops a job by the two fields of the wire that say it is a crew's and not the player's (`crews_job`, and the player's
`may_add`). Held against the crew that each card names, in every kept save and in random ones, whether it could run or not."""
import json

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import CrewTarget
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.hands.people import in_town
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import view
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode
from ashfall_app.game.show.desk import desk
from tests.game.opening.late.stretches import FILE
from tests.game.opening.player import catalogue
from tests.game.shown.random_saves import random_save
from tests.story.conftest import made

__all__ = ["made"]


def another_crews(save: Save, made: Catalogue) -> list[tuple[str, bool]]:
    """Each card on the wire of a crew with somebody in it and not the player, and whether Tasks still has what it takes to list it."""
    got, town = wire_view(view(save, made)), desk(save, made, Seam()).at.town
    here: set[str] = set(in_town(town))
    members: dict[str, set[str | None]] = {}
    for record in made.crews:
        if record.crew not in members and town.facts.holds(record.when):
            members[record.crew] = {getattr(m.who, "person", None) for m in record.members if town.facts.holds(m.when)} & here
    out = list[tuple[str, bool]]()
    for card in got.cards:
        doer = made.cards[CardId(card.card)].doer
        if isinstance(doer, ByCrew) and isinstance(doer.crew, CrewTarget):
            who = members.get(doer.crew.crew, set())
            if who and PLAYER not in who:
                out.append((card.card, card.card in got.days[0].may_add or not card.crews_job))
    return out


def test_no_kept_save_leaves_another_crews_job_to_tasks() -> None:
    saves = [decode(json.dumps(json.loads(line)["save"])) for line in FILE.read_text(encoding="utf-8").splitlines()]
    seen = [row for save in saves for row in another_crews(save, catalogue()[0])]
    assert len(seen) >= len(saves) and [card for card, listed in seen if listed] == []


@pytest.mark.parametrize("seed", range(20))
def test_no_random_save_leaves_another_crews_job_to_tasks(made: Catalogue, seed: int) -> None:
    seen = another_crews(random_save(made, seed, seed % 2 == 1), made)
    assert [card for card, listed in seen if listed] == []
