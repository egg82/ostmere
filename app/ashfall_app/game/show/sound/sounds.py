"""The sounds whose `when` holds, at their `hour` if they have one (SC62, SC63). The page picks what of them is heard."""
from collections.abc import Collection, Mapping

from ....design.cards import Card
from ....design.evaluate import first
from ....design.ids import BeatId, PlaceId
from ....economy.skills.learning import skill_of
from ....engine.core.ids import LineKey
from ....design.records import Screen
from ....design.sides import listed, parts, words
from ...drawn import PlacedOn, Plays, SoundView
from ...town import side_of
from ...town.now import burnt_out
from ...town.pieces import fire_of
from ..desk import Desk

STOP = "stop"


def sounds(d: Desk, lines: Collection[str] = ()) -> tuple[SoundView, ...]:
    """Beds, silences and music come the latest stretch's first, but the sound of a fire that burns before all of them; then the
    once sounds in story order. The page takes the first four beds and the first music, and of the once sounds it missed plays
    the last. One that is placed on a line (`on_line`) comes last, and only while one of those lines is among `lines`, the view's
    own: nothing tells of it before. A bed with no off_line is listed past them too, once its scene is read, with none of them."""
    records = {s.id: s for s in d.catalogue.screens if s.kind == "screen" and "plays" in s.fields}
    order = {s.id: s.order for s in d.catalogue.stretches}
    told = sorted((s for s in records.values() if "on_line" not in s.fields and d.facts.holds(s.when) and _in_hour(d, s)), key=lambda s: order[s.stretch])
    ended = {name for s in told if s.fields["plays"] == STOP for name in listed(s.fields["ends"])}
    there = [s for s in told if s.fields["plays"] != STOP and s.id not in ended and not _cold(d, s)]
    once = [s for s in there if s.fields["plays"] == Plays.ONCE.value]
    going = sorted((s for s in there if s.fields["plays"] != Plays.ONCE.value), key=lambda s: (fire_of(s) is None, -order[s.stretch]))
    hung = tuple(_sound(d, s, records, placed) for s in records.values()
                 if "on_line" in s.fields and d.facts.holds(s.when) and _in_hour(d, s) and s.id not in ended and not _cold(d, s)
                 and (placed := _placed(s, lines) or _past(d, s)) is not None)
    return (*(_sound(d, s, records) for s in (*going, *once)), *hung)


def press_of(d: Desk, card: Card) -> str | None:
    """The `on` of presses.jsonl for the skill that the card has now. None: it has the click."""
    on = f"skill:{skill_of(card, d.facts)}"
    return on if any(p.on == on for p in d.catalogue.presses) else None


def _placed(record: Screen, lines: Collection[str]) -> PlacedOn | None:
    """None: none of the lines it starts on is in the view."""
    on = _there(record.fields["on_line"], lines)
    if not on:
        return None
    off = parts(record.fields.get("off_line"))
    end = _there(off.get("line"), lines)
    return PlacedOn(on, _there(record.fields.get("far_line"), lines), end[0] if end else None, off.get("how") == "cut")


def _past(d: Desk, record: Screen) -> PlacedOn | None:
    """A bed with no off_line is there while its record holds, as any bed, once the scene that started it is read."""
    if record.fields["plays"] != Plays.BED.value or "off_line" in record.fields:
        return None
    unread = {s.beat for s in d.real.story.unshown}
    beats = {BeatId(str(d.words.lines[LineKey(n)].where)) for n in _named(record.fields["on_line"])}
    if not any(b in d.real.story.seen and b not in unread for b in beats):
        return None
    return PlacedOn((), (), None, False)


def _named(named: object) -> tuple[str, ...]:
    """One name, or a list of them."""
    return (named,) if isinstance(named, str) else tuple(str(n) for n in listed(named))


def _there(named: object, lines: Collection[str]) -> tuple[str, ...]:
    """Of one name, or a list of them, those among `lines`."""
    return tuple(n for n in _named(named) if n in lines)


def _in_hour(d: Desk, record: Screen) -> bool:
    """One with no `hour` plays at both."""
    return record.fields.get("hour", side_of(d.light)) == side_of(d.light)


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
