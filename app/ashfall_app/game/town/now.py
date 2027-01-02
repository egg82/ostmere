"""What a picture needs of the save beyond the facts, and where it looks (SC61)."""
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field

from ...design.catalogue import Catalogue
from ...design.ids import PLAYER, PersonId
from ...economy.limits.held import EMPTY, stopped
from ...economy.loop import Instant
from ...economy.hands.bar import day_off
from ...economy.settling.by_facts import people_in, said_hurt
from ...economy.stages import finished
from ...economy.state import Economy, Trip
from ...engine.core.ids import CardId
from ...story.state import Since, Story
from ..drawn import FigureView, FocusView


@dataclass(frozen=True)
class Now:
    scene: Collection[PersonId] = ()
    """Who is in the playing scene."""
    running: Mapping[PersonId, Collection[CardId]] = field(default_factory=dict[PersonId, Collection[CardId]])
    """The cards each person has hands on in town."""
    asked: Sequence[Collection[PersonId]] = ()
    """Who each open question names, the newest question first."""
    built: Sequence[CardId] = ()
    """The finished builds, the newest first."""
    out: Collection[str] = ()
    """The rates that an empty store has stopped."""
    away: Collection[PersonId] = ()
    """Who is out on a job that takes its party away."""
    up: Collection[PersonId] = ()
    """Whose state says that they are hurt and who are up again (1063)."""
    off: Collection[PersonId] = ()
    """Who has a day off (SC72)."""
    met: Collection[PersonId] = ()
    """Whom the player has met by the save alone, never by this picture (`not_counted`). Nobody for a scene's backdrop."""


def burnt_out(at: Instant) -> frozenset[str]:
    """The rates that an empty store has stopped."""
    return frozenset(name for store in EMPTY for name in stopped(at.table, store))


def trips_away(catalogue: Catalogue, economy: Economy) -> dict[CardId, Trip]:
    """Those that take their party out of the town. A party at work in it has a trip too."""
    return {card: state.trip for card, state in economy.cards.items() if state.trip is not None and card in catalogue.cards
            and (catalogue.cards[card].hours_out is not None or catalogue.cards[card].crosses)}


def now_of(catalogue: Catalogue, story: Story, at: Instant) -> Now:
    def newest(when: Since | None) -> tuple[int, int]:
        return (when.dawn, when.visited) if when else (-1, -1)

    economy = at.town.economy
    trips = trips_away(catalogue, economy)
    running = {person: tuple(card for card in hands if card in catalogue.cards and card not in trips) for person, hands in at.table.each.items() if hands}
    built = [card for card, state in economy.cards.items() if card in catalogue.cards and finished(state, catalogue.cards[card])]
    asked = sorted(reversed([*story.asked.items()]), key=lambda one: newest(one[1].first), reverse=True)
    played = catalogue.beats.get(story.unshown[0].beat) if story.unshown else None
    return Now(played.who if played else (), running,
               tuple(catalogue.questions[offer].who for offer, _ in asked if offer in catalogue.questions),
               tuple(sorted(built, key=lambda card: newest(story.since.get(card)), reverse=True)),
               burnt_out(at), frozenset(person for trip in trips.values() for person in (*trip.people, *trip.along)),
               frozenset(said_hurt(catalogue, at.town.facts)) & {*people_in(catalogue, at.town.facts, economy.hurts)},
               day_off(at.town))


def focus(now: Now, figures: Sequence[FigureView], builds: Sequence[tuple[int, int]]) -> FocusView | None:
    """Whom other than the player the playing scene or else the newest open question names, else the newest finished build in this picture, else the
    player. `builds` are where those are, the newest first."""
    at = {figure.person: (figure.x, figure.y) for figure in figures}
    for names in (now.scene, *now.asked):
        for person in names:
            if person != PLAYER and person in at:
                return FocusView(*at[person])
    spot = next(iter(builds), at.get(PLAYER))
    return None if spot is None else FocusView(*spot)
