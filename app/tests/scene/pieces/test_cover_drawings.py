"""What lies over a whole picture is drawn at that picture's size and stood on its bottom middle, so it covers all of it."""
import json

import pytest

from tests.scene.pieces.blank import SCENE, blank_art, build
from tests.scene.pieces.test_pieces_scenes import records, rows
from pieces import forms   # tools/scene, on the path blank puts it on

SHEETS = build.ROOT / "content/reset/sheets"
OVER_ALL = {"i-2/fog", "ii-1/still_fog", "i-3/drift_sky", "ii-4/drift_wind", "i-5/clear_sky", "iv-5/still_fog_flats", "ii-2/fog_boar",
            "iii-8/drift_roofs"}


def lines(name: str) -> list[dict[str, object]]:
    return [json.loads(line) for line in (SHEETS / name).read_text().splitlines()]


def test_the_covers_are_the_pictures_that_lie_over_the_whole() -> None:
    assert {r["record"] for r in rows() if r.get("layer") == "cover"} == OVER_ALL and (SCENE / "pieces/scenes.jsonl").exists()


@pytest.mark.parametrize("name", sorted(OVER_ALL))
def test_every_cover_is_as_large_as_its_picture_in_every_state_and_stands_at_its_bottom_middle(name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    blank_art(monkeypatch)
    spot_at = {str(r["id"]): str(r["picture"]) for r in lines("spots.jsonl")}
    size = {str(r["picture"]): tuple(int(n) for n in str(r["size"]).split(";")[0].split(" x ")) for r in lines("pictures.jsonl")
            if " x " in str(r["size"])}
    every = records()
    covers = [r for r in rows() if r.get("layer") == "cover" and r["record"] == name]
    assert covers
    short: list[str] = []
    for row in covers:
        record = every[row["record"]]
        wide, high = size[spot_at[record["spot"]]]
        assert row["foot"] == [wide // 2, high], row["record"]
        several = isinstance(row.get("piece"), list)   # a row for a list of pieces lists each side's states for each
        pieces = row["piece"] if several else [row.get("piece") or record["piece"]]
        drawn = {piece: forms.FORMS[piece]([]) for piece in set(pieces)}
        for side in ("day", "night"):
            for piece, cases in zip(pieces, row[side] if several else [row[side]], strict=True):
                states = [cases] if isinstance(cases, str) else [case["state"] for case in cases or () if case["state"]]
                for state in states:
                    drawing = drawn[piece].get(state) or drawn[piece][f"{state}_still"]
                    short += [f"{row['record']} {state}: {drawing.size}"] if drawing.size != (wide // 2, high // 2) else []
    assert short == []
