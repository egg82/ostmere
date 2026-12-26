"""What is another's job (SC24, ruling 704): everybody its `crew` names now is somebody other than the player, and it asks nothing
of the player. One rule for every card. Such a job is on its place's page and its doer's row, and nowhere that asks."""
from collections.abc import Iterable, Mapping

from ...design.cards import ByParty, Card
from ...design.effects import CrewTarget, PersonTarget, Who
from ...design.evaluate import first
from ...design.ids import PLAYER, CrewId, PersonId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId
from ..cards import state_of
from ..hands.people import Folk
from ..stages import players_start, taps, under_way
from ..stores import Town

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
    return not (isinstance(card.doer, ByParty) or card.doer.crew in (None, PersonTarget(PLAYER)) or card.passes or card.on_tasks)


def named_alone(town: Town) -> Mapping[CardId, frozenset[PersonId]]:
    """Of those, the jobs that name people and no crew, with whom they name. No other day takes one into a mix (SC30)."""
    cards = (card for card in _naming(town) if not isinstance(card.doer, ByParty) and not isinstance(card.doer.crew, CrewTarget))
    return {card: frozenset(p for _, people in who for p in people)
            for card, who in _of(town, cards).items() if all(crew is None for crew, _ in who)}


def _doers(folk: Folk, card: Card) -> tuple[Named, ...]:
    """Nothing: the job is the player's business."""
    doer = card.doer
    if isinstance(doer, ByParty) or doer.crew is None:
        return ()
    lead = _named(folk, doer.crew)
    along = [_named(folk, m.who) for m in doer.along if m.who is not None and folk.town.facts.holds(m.when)]
    who = tuple(named for named in (lead, *along) if named[1])
    return who if lead[1] and not any(PLAYER in people for _, people in who) and not _asks(folk.town, card) else ()


def _named(folk: Folk, who: Who) -> Named:
    """Those that one entry of a card's `crew` names now, the player too while they are out. A crew with nobody else here is
    anybody's, so it names none but the player."""
    name = who.person if isinstance(who, PersonTarget) else who.crew if isinstance(who, CrewTarget) else folk.state_names(who)
    if record := folk.records.get(CrewId(str(name))):
        return record.crew, tuple(dict.fromkeys((*folk.named[record.crew], *folk.members(record, (PLAYER,)))))
    return None, (PersonId(str(name)),) if name == PLAYER or name in folk.town.plan.catalogue.people else ()


def _asks(town: Town, card: Card) -> bool:
    """It waits to be sent or its outcome waits for a tap, it has stages and a setting to change, or somebody is out on it. A round that
    a crew takes up again by itself waits for no tap, and a job whose start is the player's waits for none once it is started (SC81)."""
    state = state_of(town.economy, card.id)
    begun = players_start(card) and not card.outcomes and (state.tapped or under_way(state))
    settable = card.stages is not None and any(first(s.values, town.facts.holds) for s in card.settings)
    return card.standing is None and taps(card, town.facts) and not begun or settable or state.trip is not None
