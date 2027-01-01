"""Pictures, people, places, the map and sounds, from the view to the wire."""
from collections.abc import Iterable

from ...design.parts.presses import Press
from ...game import drawn
from ...game.work import Named
from . import picture as wire
from .names import Names


def picture(n: Names, p: drawn.Picture) -> wire.Picture:
    return wire.Picture(
        drawing=p.picture, shows=p.shows, width=p.width, height=p.height, light=p.light,
        pieces=[wire.Piece(piece=x.piece, state=x.state, x=x.x, y=x.y, layer=x.layer, loop=None if x.loop is None else wire.Loop(frames=x.loop.frames, ms=x.loop.ms))
                for x in p.pieces],
        figures=[wire.Figure(person=f.person, name=n(Named.PERSON, f.person), sprite=f.sprite, pose=f.pose, x=f.x, y=f.y, face=f.face)
                 for f in p.figures],
        focus=None if p.focus is None else wire.Focus(x=p.focus.x, y=p.focus.y),
        ash=[wire.Box(x0=b.x0, y0=b.y0, x1=b.x1, y1=b.y1) for b in p.ash], ash_amount=p.ash_amount,
    )


def _group(n: Names, g: drawn.Group) -> wire.Group:
    name = {drawn.GroupKind.TOWN_MIX: Named.TOWN_MIX, drawn.GroupKind.CREW: Named.CREW}.get(g.kind)
    return wire.Group(kind=g.kind, owner=g.who, name=name and n.maybe(name, g.who))


def people(n: Names, rows: Iterable[drawn.PersonView]) -> list[wire.Person]:
    return [wire.Person(
        person=p.person, name=n(Named.PERSON, p.person), face=p.face, in_crew=None if p.crew is None else n.thing(Named.CREW, p.crew),
        at_place=None if p.place is None else n.thing(Named.PLACE, p.place), doing=p.doing, job_name=p.job_name, kept=p.kept, card=p.card, stands_idle=p.idle, day_off=p.day_off, no_work=p.no_work, short_jobs=list(p.short_jobs),
        in_group=None if p.group is None else _group(n, p.group), can_go=list(p.goes_to), stays=p.stays,
        crews_to_go=[crew for to in p.goes_to if (crew := n.maybe_thing(Named.CREW, to))],
        bent=[wire.Bent(card=b.card, percent=b.percent, unset=list(b.unset)) for b in p.bent],
    ) for p in rows]


def places(n: Names, rows: Iterable[drawn.PlaceView]) -> list[wire.Place]:
    return [wire.Place(
        place=p.place, name=n(Named.PLACE, p.place), new=p.new, picture=None if p.picture is None else picture(n, p.picture),
        reached=p.reached, counts=list(p.counts), became=p.became, past=list(p.past),
    ) for p in rows]


def sheet(n: Names, s: drawn.SheetView) -> wire.MapSheet:
    return wire.MapSheet(
        sheet=s.sheet, title=s.title, new=s.new, picture=picture(n, s.picture),
        marks=[wire.MapMark(place=m.place, name=n(Named.PLACE, m.place), x=m.x, y=m.y) for m in s.marks],
        names=[wire.MapName(text=x.text, x=x.x, y=x.y) for x in s.names],
        lamps=[wire.MapLamp(x=x.x, y=x.y, lamp=x.state) for x in s.lamps],
        rim=[wire.MapLine(points=[wire.MapPoint(x=x, y=y) for x, y in line]) for line in s.rim],
        dunes=s.dunes,
    )


def press(p: Press) -> wire.Press:
    return wire.Press(press=p.on, recordings=list(p.pieces))


def sound(s: drawn.SoundView) -> wire.Sound:
    return wire.Sound(sound=s.sound, plays=s.plays, recordings=list(s.pieces), place=s.place, keeps=list(s.keeps), caption=s.caption,
                      placed=None if s.placed is None else wire.Placed(on_line=list(s.placed.on_line), far_line=list(s.placed.far_line),
                                                                       off_line=s.placed.off_line, cut=s.placed.cut))
