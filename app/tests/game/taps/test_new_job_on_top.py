"""SC24: an everyday job is new until the player has tapped it, opened it or put it in a mix, Next or a rule."""


from ashfall_app.design.catalogue import Catalogue
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.game.work import CardChange, CardGroup
from tests.story.conftest import made


JOB, SNARES = CardId("cut_poles"), CardId("walk_snares")


def new(save: Save, made: Catalogue, card: CardId = JOB) -> bool:
    [shown] = [c for c in view(save, made).cards if c.card == card]
    assert shown.group is CardGroup.EVERY_DAY
    return CardChange.FIRST_SHOWN in shown.changes
