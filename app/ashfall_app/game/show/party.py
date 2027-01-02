"""One party on one card before anybody is sent (SC27): what the economy would do with it if it were sent now. Whoever
the player hasn't met is counted and not named (SC52, ruling 426). Those who go along are named after those who fill the places (556)."""
import math
from collections.abc import Mapping, Set
from dataclasses import replace

from ...design.cards import ByParty, Card
from ...design.catalogue import Catalogue
from ...design.conditions import Fact
from ...design.ids import PLAYER, PLAYER_IS, PersonId
from ...economy.cardlife import one_round, parties
from ...economy.cardlife.odds import odds_now
from ...economy.cards import set_now, state_of
from ...economy.placing.party_waits import waits_home
from ...economy.skills.tops import paced
from ...economy.stages import TOWN
from ...economy.state import Trip
from ...economy.stores import Town
from ...economy.walkers import bar
from ...engine.core.ids import CardId, StoreId
from ..actions import Refusal, Why
from ..known import Seam
from ..save import Save
from ...economy.steps import Odds
from ..views.choices import Bar, Party
from ..work import Named
from .desk import Desk, desk
from .kept import halves, hurts_of, kept_words
from .picked import WHY, Picked, could_go, keeps, not_built, picked
from .said import called

MEALS = StoreId("meals")


def party(save: Save, catalogue: Catalogue, card_id: CardId, people: tuple[PersonId, ...]) -> Party | Refusal:
    return _asked(desk(save, catalogue, Seam()), card_id, people)


def if_empty(d: Desk, card: Card) -> Party | None:
    """Those who leave with nothing more from the player (SC27), as the board would say of them if they were picked. Those the player has
    named are set aside, and nobody is tapped."""
    state = state_of(d.save.economy, card.id)
    if not isinstance(card.doer, ByParty) or state.trip or card.at_share or state.next_party is None or not_built(card):
        return None
    town = d.at.town
    unnamed = replace(town, economy=replace(town.economy, cards={**town.economy.cards, card.id: replace(state, next_party=())}))
    now = parties.party_now(unnamed, card)
    got = _asked(d, card.id, now.people) if now.goes and now.people else None
    return got if isinstance(got, Party) else None


def unnamed(refusal: Refusal, met: Set[PersonId]) -> Refusal:
    """One that would name somebody the player hasn't met says only that the party is short."""
    return refusal if all(p in met for p, _ in refusal.people) else Refusal(Why.PARTY_SIZE)


def _asked(d: Desk, card_id: CardId, people: tuple[PersonId, ...]) -> Party | Refusal:
    card = d.catalogue.cards.get(card_id)
    if card is None or card not in d.cards or not isinstance(card.doer, ByParty):
        return Refusal(Why.GONE)
    got = picked(d.at.town, card, people)
    if isinstance(got, Refusal):
        return got
    now, takes = got.now, got.takes
    row = one_round.takes(d.at.town, card)   # what the tile has already, for whoever would go by now
    on_top = {s: more for s, n in takes.items() if (more := n - row.get(s, 0)) > 0}
    home = waits_home(d.at.town, card)   # the player can be named for when they are back (1130)
    cant = {c.person: Refusal(WHY[c.why], people=((c.person, keeps(c)),)) for c in now.cant if not (home and c.person == PLAYER and c.why is parties.Why.BUSY)}
    unknown = {c.person for c in now.missing if c.person not in d.met}
    others = tuple((p, cant.get(p) or _with(d.at.town, card, now, p)) for p in could_go(card.doer) if p in d.met and p not in now.people and not parties.lost(d.at.town, p))
    named = tuple(p for p in now.people if p in d.met)
    leaving = parties.on_it(d.catalogue, replace(state_of(got.town.economy, card.id), trip=got.trip))
    there = tuple(p for p in leaving if p not in now.people and p != PLAYER and p in d.met)
    you = (PLAYER,) if PLAYER in leaving and PLAYER not in now.people else ()
    along = (*(called(d, p, d.facts) for p in there), *(called(d, p, d.facts).lower() for p in you))
    return Party(
        along=along, people=named, unnamed=len(leaving) - len(named) - len(there) - len(you), odds=_odds(d.at.town, card, now.people), others=others, refusal=unnamed(got.refusal, d.met) if got.refusal else None, out=_out(got.town, card, got.trip), cold=(), coats=(),
        food=on_top.get(MEALS, 0), fuel=tuple((s, n) for s, n in on_top.items() if s != MEALS), hurts=tuple(h for h in hurts_of(d.at.town, now.cant) if h.person in d.met), names=_names(d, got, card, others, unknown),
        bars=_bars(d.at.town, card, now.people, named, tuple(p for p, _ in others)),
        halves=halves(d, (*(why for _, why in others if isinstance(why, Refusal)), *((unnamed(got.refusal, d.met),) if got.refusal else ()))))


def bars_of(d: Desk) -> tuple[Bar, ...]:
    """Whoever has something on theirs, and the player while they are away."""
    town = d.at.town
    away = (PLAYER,) if d.facts.value((Fact.STATE, PLAYER_IS)) != TOWN else ()
    return tuple(Bar(p, bar.stands(town, p)) for p in (*away, *sorted(d.met - {PLAYER})) if p == PLAYER or bar.stands(town, p))


def _bars(town: Town, card: Card, people: tuple[PersonId, ...], named: tuple[PersonId, ...], others: tuple[PersonId, ...]) -> tuple[Bar, ...]:
    if not bar.seen(town, card.id):
        return ()
    along = {p: (*people, p) for p in others}
    return tuple(Bar(p, bar.stands(town, p), bar.puts(town, card.id, p, along.get(p, people))) for p in (*named, *others))


def _odds(town: Town, card: Card, people: tuple[PersonId, ...]) -> Odds | None:
    """The figures the roll goes by. None for a card with no outcomes, and while nobody is picked."""
    if not card.outcomes or not people:
        return None
    odds = odds_now(town, card, people, set_now(card, town.facts))
    return Odds(odds.known, odds.chances if odds.known else ())


def _with(town: Town, card: Card, now: parties.Party, person: PersonId) -> Odds | None:
    """With them along, or in the one's place on a card that takes one. None where there is no room."""
    if now.places > 1 and len(now.people) >= now.places:
        return None
    return _odds(town, card, (person,) if now.places == 1 else (*now.people, person))


def _out(town: Town, card: Card, trip: Trip) -> int | None:
    """Every stage that is left, as the economy will time each. None: it is worked by the hour."""
    state, seconds = state_of(town.economy, card.id), 0
    for stage in range(state.stage, max(card.stages or 1, state.stage + 1)):
        there = replace(town, economy=replace(town.economy, cards={**town.economy.cards, card.id: replace(state, stage=stage)}))
        one = parties.lasts_now(there, card, trip)
        if one is None:
            return None
        seconds += one
    return math.ceil(seconds / paced(card, town.facts, town.plan.paced))


def _names(d: Desk, got: Picked, card: Card, others: tuple[tuple[PersonId, Refusal | Odds | None], ...], unknown: set[PersonId]) -> Mapping[tuple[Named, str], str]:
    """`unknown` are those picked whom the player hasn't met. They are counted and not named."""
    people = (*(p for p in got.now.people if p in d.met), *(p for p, _ in others))
    out = {(Named.PERSON, str(p)): called(d, p, d.facts) for p in people}
    out |= {(Named.STORE, str(s)): d.words.own.get(f"item:{s}", "") for s in got.takes}
    out |= {(Named.OUTCOME, o.id): d.words.own.get(f"outcome:{card.id}={o.id}", d.words.own.get(f"outcome:{o.id}", o.id)) for o in card.outcomes}   # with no word of its own, the sheets' id is the word (format.md)
    short_of = len(unknown) or got.now.least - len(got.now.people)
    out |= kept_words(d, (*(why for _, why in others if isinstance(why, Refusal)), *((unnamed(got.refusal, d.met),) if got.refusal else ())), short_of)
    return {key: word for key, word in out.items() if word}
