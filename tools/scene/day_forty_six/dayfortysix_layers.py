"""Day forty-six's layers (app/ashfall_app/rules/days/week_seven/day_forty_six.toml), in the groups build.py splices into
its draw order: the cart at the gate, covered, from W14 until first light (`gate:cart`, a window on `cold_clock`, B32's
clock), and the owl on the hall's ridge at dusk 49 (`ridge:owl`, W16, for dusk's hour on the night's clock). Night 49's
grade is in frame/grades.py; the dry room's window waits on B33 (day_forty_five's `dry_room_lit`). The post and the
road are past the wall, the scribes' table is inside the hall, and the kin and the two from the fog work off the scene
(their lanes' `by_day`), so the rest is lines. The cart is the farm kit's loaded hay cart, its load recoloured to
sacking; the owl is the animal kit's perched owl, grown to a man's height.

Story spoilers (content/team/week-seven/week-seven.md, Art): never shown to the owner."""
from __future__ import annotations

from PIL import Image

from day_four.dayfour_creatures import WORLD
from day_one.dayone_poses import outlined
from day_two.daytwo import cut
from draw import kit
from draw.place import canvas, put
from frame.output import Layer

CART_AT = "feature:post_cold&store:cold_clock@44..48"
"""W14 (`cold_clock` 44, hours since B32) until first light four hours on."""
OWL_AT = "feature:week_seven_end&store:night_49@0..20"
"""W16 at dusk 49, for the hour before the night grade (`night_49` 20, twentieths of an hour)."""
FARM = "tf_farmandfort/ff_master_tile_sheet.png"
LOADED_CART = (592, 213, 619, 238)
"""The farm kit's hay cart, loaded."""
CART_FEET = (292, 166)
"""The cart's bottom centre: just inside the gate, between its lamps."""
SACKING = kit.Grade(sat=0.15, mul=(0.92, 0.92, 0.9), bright=0.62, contrast=1.0)
"""The load drained and darkened to a grey cloth over what the cart carries."""
OWLS = "TimeFantasyAnimals2/TimeFantasyAnimals2/1x/owl_sit.png"
OWL = (0, 0, 42, 36)
"""The perched owl's first frame, facing out."""
PALE_OWL = kit.Grade(sat=0.3, mul=(1.0, 1.0, 1.04), bright=1.35, contrast=1.15)
OWL_FEET = (692, 141)
"""On the hall's ridge, left of its chimney, the cat's ridge (day_thirty_one) a little to its left."""


def cart() -> Image.Image:
    """The cart, its load covered: hay-coloured pixels (yellow, bright) taken to sacking, the wood kept."""
    piece = kit.load(FARM).crop(LOADED_CART)
    r, g, b, a = piece.split()
    hay = kit.point(Image.merge("RGB", (r, g, b)).convert("HSV").getchannel("S"), lambda v: 255 if v > 90 else 0)
    hay = Image.composite(hay, Image.new("L", piece.size), kit.point(b, lambda v: 255 if v < 140 else 0))
    hay = Image.composite(hay, Image.new("L", piece.size), kit.point(g, lambda v: 255 if v > 150 else 0))
    load = kit.grade(piece, **SACKING)
    piece = Image.composite(load, kit.grade(piece, **WORLD), hay)
    piece.putalpha(a)
    sprite = kit.up(piece.crop(a.getbbox()))
    out = canvas()
    put(out, sprite, CART_FEET[0] - sprite.width / 2, CART_FEET[1] - sprite.height)
    return out


def owl() -> Image.Image:
    """Lifted pale and outlined as the camp's people are, so it holds against the palisade behind it at dusk."""
    sprite = cut(OWLS, OWL)
    sprite = kit.grade(kit.resize(sprite, (sprite.width * 3, sprite.height * 3)), **PALE_OWL)
    out = canvas()
    put(out, sprite, OWL_FEET[0] - sprite.width / 2, OWL_FEET[1] - sprite.height)
    return outlined(out)


def world_layers() -> list[Layer]:
    return [Layer(id="gate_cart", img=cart(), when=CART_AT),
            Layer(id="owl_ridge", img=owl(), when=OWL_AT)]
