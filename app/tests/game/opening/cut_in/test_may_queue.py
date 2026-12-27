"""Which cards of the opening can be put into Next, whether or not anybody can say when they start (SC22)."""


from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.game.views.choices import CardView
from tests.game.opening.player import catalogue

SCREEN, LINE, LATER = CardId("screen_fire"), CardId("woodcutting"), CardId("n1_cut")
"""LATER stands in for LINE once every beat is over."""


def cards(save: Save) -> dict[CardId, CardView]:
    return {c.card: c for c in view(save, catalogue()[0]).cards}
