"""tools/scene/pieces/faces.py: who has a face, and how it is cut. No bought art is read."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

SCENE = Path(__file__).resolve().parents[4] / "tools" / "scene"
sys.path.insert(0, str(SCENE))
from pieces import build, faces   # tools/scene, on the path from the line above

SHEETS = build.ROOT / "content/reset/sheets"


def written(kind: str, sheets: Path) -> list[dict[str, str]]:
    return [json.loads(line) for f in sorted(sheets.glob(f"*/{kind}*.jsonl")) for line in f.read_text().splitlines()]


def faceless(made: set[str], sheets: Path = SHEETS) -> set[str]:
    """Those who say a line and have no face, or are drawn as a piece that has none."""
    speakers = {line["who"] for line in written("lines", sheets)} - {"telling", "journal"}
    looks: dict[str, set[str]] = {who: set() for who in speakers}
    for record in written("people", sheets):
        if record["person"] in looks and (record.get("piece") or record["person"] in made):
            looks[record["person"]].add(record.get("piece") or record["person"])
    return {who for who, pieces in looks.items() if not pieces or pieces - made}


def test_everybody_who_says_a_line_has_a_face_for_each_look():
    table = {r["id"] for r in build.rows()}
    made = set(faces.wanted(table))
    assert len(made) > 50 and made <= table
    assert not faceless(made)


def test_a_look_with_no_face_is_found():
    made = set(faces.wanted({r["id"] for r in build.rows()}))
    assert faceless(made - {"thompson_old"}) == {"thompson"}
    assert faceless(made - {"martin"}) == {"martin"}


def figure(height: int) -> Image.Image:
    """Feet in the middle, the head's top row red."""
    img = Image.new("RGBA", (40, height))
    draw = ImageDraw.Draw(img)
    draw.rectangle((4, 0, 35, height - 1), fill=(40, 60, 200, 255))
    draw.rectangle((4, 0, 35, 0), fill=(200, 0, 0, 255))
    return img


def test_a_face_is_the_top_of_the_figure_in_its_middle():
    cut = faces.face(figure(62))
    assert cut.size == (faces.SIDE, faces.SIDE)
    assert cut.getbbox() == (2, faces.OVER, 34, faces.SIDE)
    assert cut.getpixel((18, faces.OVER)) == (200, 0, 0, 255)


def test_somebody_shorter_than_a_face_is_at_the_bottom_of_it():
    assert faces.face(figure(16)).getbbox() == (2, faces.SIDE - 16, 34, faces.SIDE)
