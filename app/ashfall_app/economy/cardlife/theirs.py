"""What is another's job (SC24): the player can't be one of the people on it, now or at another time. One rule for every card. Such a
job is on Town, its place's page and its doer's row, and nowhere that asks what the player does."""
from collections.abc import Iterable, Mapping

from ...design.cards import ByParty, Card
from ...design.effects import CrewTarget, PersonTarget, Who
from ...design.ids import PLAYER, CrewId, PersonId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId
from ..cards import Wait, state_of, waits
from ..hands.people import Folk
from ..stores import Town
from .parties import why_not

type Named = tuple[CrewId | None, tuple[PersonId, ...]]
"""Those that one entry of a card's `crew` names, under the crew where it names one."""
_NAMING = Same[tuple[Card, ...]](keeps=2)


def theirs(town: Town) -> Mapping[CardId, tuple[Named, ...]]:
    """Each job that is somebody else's, with who does it."""
    return _of(town, _naming(town))


def _of(town: Town, cards: Iterable[Card]) -> Mapping[CardId, tuple[Named, ...]]:
    folk = Folk(town)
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
    lead = _named(folk, doer.crew)
    along = [_named(folk, m.who) for m in doer.along if m.who is not None and folk.town.facts.holds(m.when)]
    who = tuple(named for named in (lead, *along) if named[1])
    return who if lead[1] and not any(PLAYER in people for _, people in who) else ()


def _named(folk: Folk, who: Who) -> Named:
    """Those that one entry of a card's `crew` names now, the player too while they are out. A crew with nobody else here is
    anybody's, so it names none but the player."""
    name = who.person if isinstance(who, PersonTarget) else who.crew if isinstance(who, CrewTarget) else folk.state_names(who)
    if record := folk.records.get(CrewId(str(name))):
        return record.crew, tuple(dict.fromkeys((*folk.named[record.crew], *folk.members(record, (PLAYER,)))))
    return None, (PersonId(str(name)),) if name == PLAYER or name in folk.town.plan.catalogue.people else ()


def waits_for_player(town: Town, card: Card) -> bool:
    """It waits to be started, to have somebody sent, or for the tap that says how it went."""
    why = set(waits(town, card))
    if not why & {Wait.TAP, Wait.PARTY} or why - {Wait.TAP, Wait.PARTY, Wait.PILE, Wait.HELD}:
        return False
    return Wait.PARTY not in why or not isinstance(card.doer, ByParty) or any(why_not(town, card, p) is None for p in _picked(card.doer))
