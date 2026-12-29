"""The board by the fire that the cuts are made in."""
from __future__ import annotations

from PIL import Image

from day_eleven.dayeleven_made import BOARD_AT
from draw import kit
from draw.place import canvas, put
from pieces.ops import halve, mul
from pieces.palette import INKS

SIGN = ("TimeFantasy_TILES_6.24.17/RPGMAKER/RMVX/tileB_outside.png", (32, 0, 64, 32))
"""The pack's signboard, on its post."""
ENDS, POST = 2, (5, 11)
"""How many columns each end of the board has, at the packs' 1x, and the columns of the post under it."""
FACE, UNDER, WIDE = 3, 9, 22
"""The first row of its face, the row under that, and how long the board is made."""
PLAIN = (FACE, 7, 8, FACE, 7, 8)
"""Rows of the sign that have no writing in them, for each row of the face."""


def _board() -> Image.Image:
    """The sign made longer, with bare plank where the writing was."""
    sign = halve(kit.load(SIGN[0]).crop(SIGN[1]))
    out, px = Image.new("RGBA", (WIDE, sign.height)), sign.load()
    assert px is not None
    post = sign.crop((2, UNDER + 1, 14, sign.height))
    out.paste(post, ((WIDE - post.width) // 2, UNDER + 1))
    for y in range(UNDER + 1):
        row = PLAIN[y - FACE] if FACE <= y < UNDER else y
        for x in range(WIDE):
            at = x if x < ENDS else 15 - (WIDE - 1 - x) if x >= WIDE - ENDS else 3 + (x * 5 + y * 3) % 10
            out.putpixel((x, y), kit.rgba(px, at, row))
    return mul(out, 0.8, 0.8, 0.84)


def tally(cuts: int) -> Image.Image:
    """So many cuts in the board, each with bare wood beside it."""
    board, out = _board(), canvas()
    for n in range(cuts):
        for y in range(FACE, UNDER - 1):
            board.putpixel((5 + 4 * n, y), (*INKS["ink"], 255))
            board.putpixel((6 + 4 * n, y), (*INKS["bone"], 255))
    put(out, kit.up(board), BOARD_AT[0] - board.width, BOARD_AT[1] - 2 * board.height)
    return out
