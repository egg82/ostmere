"""The worked sums that the sheets' own gaps give for the first working's list, read as they stand there."""
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import StateId
from ashfall_app.economy.working.chain import SETTINGS
from tests.economy.towns import Told

SHEETS = Path(__file__).parents[4] / "content/reset/sheets"
PICK = {"forge": "ember", "wall": "ember", "post": "ember", "gallery": "lamp", "yard": "lamp", "beds": "quick", "greens": "quick"}
THIRDS = ("floor", "reading", "small")
SICK = ("stones", "lamps", "sickbed")
FIFTH = {"pans": "pans", "watch": "camp_lamps", "bed": "bed"}
SEASONS: tuple[Mapping[str, Value], ...] = ({"season": "still"}, {"season": "drift"}, {"season": "clear"}, {"season": "still", "thin_still": True})


@dataclass(frozen=True)
class Sum:
    """One list, and for each season of its table what each thing gets at none to three feeds: W, l or c in the order of the list."""

    things: tuple[str, ...]
    gets: tuple[tuple[Mapping[str, Value], tuple[str, ...]], ...]


def _rows(stretch: str, heading: str) -> Iterator[tuple[tuple[str, ...], list[str]]]:
    lines = (SHEETS / stretch / "gaps.txt").read_text(encoding="utf-8").splitlines()
    begun = next(n for n, line in enumerate(lines) if line.startswith(heading))
    for line in lines[begun + 2:]:
        if " | " not in line:
            return
        named, *cells = line.split(" | ")
        yield tuple(named.partition(" (")[0].split(" > ")), cells


def third() -> list[Sum]:
    return [Sum(things, tuple((season, tuple(cell.split())) for season, cell in zip(SEASONS, cells, strict=True)))
            for things, cells in _rows("iii-6", "THE THIRD THING")]


def sick() -> list[Sum]:
    return [Sum(things, ((SEASONS[3], tuple(cells[0].split())),)) for things, cells in _rows("iii-7", "THE SICK'S THING")]


def fifth() -> list[Sum]:
    return [Sum(things, tuple((season, tuple(cell.partition(" ; ")[0].split())) for season, cell in zip(SEASONS[1:3], cells, strict=True)))
            for things, cells in _rows("iii-8", "THE FIFTH THING")]


def told(made: Catalogue, things: tuple[str, ...], more: Mapping[str, Value],
         second: bool = False) -> tuple[KeptFacts, dict[StateId, Value]]:
    """The facts and the settings that bring this very list. Every state is given as it stands, so that a list which the story never
    brings can be asked for too, as the sheets' own arithmetic does."""
    names, low = [t.rstrip("*") for t in things], {t.rstrip("*") for t in things if t.endswith("*")}
    joined = [t for t in names if t in (*THIRDS, *SICK, *FIFTH)]
    base = [t for t in names if t not in joined]
    says: dict[str, Value] = {"o_hand": PICK[base[0]], "anchor_at": "forge", "chain_can": True, **more}
    says["anchor_at"] = next((t for t in ("forge", "gallery", "beds", "post") if t in base and (t != "post" or "forge" not in base)), "forge")
    order: dict[str, Value] = {"chain_way": "low" if len(low) == 2 else "old" if base[0] == says["anchor_at"] else "new"}
    if "post" in base and "forge" in base:
        says["post_joined"] = True
        order["post_order"] = "low" if len(low) == 2 else base[0]
    if base == ["wall"]:
        says["forge_is"] = "cracked"
    for t in joined:
        which = "third" if t in THIRDS else "fourth" if t in SICK else "fifth"
        rest = [n for n in names if n == t or n in base or which != "third" and n in THIRDS]
        at = rest.index(t)
        order[f"{which}_at"] = "first" if at == 0 else "last" if at == len(rest) - 1 else "ahead"
        says[f"{which}_can"] = True
        if which == "fifth":
            says["fifth_is"] = FIFTH[t]
    given: dict[Name, Value] = {(Fact.OPENED, str(s.id)): True for s in made.stretches}
    given |= {(Fact.SEEN, "working_stands"): True, (Fact.SEEN, "spare"): len(base) > 1 or base == ["wall"],
              (Fact.DONE, "anchor_2"): second}
    given |= {(Fact.STATE, name): value for name, value in says.items()}
    settings = {StateId(name): value for name, value in order.items()}
    assert settings.keys() <= set(SETTINGS)
    return KeptFacts({}, {}, Told(given)), settings
