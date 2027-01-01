"""Pieces, or some of their states, that need a function: what a stack of layers can't say. Each takes the row's parts,
cut, and gives states by name; a recipe of the same piece may build on them."""
from __future__ import annotations

from collections.abc import Callable, Sequence

from PIL import Image

from pieces.forms import animals, boards, cuts, effects, indoors, laid, land, lying, nests, stones
from pieces.forms.late import made
from pieces.recipe import States

Form = Callable[[Sequence[Image.Image]], States]
FORMS: dict[str, Form] = {
    "bog": laid.bog, "crop_strip": laid.crop_strip, "stone_rooms": laid.stone_rooms, "night_road": laid.night_road, "pole_bridge": laid.pole_bridge,
    "broken_shell": stones.broken_shell, "cairns": stones.cairns, "deer_and_elk": animals.deer_and_elk, "paper_nests": nests.paper_nests, "round_hearth": stones.round_hearth,
    "cellar_stores": indoors.cellar_stores, "hall_inside": indoors.hall_inside, "maps": indoors.maps,
    "second_ridge": land.second_ridge, "stumps": land.stumps, "tally_boards": boards.tally_boards, "short_drying_wall": land.short_drying_wall} | cuts.ALL | effects.ALL | lying.ALL | made.ALL
