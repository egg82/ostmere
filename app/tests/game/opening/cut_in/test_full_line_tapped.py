"""A tap of a line whose stores are all full is refused, and the view says the same. From Next it waits there."""


from ashfall_app.design.catalogue import Catalogue
from ashfall_app.game.api import view, visit
from ashfall_app.game.save import Save
from tests.economy.small import HOUR, line
from tests.game.joined import start


def there(catalogue: Catalogue, planks: int, ore: int = 500) -> Save:
    """An hour on, in which the town saws a plank and a third."""
    return visit(start(catalogue, ore=ore, planks=planks), catalogue, HOUR, True).save
