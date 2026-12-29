"""The sounds that are placed on a scene's lines (SC62): `on_line`, `far_line` and `off_line` name lines that are there, in one
scene and in order. And the sounds of the page's presses (SC87)."""
from collections.abc import Iterable, Iterator, Mapping

from ..cards import Card
from ..catalogue import Catalogue
from ..parts.presses import Press
from ..records import Line, Screen
from ..sides import listed, parts
from .source import Source

PLACEABLE = ("once", "bed", "music")
HOW = ("cut", "fade")


def presses_of(src: Source, cards: Iterable[Card]) -> tuple[Press, ...]:
    """presses.jsonl. A `skill:` that no card has is a fault."""
    skills = {f"skill:{case.value}" for card in cards for case in card.skill if case.value is not None}
    made = tuple(Press(r["on"], _named(r["asset"])) for _, r in src.rows.get("presses", ()))
    src.problems += (f"presses: no card has {p.on}" for p in made if p.on.startswith("skill:") and p.on not in skills)
    return made


def placed(made: Catalogue) -> Iterator[str]:
    lines = {str(line.id): line for where in made.lines.values() for line in where}
    sounds = {s.id: s for s in made.screens if s.kind == "screen" and "plays" in s.fields}
    for sound in sounds.values():
        if {"on_line", "far_line", "off_line"} & sound.fields.keys():
            yield from (f"{sound.stretch}/{sound.id.rpartition('/')[2]}: {fault}" for fault in _faults(sound, lines))
    yield from _shared(sounds)


def _named(value: object) -> tuple[str, ...]:
    """One name, or a list of them."""
    return (value,) if isinstance(value, str) else tuple(str(name) for name in listed(value))


def _faults(sound: Screen, lines: Mapping[str, Line]) -> Iterator[str]:
    fields = sound.fields
    if fields["plays"] not in PLACEABLE:
        yield f"only a once, a bed or music is placed, and this plays {fields['plays']}"
    off = parts(fields.get("off_line"))
    if "off_line" in fields and (set(off) != {"line", "how"} or off["how"] not in HOW):
        yield "off_line is a line and how, cut or fade"
        return
    on = _named(fields.get("on_line"))
    far = _named(fields.get("far_line"))
    end = _named(off.get("line"))
    if missing := [name for name in (*on, *far, *end) if name not in lines]:
        yield f"no line {', '.join(missing)}"
    elif not on:
        yield "far_line and off_line go with an on_line"
    elif len(scenes := {lines[name].where for name in on}) != 1:
        yield "on_line's lines are in more than one scene"
    else:
        starts = [lines[name].seq for name in on]   # it starts on the first of them that is shown
        yield from (f"far_line {name} is no earlier line of the scene" for name in far
                    if lines[name].where not in scenes or lines[name].seq >= min(starts))
        yield from (f"off_line {name} is no later line of the scene" for name in end
                    if lines[name].where not in scenes or lines[name].seq <= max(starts))


def _shared(sounds: Mapping[str, Screen]) -> Iterator[str]:
    """A piece of music that is placed is in no other record's pieces, unless that one is placed too."""
    held: dict[bool, set[str]] = {True: set(), False: set()}
    for sound in sounds.values():
        if sound.fields["plays"] == "music":
            source = sounds.get(str(sound.fields.get("same_as")), sound)
            held["on_line" in sound.fields].update(_named(source.fields.get("asset")))
    yield from (f"{piece}: placed by one record, and played unplaced by another" for piece in sorted(held[True] & held[False]))
