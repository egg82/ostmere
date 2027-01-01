"""What is another's job (SC24): the player can't be one of the people on it, now or at another time. One rule for every card. Such a
job is on Town, its place's page and its doer's row, and nowhere that asks what the player does."""
from collections.abc import Iterable, Mapping

from ...design.cards import ByParty, Card, SetTo
from ...design.catalogue import Catalogue
from ...design.conditions import Fact
from ...design.effects import CrewTarget, PersonTarget, StateTarget, Who
from ...design.evaluate import reads
from ...design.ids import PLAYER, CrewId, PersonId, StateId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId
from ..cards import Wait, state_of, waits
from ..hands.people import Folk, folk_of
from ..settling.once import once
from ..skills.pupils import pupil
from ..stores import Town
from .parties import why_not

type Named = tuple[CrewId | None, tuple[PersonId, ...]]
"""Those that one entry of a card's `crew` names, under the crew where it names one."""
_NAMING = Same[tuple[Card, ...]](keeps=2)


@once
def theirs(town: Town) -> Mapping[CardId, tuple[Named, ...]]:
    """Each job that is somebody else's, with who does it. One whose crew is a state that can still be changed to the player stays
    the player's until it is done, whoever is named now, so that it doesn't move about."""
    open_to = _can_become_player(town.plan.catalogue)
    return _of(town, (card for card in _naming(town) if not _named_by(card, open_to)))


def _can_become_player(made: Catalogue) -> frozenset[StateId]:
    return frozenset(state for question in made.questions.values() for answer in question.changes
                     for state, to in answer.sets.items() if isinstance(to, SetTo) and pupil(made, state, to.value) == PLAYER)


def _named_by(card: Card, states: frozenset[StateId]) -> bool:
    doer = card.doer
    return not isinstance(doer, ByParty) and isinstance(doer.crew, StateTarget) and doer.crew.state in states


def _of(town: Town, cards: Iterable[Card]) -> Mapping[CardId, tuple[Named, ...]]:
    folk = folk_of(town)
    return {card.id: who for card in cards if (who := _doers(folk, card))}


def _naming(town: Town) -> tuple[Card, ...]:
    return _NAMING.of(town.plan.catalogue, lambda: tuple(card for card in town.plan.catalogue.cards.values() if _names(card)))


def _names(card: Card) -> bool:
    """The part that no town changes: a job that could be somebody else's."""
    if isinstance(card.doer, ByParty):
        return not (card.at_share or PLAYER in _picked(card.doer) or any(m.who == PersonTarget(PLAYER) for m in card.doer.along))
    return card.doer.crew not in (None, PersonTarget(PLAYER))


def _picked(doer: ByParty) -> tuple[PersonId, ...]:
    """Those the player can send, and those who go with nobody sent."""
    return tuple(dict.fromkeys((*doer.come, *doer.if_empty)))


def _only_holds_a_setting(card: Card) -> bool:
    """It has no work, price, time away or outcome: it is no job."""
    return bool(card.settings) and card.hours_out is None and not card.outcomes and not any(
        case.value for case in (*card.work_hh, *card.inputs))


def named_alone(town: Town) -> Mapping[CardId, frozenset[PersonId]]:
    """Of those, the jobs that name people and no crew, with whom they name. No other day takes one into a mix (SC30)."""
    cards = (card for card in _naming(town) if not isinstance(card.doer, ByParty) and not isinstance(card.doer.crew, CrewTarget))
    return {card: frozenset(p for _, people in who for p in people)
            for card, who in _of(town, cards).items() if all(crew is None for crew, _ in who)}


def _doers(folk: Folk, card: Card) -> tuple[Named, ...]:
    """Nothing: the job is the player's business."""
    doer = card.doer
    if isinstance(doer, ByParty):
        trip = state_of(folk.town.economy, card.id).trip
        return ((None, trip.people if trip else _picked(doer)),)
    if doer.crew is None or any(m.who is not None and (m.who == PersonTarget(PLAYER) or folk.state_names(m.who) == PLAYER) for m in doer.along):
        return ()
    lead = _on_the_walk(folk, card) if _walkers_crew(folk.town.plan.catalogue, doer.crew) else _named(folk, doer.crew, card.standing is not None)
    along = [_named(folk, m.who) for m in doer.along if m.who is not None and folk.town.facts.holds(m.when)]
    who = tuple(named for named in (lead, *along) if named[1])
    return who if lead[1] and not any(PLAYER in people for _, people in who) else ()


def _named(folk: Folk, who: Who, stands: bool = False) -> Named:
    """Those that one entry of a card's `crew` names now, the player too while they are out. A crew with nobody else here is
    anybody's, so it names none but the player. A job that `stands` because everybody has left its crew is still that crew's."""
    name = who.person if isinstance(who, PersonTarget) else who.crew if isinstance(who, CrewTarget) else folk.state_names(who)
    if record := folk.records.get(CrewId(str(name))):
        there = folk.named if stands and record.crew in folk.emptied else folk.on
        return record.crew, tuple(dict.fromkeys((*there[record.crew], *folk.members(record, (PLAYER,)))))
    return None, (PersonId(str(name)),) if name == PLAYER or name in folk.town.plan.catalogue.people else ()


def _walkers_crew(made: Catalogue, who: Who) -> bool:
    """A crew whose record names nobody: it is whoever is on the walk."""
    return isinstance(who, CrewTarget) and any(r.crew == who.crew and r.lead is None and not r.members for r in made.crews)


def _on_the_walk(folk: Folk, card: Card) -> Named:
    """Those of the walk that the card follows, the latest where it can follow more than one. Nobody: no walk has left."""
    cards = folk.town.economy.cards
    trips = [trip for walk in _walks(folk.town.plan.catalogue, card) if (state := cards.get(walk)) and (trip := state.trip or state.last_trip)]
    return None, max(trips, key=lambda t: t.left_at).people if trips else ()


def _walks(made: Catalogue, card: Card) -> frozenset[CardId]:
    """The parties that the card's `when` wants done, through the walkers' own jobs."""
    out, seen, todo = set[CardId](), {card.id}, [card]
    while todo:
        for fact, name in reads(todo.pop().when):
            if fact is Fact.DONE and (before := made.cards.get(CardId(name))) and before.id not in seen:
                seen.add(before.id)
                if isinstance(before.doer, ByParty):
                    out.add(before.id)
                elif before.doer.crew is not None and _walkers_crew(made, before.doer.crew):
                    todo.append(before)
    return frozenset(out)


def only_one(town: Town, card: Card) -> PersonId | None:
    """Whom the tap alone sends: the one person there is to pick on a job for others that waits, where nothing is set first."""
    if not isinstance(card.doer, ByParty) or card.settings or len(could := _picked(card.doer)) != 1:
        return None
    return could[0] if card.id in theirs(town) and waits_for_player(town, card) else None


def waits_for_player(town: Town, card: Card) -> bool:
    """It waits to be started, to have somebody sent, or for the tap that says how it went. Never one that goes by itself and is only
    short of a store, one that nobody starts, or one that only holds a setting."""
    if card.at_dawn or _only_holds_a_setting(card):
        return False
    why = set(waits(town, card))
    if not why & {Wait.TAP, Wait.PARTY} or why - {Wait.TAP, Wait.PARTY, Wait.PILE, Wait.HELD}:
        return False
    return not isinstance(card.doer, ByParty) or any(why_not(town, card, p) is None for p in _picked(card.doer))
