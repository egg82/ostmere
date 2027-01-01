"""Where everything in one picture is: the things at their spots, the people at their seats, and then whoever and whatever is
drawn next to one of those (format.md, `with`)."""
from collections import Counter
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass, field, replace

from ...design.cards import Card
from ...design.conditions import Cases, Facts
from ...design.effects import CardTarget, PersonTarget
from ...design.evaluate import first
from ...design.ids import PersonId
from ...design.records import Company, PieceTarget, Screen
from ...design.sides import listed
from ...engine.core.ids import CardId
from ..drawn import FigureView, Layer, PieceView
from .figures import Stand, States, away, moved
from .pieces import spot_of

STEP = 14
"""How far to one side somebody is drawn from what they are next to, in pixels: the closest two seats of a row in spots.jsonl."""
TURNS = 60
"""How many places are tried for somebody of a scene next to a place before they go out of view: more than fit in any picture's width."""

type Point = tuple[int, int]


def step_of(picture: Screen, people: str) -> int:
    """How far to one side a person is drawn from what they are next to: `STEP`, or the picture's `day_step` by day."""
    return int(str(picture.fields.get("day_step", STEP))) if people == "day" else STEP


@dataclass
class Placed:
    facts: Facts
    picture: str
    at: Mapping[str, Point]
    """The spots that are in this picture."""
    instead: Mapping[str, Cases[str]]
    cards: Mapping[CardId, Card]
    scene: Mapping[str, Screen]
    """The things that show, by record id."""
    people: Mapping[PersonId, Stand]
    """Those who follow, and those at work whose spot is full."""
    here: dict[PersonId, Cases[bool]]
    """`figures.whereabouts`."""
    seats: Mapping[PersonId, Point]
    """Those who have one."""
    states: States
    """`figures.states_of` the scene records."""
    feet: Mapping[str, Point]
    """`figures.feet_of` them. Whatever is beside a thing keeps to the thing's spot."""
    grounds: Mapping[str, Point]
    """`figures.grounds_of` the spots. A thing whose row has no foot stands on its spot's; a person never does."""
    layers: Mapping[str, tuple[Layer, ...]]
    """`figures.layers_of` them."""
    burns: Mapping[tuple[str, str], str]
    """`Files.flames`: by a piece and its state."""
    side: str
    work: str | None
    cold: Collection[str]
    """The things whose fire is out (`pieces.Fire`)."""
    unlit: Mapping[tuple[str, str], str]
    """`figures.unlit_of` them."""
    over: Collection[str]
    """`figures.over_of` them."""
    inside: Callable[[int, int], bool]
    """Whether a point is in view."""
    who: Collection[PersonId]
    """The playing scene's."""
    step: int
    """`step_of` the picture."""
    _beside: Counter[Point] = field(default_factory=Counter[Point])
    _found: dict[Company, Point | None] = field(default_factory=dict[Company, Point | None])
    """By whom or what: a person or a piece. None: it isn't in this picture, or goes with itself."""

    def person(self, person: PersonId) -> Point | None:
        if person in self.seats:
            return self.seats[person]
        got = self.people.get(person)
        if got is None or away(self.here, person, self.picture, self.facts):
            return None
        beside = got.beside
        return self._once(PersonTarget(person), lambda: self.at.get(got.spot) if beside is None else self._of(beside, True))

    def piece(self, ident: str) -> Point | None:
        record = self.scene.get(ident)
        if record is None:
            return None
        spot = spot_of(record, self.facts, self.work)
        if spot == "follows":
            return self._once(PieceTarget(ident), lambda: self._of(record.goes_with[""], False))
        return self.at.get(spot or "")

    def _once(self, own: Company, found: Callable[[], Point | None]) -> Point | None:
        """Those next to the same place take turns to the right and the left of it, further out each time. Nobody of a scene next to a place in view is
        put out of view, or over somebody who is there."""
        if own not in self._found:
            self._found[own] = None
            there = found()
            if there is not None:
                turn = self._beside[there]
                step = self.step if isinstance(own, PersonTarget) else STEP
                places = [(n, (there[0] + step * (n // 2 + 1) * (-1 if n % 2 else 1), there[1])) for n in range(turn, turn + TURNS)]
                kept = isinstance(own, PersonTarget) and own.person in self.who and self.inside(*there)
                n, self._found[own] = next((p for p in places if not kept or self._free(p[1])), places[0])
                self._beside[there] = n + 1
        return self._found[own]

    def _free(self, at: Point) -> bool:
        there = (*self.seats.values(), *(p for who, p in self._found.items() if p is not None and isinstance(who, PersonTarget)))
        return self.inside(*at) and all(abs(at[0] - x) >= self.step or abs(at[1] - y) >= self.step for x, y in there)

    def _of(self, target: Company, walks: bool) -> Point | None:
        if isinstance(target, PersonTarget):
            return self.person(target.person)
        if isinstance(target, PieceTarget):
            return self.piece(target.piece)
        assert isinstance(target, CardTarget)
        spot = first(self.cards[target.card].spot, self.facts.holds)
        if spot is None:
            return None
        return self.at.get(moved(spot, self.instead, self.facts) if walks else spot)

    def figures(self) -> tuple[FigureView, ...]:
        """Those who have no seat."""
        found = ((person, got, self.person(person)) for person, got in self.people.items())
        return tuple(FigureView(person, got.piece, got.pose, *at) for person, got, at in found if at is not None)

    def pieces(self) -> tuple[PieceView, ...]:
        """One whose row shows nothing now isn't drawn, but what goes with it still has its place. `inside` is asked of where a thing
        stands: a drawing may hang over the edge, and a cover's stands where the picture ends, as may one at the `whole` picture's
        spot whose record says `small_view`. One whose fire is out shows its unlit state and no flames, and one that is only a light isn't drawn."""
        order = [*Layer]
        out: list[tuple[bool, PieceView]] = []
        for ident, record in self.scene.items():
            at = self.piece(ident)
            dark = ident in self.cold
            laid = self.layers.get(ident, (Layer.STANDING,))
            over_all = laid[0] is Layer.COVER or spot_of(record, self.facts, self.work) == "whole" and record.fields.get("small_view") is True
            if at is None or not over_all and not self.inside(*at) or dark and laid[0] in (Layer.LIGHT, Layer.GROUND_LIGHT):
                continue
            spot, own = spot_of(record, self.facts, self.work), self.feet.get(ident)
            # A follower has no place of its own, so its row's foot is a step from where following puts it.
            foot = (at[0] + own[0], at[1] + own[1]) if own and spot == "follows" else own or self.grounds.get(spot or "", at)
            names = listed(record.fields["piece"]) or (record.fields["piece"],)
            for n, name in reversed([*enumerate(names)]):   # the first named lies on top
                cases = self.states.get((ident, f"{self.side}.{n}" if n else self.side))
                state = None if cases is None else first(cases, self.facts.holds)
                if dark and state is not None:
                    state = self.unlit.get((ident, state), state)
                if cases is None or state is not None:
                    seen = PieceView(str(name), state, *foot, layer=laid[min(n, len(laid) - 1)])
                    flames = None if state is None or dark or seen.layer is Layer.LIGHT else self.burns.get((str(name), state))
                    made = [seen] if flames is None else [seen, replace(seen, state=flames, layer=Layer.FLAME)]
                    out += [(ident in self.over, view) for view in made]
        ranked = sorted(out, key=lambda o: (order.index(o[1].layer), *((0, 0) if o[1].layer is Layer.GROUND else (o[1].y, o[1].x, o[0]))))
        return tuple(view for _, view in ranked)
