"""Design's 1169 over the real sheets: whoever lies in the town has their face clear of everybody and of every building."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PlaceId
from ashfall_app.game.drawn import Layer, Light, Picture
from ashfall_app.game.town import picture
from ashfall_app.game.town.figures import corners, grounds_of
from ashfall_app.game.town.lying import LYING, before, faces_clear
from tests.design.town.players import visits
from tests.design.town.test_town_places import STRETCHES, sheets


def covered(made: Catalogue, seen: Picture) -> list[str]:
    """Each one lying there with something over their face."""
    spots = [s for s in made.screens if s.kind == "spots" and s.fields["picture"] == seen.picture]
    stood = {(p.x, p.y) for p in seen.pieces if p.layer is Layer.STANDING}
    walls = [corners(s.fields["box"]) for s in spots if grounds_of([s]).get(s.id) in stood]
    return [f"{f.person} {f.pose} {f.x}, {f.y}" for f in seen.figures if f.pose in LYING
            and (not faces_clear(f, [o for o in seen.figures if o is not f]) or before(f, walls) != f)]


@pytest.mark.parametrize("stretch", STRETCHES)
def test_nobody_who_lies_has_their_face_covered(made: Catalogue, stretch: str) -> None:
    *_, last = visits(made, sheets()[:STRETCHES.index(stretch) + 1])
    seen = picture(made, last, PlaceId("town"), Light.NIGHT)
    assert seen is not None and any(f.pose in LYING for f in seen.figures)
    assert covered(made, seen) == []
