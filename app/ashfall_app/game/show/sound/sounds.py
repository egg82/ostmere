"""The sounds whose `when` holds (SC62, SC63). The page picks what of them is heard."""
from collections.abc import Collection, Mapping

from ....design.evaluate import first
from ....design.ids import PlaceId
from ....design.records import Screen
from ....design.sides import listed, parts, words
from ...drawn import PlacedOn, Plays, SoundView
from ...town.now import burnt_out
from ...town.pieces import fire_of
from ..desk import Desk

STOP = "stop"


def sounds(d: Desk, lines: Collection[str] = ()) -> tuple[SoundView, ...]:
    """Beds, silences and music come the latest stretch's first, then the once sounds in story order: the page takes the first
    three beds and the first music, and of the once sounds it missed plays the last. One that is placed on a line (`on_line`) comes
    last, and only while one of those lines is among `lines`, the view's own: nothing tells of it before."""
    records = {s.id: s for s in d.catalogue.screens if s.kind == "screen" and "plays" in s.fields}
    order = {s.id: s.order for s in d.catalogue.stretches}
    told = sorted((s for s in records.values() if "on_line" not in s.fields and d.facts.holds(s.when)), key=lambda s: order[s.stretch])
    ended = {name for s in told if s.fields["plays"] == STOP for name in listed(s.fields["ends"])}
    there = [s for s in told if s.fields["plays"] != STOP and s.id not in ended and not _cold(d, s)]
    once = [s for s in there if s.fields["plays"] == Plays.ONCE.value]
    going = sorted((s for s in there if s.fields["plays"] != Plays.ONCE.value), key=lambda s: -order[s.stretch])
    hung = tuple(_sound(d, s, records, placed) for s in records.values()
                 if "on_line" in s.fields and d.facts.holds(s.when) and (placed := _placed(s, lines)) is not None)
    return (*(_sound(d, s, records) for s in (*going, *once)), *hung)


def _placed(record: Screen, lines: Collection[str]) -> PlacedOn | None:
    """None: none of the lines it starts on is in the view."""
    on = _there(record.fields["on_line"], lines)
    if not on:
        return None
    off = parts(record.fields.get("off_line"))
    end = _there(off.get("line"), lines)
    return PlacedOn(on, _there(record.fields.get("far_line"), lines), end[0] if end else None, off.get("how") == "cut")


def _there(named: object, lines: Collection[str]) -> tuple[str, ...]:
    """Of one name, or a list of them, those among `lines`."""
    names = (named,) if isinstance(named, str) else tuple(str(n) for n in listed(named))
    return tuple(n for n in names if n in lines)


def _cold(d: Desk, record: Screen) -> bool:
    """It is the sound of a fire, and that fire is out."""
    fire = fire_of(record)
    return fire is not None and fire.is_out(d.facts, d.catalogue.effects, burnt_out(d.at))


def _sound(d: Desk, record: Screen, records: Mapping[str, Screen], placed: PlacedOn | None = None) -> SoundView:
    source = records[str(record.fields["same_as"])] if "same_as" in record.fields else record
    at, caption = record.fields.get("at"), record.fields.get("caption")
    asset = source.fields.get("asset")
    pieces = (asset,) if isinstance(asset, str) else listed(asset)
    return SoundView(record.id, Plays(record.fields["plays"]), tuple(str(p) for p in pieces),
                     None if at is None else PlaceId(str(at)), tuple(str(k) for k in listed(record.fields.get("keeps"))),
                     None if caption is None else first(words(caption), d.facts.holds), placed)
