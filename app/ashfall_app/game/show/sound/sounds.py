"""The sounds whose `when` holds (SC62, SC63). The page picks what of them is heard."""
from collections.abc import Mapping

from ....design.evaluate import first
from ....design.ids import PlaceId
from ....design.records import Screen
from ....design.sides import listed, words
from ...drawn import Plays, SoundView
from ...town.now import burnt_out
from ...town.pieces import fire_of
from ..desk import Desk

STOP = "stop"


def sounds(d: Desk) -> tuple[SoundView, ...]:
    """Beds, silences and music come the latest stretch's first, then the once sounds in story order: the page takes the first
    three beds and the first music, and of the once sounds it missed plays the last. One that is placed on a line (`on_line`) is not
    among them: it plays with its line alone."""
    records = {s.id: s for s in d.catalogue.screens if s.kind == "screen" and "plays" in s.fields}
    order = {s.id: s.order for s in d.catalogue.stretches}
    told = sorted((s for s in records.values() if "on_line" not in s.fields and d.facts.holds(s.when)), key=lambda s: order[s.stretch])
    ended = {name for s in told if s.fields["plays"] == STOP for name in listed(s.fields["ends"])}
    there = [s for s in told if s.fields["plays"] != STOP and s.id not in ended and not _cold(d, s)]
    once = [s for s in there if s.fields["plays"] == Plays.ONCE.value]
    going = sorted((s for s in there if s.fields["plays"] != Plays.ONCE.value), key=lambda s: -order[s.stretch])
    return tuple(_sound(d, s, records) for s in (*going, *once))


def _cold(d: Desk, record: Screen) -> bool:
    """It is the sound of a fire, and that fire is out."""
    fire = fire_of(record)
    return fire is not None and fire.is_out(d.facts, d.catalogue.effects, burnt_out(d.at))


def _sound(d: Desk, record: Screen, records: Mapping[str, Screen]) -> SoundView:
    source = records[str(record.fields["same_as"])] if "same_as" in record.fields else record
    at, caption = record.fields.get("at"), record.fields.get("caption")
    asset = source.fields.get("asset")
    pieces = (asset,) if isinstance(asset, str) else listed(asset)
    return SoundView(record.id, Plays(record.fields["plays"]), tuple(str(p) for p in pieces),
                     None if at is None else PlaceId(str(at)), tuple(str(k) for k in listed(record.fields.get("keeps"))),
                     None if caption is None else first(words(caption), d.facts.holds))
