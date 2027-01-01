"""The colours recipes name: `RAMPS` run dark to light, `INKS` are single pixels' colours, a ramp's own shades among them
(`hide0` its darkest). Made things are warm, the found world is cool (draw/props.py)."""
from __future__ import annotations

Rgb = tuple[int, int, int]


def _rgb(text: str) -> tuple[Rgb, ...]:
    return tuple((int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)) for h in text.split())


RAMPS: dict[str, tuple[Rgb, ...]] = {name: _rgb(text) for name, text in {
    "iron": "22252b 4a4f57 7b8086 a9adb0",
    "blackiron": "15161a 2b2d33 454850 6b6f77",
    "lead": "25282e 4d525a 757b84 9a a0a6".replace("9a a0a6", "9aa0a6"),
    "stone": "33333a 5f5f64 8b8b8c b9b7b2",
    "brownstone": "38322e 655c53 8f8475 b8ad9a",
    "wood": "3c2620 6c4630 9a6b42 c79c66",
    "greywood": "2e2b2b 5a544f 857d74 aba397",
    "wetwood": "2b2024 503f3c 75604f 9a8468",
    "hide": "43291f 7a5238 a87c55 cfab7e",
    "bear": "1c1412 33241d 4e382b 6e5340",
    "linen": "5a5046 948873 c4b89c e6ddc4",
    "cord": "43321f 7a6138 a88c55 cdb67f",
    "sacking": "3e3226 6f5c43 9c8562 c2ac86",
    "clay": "46281f 7d4b36 ab7150 cf9b75",
    "earth": "241b18 41322a 5f4b3c 7d6753",
    "mud": "17120f 2c231c 43362b 5c4c3c",
    "ash": "4a4d52 7c8084 a6a9aa cfd0cd",
    "dead": "3a332c 675b4b 92836a b5a688",
    "thatch": "4a3821 846637 b39452 d6bd7c",
    "tallow": "6b5a3f a8946a d6c79c f0e8cc",
    "tan": "2d1a12 4f2f1e 74492c 96653f",
    "broth": "5a3a1e 8f6230 b9893f d8b066",
    "meat": "3d1518 742b2c a54b43 cf8372",
    "dried": "2a1413 4d2320 713a2d 94573f",
    "frost": "6f8296 9fb2c2 c8d6de eef4f6",
    "dullteal": "1f3438 35565a 557b7c 86a5a1",
    "green": "23301f 42563a 667d50 93a573",
    "wolf": "23252b 474a50 73757a a3a4a3",
    "deer": "33221b 654532 936b4d c3a07c",
    "birch": "2e3238 7d8284 b8bab5 dedfd8",
    "char": "0f0e10 1f1d1f 34302f 4f4945",
    "crow": "121218 24262e 3a3f4a 5b6573",
    "soot": "121218 17181e 1d1f27 292c36",
    "ember": "5a1a10 b0401a ee8a2c ffd873",
    "fire": "cd281a ff502e ffa04e ffda7b",
    "white": "6d7078 a3a6aa d2d2cd f4f1e6",
    "red": "3b1216 71232a a23a3a c9685a",
    "bone": "2e2428 706254 9e8e72 ccbe9a f0e6c8",
    "brass": "2e2428 623e22 966228 ce983e fad678",
    "chitin": "2c2a30 4a4a52 686970 8a8c90 b2b5b4 d4d6d0",
    "hot": "601e1c a62c1e de5424 fa9c3e",
    "ice": "3f5d78 6d92ad a3c4d6 dceef4",
    "blue": "1f2a40 35486b 566f94 88a0b8",
    "olive": "2a2a1c 4a4a2c 6e6c40 98955f",
    "slate": "252b35 404a57 616e7e 8e9ba6",
    "rust": "3a1a12 69301d 96492a bd7346",
    "ginger": "54230f 8a4119 bb6a2c dc9c58",
    "darkhair": "1e1716 3a2a24 5b4235 7d5f4b",
    "plum": "2d2230 4c3a4f 6e5870 957d92",
    "greyhair": "3c3f45 6a6f75 9a9fa3 c6c9c8",
}.items()}

INKS: dict[str, Rgb] = {name: _rgb(text)[0] for name, text in {
    "black": "141216", "outline": "2b2024", "rust": "8f4a26", "wire": "8e9296", "peg": "6c4630", "pale": "e6ddc4",
    "white": "f4f1e6", "ash": "b9bbba", "frost": "dce8ee", "flame": "ffb347", "glow": "ffe29a", "blood": "6d1f20",
    "cord": "a88c55", "seed": "4b3a26", "soot": "1f1d1f", "bark": "4e382b", "grease": "e0c98c", "wool": "e8e2d2",
    "wood": "9a6b42", "woodlight": "c79c66", "wooddark": "6c4630", "earth": "41322a", "mud": "2c231c", "stone": "8b8b8c",
    "stonedark": "5f5f64", "water": "557b7c", "hide": "a87c55", "red": "a23a3a", "green": "667d50", "blue": "566f94",
    "ink": "2b2730", "straw": "d6bd7c", "clay": "ab7150", "print": "3a3a40", "linen": "c4b89c", "bone": "e2dac2",
}.items()} | {f"{ramp}{i}": shade for ramp, shades in RAMPS.items() for i, shade in enumerate(shades)}
