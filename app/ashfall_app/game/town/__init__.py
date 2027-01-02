"""The town picture: what is in each picture and who stands where, from the catalogue, the facts and the clock. Pure.
`picture` is the way in."""
import re
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import replace
from ...design.catalogue import Catalogue
from ...design.conditions import ALWAYS, Case, Facts
from ...design.facts import KeptFacts
from ...design.evaluate import first
from ...design.ids import PLAYER, PersonId, PlaceId
from ...design.records import Screen, Stretch
from ...design.sides import TOWN, cases, point, words
from ...design.until_change.same import Same
from ...economy.plan import NIGHTFALL
from ...economy.settling.by_facts import read_by
from ...engine.core.ids import CardId
from ..calendar import DAY, Calendar, next_dawn
from ..drawn import FigureView, Layer, Light, Picture, PieceView
from .ash import ash_in
from .company import Placed, step_of
from .figures import (Seated, Stand, abed_of, beds_of, face_of, feet_of, grounds_of, layers_of, looks_of, over_of, seated, standing, states_of, unlit_of, up_at_work,
                      whereabouts)
from .files import Files, files_of
from .guests import Staged, anchor, at_table, awake, guests, set_out, sleeps
from .lying import Box, grounds, laid, solid
from .not_counted import from_post, in_for_now, not_counted
from .now import Now, focus
from .pieces import dark, lit_as, shut_of

_SIZE = re.compile(r"(\d+) x (\d+)(;.*)?")
"""`size` in pictures.jsonl. The map's says it has none of its own."""

_KINDS, _FILES, _LIT = Same[Mapping[str, Sequence[Screen]]](keeps=2), Same[Files](keeps=2), Same[dict[Light, list[Screen]]](keeps=2)
"""By a catalogue, which one picture reads some ten times over."""

DRAWN = 12
"""Pictures kept by the same facts, more than there are places."""
_DRAWN = Same[list[tuple[str, Light, Now, Picture | None]]]()
"""A view draws every place that is open, and the next one the same by the same facts."""

_HALF = 28
"""Half of somebody standing. Whose foot is no further than this below the part that shows is seen, cut by its edge."""


def light_at(calendar: Calendar, at: int) -> Light:
    """The light between scenes (screen.md, ruling 6): day from a dawn to nightfall, night from then to the next."""
    return Light.DAY if (at - next_dawn(calendar)) % DAY < NIGHTFALL else Light.NIGHT


def story_light(stretch: Stretch, facts: Facts) -> Light | None:
    """How the story lights the town in a stretch that says so itself (ruling 547a)."""
    told = first(stretch.light, facts.holds)
    return None if told is None else Light(told)


def town_light(catalogue: Catalogue, facts: Facts, calendar: Calendar, at: int) -> Light:
    """The story's until the hand-over, then that same light until the clock's next dawn or nightfall, and then the clock's."""
    if calendar.kept is not None:
        return calendar.kept.light if at < calendar.kept.until else light_at(calendar, at)
    told = next((story_light(s, facts) for s in catalogue.stretches if s.light and not facts.holds(s.ends)), None)
    return told or light_at(calendar, at)


def side_of(light: Light) -> str:
    """A drawing's side, `day` or `night` (SC58)."""
    return "day" if light in (Light.COLD, Light.MORNING, Light.DAY) else "night"


def _said(value: object, facts: Facts) -> str | None:
    """A word of a page, which may be a list read first match first."""
    return first(words(value), facts.holds)


def _of(catalogue: Catalogue, kind: str) -> Sequence[Screen]:
    return _KINDS.of(catalogue, lambda: {k: [s for s in catalogue.screens if s.kind == k] for k in {s.kind for s in catalogue.screens}}).get(kind, ())


def _lit(catalogue: Catalogue, light: Light) -> list[Screen]:
    known = _LIT.of(catalogue, dict[Light, list[Screen]])
    if light not in known:
        known[light] = lit_as(_of(catalogue, "scenes"), light)
    return known[light]


def town_name(catalogue: Catalogue, facts: Facts) -> str:
    """What the story calls the town by now (SC71): the `name` of the town's page."""
    name = next((_said(p.fields["name"], facts) for p in _of(catalogue, "pages") if p.id == "town"), None)
    if name is None:
        raise ValueError("the town's page has no name")
    return name


def work_spot(catalogue: Catalogue, facts: Facts, running: Collection[CardId]) -> str | None:
    """The spot of the newest of these cards that has one. The catalogue holds the cards oldest first."""
    spots = (first(card.spot, facts.holds) for ident, card in reversed([*catalogue.cards.items()]) if ident in running)
    return next((spot for spot in spots if spot is not None), None)


def _size(record: Screen | None, facts: Facts) -> tuple[int, int] | None:
    """How much of it shows, from its top left corner: the first of its `views` that holds, or all of it."""
    size = _SIZE.fullmatch(str(record.fields["size"])) if record else None
    if record is None or size is None:
        return None
    views = cases(record.fields.get("views"))
    return (int(size[1]), int(size[2])) if not views else point(first(views, facts.holds))


def _shows(catalogue: Catalogue, facts: Facts, record: Screen, page: Screen | None) -> str:
    """Words for what a picture shows (ruling 523): the name of the page that has it now, or else its own, or else, for a record with none, that
    of a page that has it at another time."""
    listing = (p for p in _of(catalogue, "pages") if "picture" in p.fields and record.id in (c.value for c in words(p.fields["picture"])))
    named = page or (record if "name" in record.fields else next(listing, record))
    return _said(named.fields.get("name"), facts) or ""


def _laid_out(there: Seated, place: Callable[[Seated], Placed], beds: Mapping[str, tuple[int, int, int]], walls: Sequence[Box],
              sizes: Mapping[tuple[str, str | None], tuple[int, int]], size: tuple[int, int]) -> tuple[tuple[PieceView, ...], tuple[FigureView, ...]]:
    """The things and the people of a picture, once whoever lies has room. What goes with somebody who moved goes too."""
    placed = place(there)
    pieces, before = placed.pieces(), (*there.figures, *placed.figures())
    stood = [(p, sizes.get((p.piece, p.state))) for p in pieces if p.layer is Layer.STANDING]
    people = laid(before, {(x, y) for x, y, _ in beds.values()}, walls, [(p.x, p.y) for p, takes in stood if takes is None],
                  [solid((p.x, p.y), takes) for p, takes in stood if takes is not None], size)
    return (pieces if people == before else place(replace(there, figures=people)).pieces()), people


def drawn(catalogue: Catalogue, facts: KeptFacts, name: str, light: Light, now: Now = Now(), told: Facts | None = None,
          staged: Staged | None = None) -> Picture | None:
    """One picture by its own name, such as a scene's backdrop. Things are on their night side in the dark and at dusk too, and people
    only by night (ruling 547a). `told` is what its words go by, `facts` with none. None: the sheets give it no size in pixels, or
    don't have it. `staged` is the playing scene, whose people are all in it."""
    record = next((p for p in _of(catalogue, "pictures") if p.id == name), None)
    size = _size(record, facts)
    if record is None or size is None:
        return None
    side = side_of(light)
    theirs = "night" if light is Light.NIGHT else "day"
    spots = _of(catalogue, "spots")
    shut = shut_of(spots, facts)
    hurt = read_by(catalogue, facts, now.up)
    lodgers = from_post(catalogue, facts, now.met) if name in TOWN else frozenset[PersonId]()
    here = whereabouts(catalogue) | {person: (Case(ALWAYS, True),) for person in (*hurt, *not_counted(catalogue, facts, now.met), *lodgers)}
    work = {person: spot for person, cards in now.running.items() if (spot := work_spot(catalogue, facts, cards)) is not None}
    heard = staged.heard if staged else ()
    table = at_table(catalogue, facts, staged, spots)
    sitting = {f.person for f in table}
    gone = set(now.away).difference(now.scene) if name in TOWN else set[PersonId]()
    everyone = {p: got for p, got in standing(here, facts, theirs, _of(catalogue, "people"), spots, _of(catalogue, "poses"), work, hurt).items()
                if p not in heard and p not in sitting and p not in gone}
    if theirs == "night" and staged is None and now.running.get(PLAYER):
        everyone = up_at_work(everyone, PLAYER, lambda: standing(here, facts, "day", _of(catalogue, "people"), spots, _of(catalogue, "poses"), work, hurt))
    if theirs == "day":   # a day off is drawn at rest (SC72): their piece's plain standing
        everyone |= {p: replace(got, pose="standing") for p in now.off if isinstance(got := everyone.get(p), Stand)}
    page = next((p for p in _of(catalogue, "pages") if _said(p.fields.get("picture"), facts) == name), None)
    anybodys = work_spot(catalogue, facts, {card for cards in now.running.values() for card in cards})
    at = {spot.id: point(spot.fields["at"]) for spot in spots if spot.fields["picture"] == name}

    def inside(x: int, y: int) -> bool:
        return 0 <= x <= size[0] and 0 <= y <= size[1] + _HALF

    asleep = {p: got for p in (staged.who if staged else ()) if isinstance(got := everyone.get(p), Stand) and sleeps(catalogue, hurt.get(p, facts), p, got)}
    by_day = standing(here, facts, "day", _of(catalogue, "people"), spots, _of(catalogue, "poses"), {}, hurt) if asleep else {}
    up = {p: got for p in asleep if (got := awake((by_day.get(p), asleep[p]), at, inside)) is not None}
    everyone = {p: got for p, got in everyone.items() if p not in asleep}
    if PLAYER in asleep and (idle := awake((by_day.get(PLAYER),), at, inside)) is not None:
        everyone[PLAYER] = idle
    rows = _lit(catalogue, light)
    rows, things = set_out(catalogue, facts, staged, hurt, everyone, side, rows)
    cold = dark(things, facts, catalogue.effects, now.out, shut, everyone, unlit_of(rows), anybodys, theirs)
    files = _FILES.of(catalogue, lambda: files_of(_of(catalogue, "files")))

    def place(there: Seated, beside: dict[PersonId, Stand]) -> Placed:
        return Placed(facts, name, at, {spot.id: spot.instead for spot in spots}, catalogue.cards, things,
                      {**{p: got for p, got in everyone.items() if isinstance(got, Stand) and got.beside}, **there.crowded, **beside},
                      here | {p: (Case(ALWAYS, True),) for p in (*beside, *there.crowded)}, {f.person: (f.x, f.y) for f in there.figures},
                      states_of(rows), feet_of(rows, side, name), grounds_of(spots),
                      layers_of(rows), files.flames, side, anybodys, cold,
                      unlit_of(rows), over_of(rows), inside, staged.who if staged else (), step_of(record, theirs))

    beds, abed = {spot: bed for spot, bed in beds_of(rows, things).items() if spot in at}, abed_of(_of(catalogue, "poses"))
    there, beside = seated(everyone, name, now.scene, spots, table=table, beds=beds, abed=abed, last=lodgers, side=theirs, shut=shut), dict[PersonId, Stand]()
    if staged is not None and not isinstance(staged.seats, tuple):
        first_look = place(there, {})
        placed_now = {p for p in (PLAYER, *staged.who) if first_look.person(p) is not None}
        missing = [p for p in staged.who if p not in placed_now and p not in heard]
        spot = staged.seats or _said(record.fields.get("seats"), facts)
        in_view = {p for p in placed_now if (stood := first_look.person(p)) is not None and inside(*stood)}
        next_to = anchor(staged.who, in_view)
        if spot is None and next_to is None and (next_to := next((p for p in up if p in missing), None)):   # everybody in view slept: the first is up
            everyone[next_to] = up[next_to]
            there = seated(everyone, name, now.scene, spots, beds=beds, abed=abed, side=theirs, shut=shut)
            missing.remove(next_to)
        next_to = next_to or anchor(staged.who, placed_now)
        if spot is not None:
            there = seated(everyone, name, now.scene, spots, guests(catalogue, facts, missing, spot, None, hurt, asleep), beds=beds, abed=abed, side=theirs, shut=shut)
        elif next_to is not None:
            beside = guests(catalogue, facts, missing, "", next_to, hurt, asleep)
    things_there, people = _laid_out(there, lambda seats: place(seats, beside), beds,
                                   grounds(things, spots, name, layers_of(rows), facts, anybodys), files.sizes, size)
    stood = sorted((f for f in people if inside(f.x, f.y)), key=lambda f: (f.y, f.x))
    pieces = tuple(files.piece(p) for p in (*things_there, *(flames for f in stood for flames in files.held(f))))
    looks, posed = looks_of(catalogue.screens)
    figures = tuple(replace(files.figure(f), face=face_of(f.person, looks.get(f.person, ()), posed, facts)) for f in stood)
    built = (first(catalogue.cards[card].spot, facts.holds) for card in now.built)
    return Picture(name, _shows(catalogue, told or facts, record, page), *size, light, pieces, figures, focus(now, figures, [at[spot] for spot in built if spot in at and inside(*at[spot])]),
                   *ash_in(record, facts, size, catalogue.states.values()), in_for_now(lodgers, everyone, spots, name, figures, shut, theirs))


def picture(catalogue: Catalogue, facts: KeptFacts, page: PlaceId, light: Light, now: Now = Now()) -> Picture | None:
    """The picture of a place's page. None: there is no such page, or it hasn't opened. `light` is the playing scene's, or
    else `town_light`'s; `now` is `now_of` the save."""
    record = next((p for p in _of(catalogue, "pages") if p.id == page), None)
    if record is None or not facts.holds(record.when):
        return None
    name = _said(record.fields.get("picture"), facts)
    if name is None:
        return None
    known = _DRAWN.of(facts.stands, list[tuple[str, Light, Now, Picture | None]])
    for of, lit, then, there in tuple(known):
        if (of, lit, then) == (name, light, now):
            return there
    there = drawn(catalogue, facts, name, light, now)
    known.insert(0, (name, light, now, there))
    del known[DRAWN:]
    return there
