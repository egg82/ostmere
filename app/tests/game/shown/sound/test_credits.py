"""Credits (SC79): the CC BY names of the sounds and the music, each once, A to Z, with its licence, and nothing of the sound."""
from dataclasses import replace

from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.records import Screen
from ashfall_app.game.api import credits
from tests.story import small


def piece(ident: str, kind: str, *by: tuple[str, str]) -> Screen:
    fields: dict[str, object] = {"kind": kind, "file": f"{ident}.wav", "credit": "one text"}
    if by:
        fields["by"] = tuple({"name": name, "licence": licence} for name, licence in by)
    return Screen("pieces", ident, ALWAYS, fields)


def test_each_name_under_cc_by_once_a_to_z_with_its_licence():
    made = replace(small.catalogue(), screens=(
        piece("one", "sound", ("zed", "CC BY 4.0")),
        piece("two", "sound", ("Ann", "CC BY 3.0"), ("Nobody", "CC0")),
        piece("three", "sound", ("zed", "CC BY 4.0")),
        piece("four", "sound", ("bo", "CC BY 4.0")),
        piece("drawing", "person", ("Painter", "CC BY 4.0")),
        piece("unsaid", "sound"),
    ))
    assert credits(made) == (("Ann", "CC BY 3.0"), ("bo", "CC BY 4.0"), ("zed", "CC BY 4.0"))
