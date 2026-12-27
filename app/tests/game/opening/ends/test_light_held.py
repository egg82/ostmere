"""At the hand-over the light doesn't jump (ruling 547a): it stays as the story left it until the clock's next dawn or nightfall."""


from ashfall_app.game.api import view
from ashfall_app.game.drawn import Light
from ashfall_app.game.save import Save
from tests.game.opening.test_handover import made


def light(save: Save) -> Light:
    got = view(save, made()).picture
    assert got is not None
    return got.light
