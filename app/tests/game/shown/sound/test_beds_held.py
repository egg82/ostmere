"""A page is never without a bed, except where the story takes the sound away (SC62). The real sheets are walked stretch by
stretch, by day and by night: as each is entered, and as one of its beats turns the season. A bed counts only where it is sure to hold: by the
season and by what earlier stretches showed and built, with every choice as it starts and every fire lit."""
from types import SimpleNamespace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Condition, Fact, Name, Value
from ashfall_app.design.evaluate import first, holds
from ashfall_app.design.ids import BeatId, StateId, StretchId
from ashfall_app.design.records import Screen
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.drawn import Light, Plays, SoundView
from ashfall_app.game.show.desk import Desk
from ashfall_app.game.show.sound import sounds as shown
from tests.design.design_sheets import compiled_found

SEASON = StateId("season")
MEANT = frozenset({"i-0/still town"})
"""Before strike_fire: the first sound in the game is the fire the player makes (i-0/snd_fire)."""
OWED = frozenset[str]()
"""The other states with neither, as "<stretch>/<season> <page>", each a question for design. It only gets shorter."""


class Sure:
    """What is sure to be so with `season`, the stretches before `order` played through and `turned` seen in this one."""

    def __init__(self, made: Catalogue, order: int, season: str, turned: frozenset[BeatId] = frozenset()) -> None:
        self.made, self.order, self.season, self.turned = made, order, season, turned
        self.orders = {s.id: s.order for s in made.stretches}

    def holds(self, when: Condition) -> bool:
        return holds(when, self.value)

    def value(self, name: Name) -> Value | frozenset[str]:
        fact, ident = name
        match fact:
            case Fact.STATE if ident == SEASON:
                return self.season
            case Fact.STATE:
                state = self.made.states[StateId(ident)]
                return state.start if state.rule is None else first(state.rule, self.holds)
            case Fact.SEEN:
                beat = self.made.beats.get(BeatId(ident))
                return beat is not None and (beat.id in self.turned or self.orders[beat.stretch] < self.order)
            case Fact.DONE | Fact.STAGE:
                card = self.made.cards[CardId(ident)]
                built = self.orders[card.stretch] < self.order
                return built if fact is Fact.DONE else card.stages if built else 0
            case Fact.OPENED:
                return self.orders[StretchId(ident)] <= self.order
            case Fact.SENT:
                return frozenset[str]()
            case Fact.DAYS | Fact.VISITED | Fact.SIGN:
                return None
            case Fact.PARTY | Fact.SET:
                return 0
            case _:
                return False


def walked(made: Catalogue) -> list[tuple[str, Sure]]:
    out: list[tuple[str, Sure]] = []
    season = str(made.states[SEASON].start)
    for stretch in sorted(made.stretches, key=lambda s: s.order):
        out.append((f"{stretch.id}/{season}", Sure(made, stretch.order, season)))
        turned: frozenset[BeatId] = frozenset()
        for beat in made.beats.values():
            turn = beat.sets.get(SEASON) if beat.stretch == stretch.id else None
            if turn is not None:
                season, turned = str(getattr(turn, "value")), turned | {beat.id}
                out.append((f"{stretch.id}/{season}", Sure(made, stretch.order, season, turned)))
    return out


def pages(made: Catalogue, sure: Sure) -> list[str]:
    return [s.id for s in made.screens if s.kind == "pages" and sure.holds(s.when)]


def quiet_and_unasked(heard: tuple[SoundView, ...], page: str) -> bool:
    """The page has neither a silence nor a bed with a recording."""
    here = [s for s in heard if s.place is None or s.place == page]
    return not any(s.plays is Plays.SILENCE or (s.plays is Plays.BED and s.pieces) for s in here)


type Walk = list[tuple[str, list[str], tuple[SoundView, ...]]]
"""Each state with its pages and what a view of it lists."""


def lit(d: Desk, record: Screen) -> bool:
    """No fire is out."""
    return False


def reading(made: Catalogue, sure: Sure, light: Light) -> Desk:
    """As much of a desk as the sounds read."""
    d = object.__new__(Desk)
    object.__setattr__(d, "catalogue", made)
    object.__setattr__(d, "light", light)
    object.__setattr__(d, "work", SimpleNamespace(facts=sure))
    return d


@pytest.fixture(scope="module")
def walk() -> Walk:
    made = compiled_found()[0]
    out: Walk = []
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("ashfall_app.game.show.sound.sounds._cold", lit)
        for name, sure in walked(made):
            out += [(name, pages(made, sure), shown.sounds(reading(made, sure, light))) for light in (Light.DAY, Light.NIGHT)]
    return out


def test_the_walk_sees_every_stretch_its_turns_and_a_page(walk: Walk) -> None:
    made = compiled_found()[0]
    assert {name.split("/")[0] for name, _, _ in walk} == {s.id for s in made.stretches}
    assert {name.split("/")[1] for name, _, _ in walk} == set(made.states[SEASON].values)
    assert all(open_pages for _, open_pages, _ in walk)
    assert quiet_and_unasked((), "town")


def test_no_page_is_without_a_bed_but_by_a_silence(walk: Walk) -> None:
    assert {f"{name} {page}" for name, open_pages, heard in walk for page in open_pages if quiet_and_unasked(heard, page)} == MEANT | OWED
