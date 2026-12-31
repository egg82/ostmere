"""Whoever the player has met who is alive and can be given no work for now, and why (SC72, 1159). They are in no list for sending or
placing, and nobody's hands or mouth by it."""
from collections.abc import Container, Mapping

from ....design.cards import SetTo
from ....design.ids import PLAYER, PersonId, StateId
from ....economy.cardlife.hurts import in_bed
from ....economy.cardlife.parties import LOST, busy_with
from ....economy.placing.on_crew import in_town
from ....economy.settling.by_facts import lives_at, state_of
from ....story.scenes import at_light
from ...actions import Refusal, Why
from ...work import Named
from ..desk import Desk
from ..kept import kept_words


def kept(d: Desk, who: PersonId) -> str | None:
    """Why no card can take them now, in the party board's words. A card that keeps them is never in their sentence: no hands are on it."""
    job = busy_with(d.at.town.economy, d.catalogue, who)
    if job is not None:
        why, by = Why.BUSY, job
    elif who in in_bed(d.at.town):
        why, by = Why.HURT, StateId(Why.HURT.value)
    else:
        return None
    return kept_words(d, (Refusal(why, people=((who, by),)),)).get((Named.KEEPS, by))


def off_now(d: Desk, placed: Container[PersonId]) -> Mapping[PersonId, str | None]:
    """In the roster's order. `placed`: who has a place that says it. None: that does, `down` does, or nothing says when they start. Whoever lives elsewhere, or is on a
    road that the player isn't on, isn't here: nothing says that they are coming."""
    town, out = d.at.town, dict[PersonId, str | None]()
    here, shown, travels = in_town(town), {card.id for card in d.cards}, lives_at(town.facts, PLAYER) == "road"
    for who in d.catalogue.people:
        if who == PLAYER or who not in d.met or who in here:
            continue
        there = lives_at(town.facts, who)
        if there in LOST:
            continue
        if there == "edge" and _joins(d, who):
            out[who] = _starts(d, who)
        elif job := busy_with(town.economy, d.catalogue, who):
            out[who] = kept(d, who) if job in shown else d.words.own.get("state:at_work")   # one of a scene not read yet isn't named
        elif there == "hurt":
            out[who] = None if who in in_bed(town) else d.words.own.get("state:hurt_open")
        elif there == "post" or there == "road" and travels:
            out[who] = None if who in placed else d.words.own.get("state:not_in_town")
    return out


def _joins(d: Desk, who: PersonId) -> bool:
    """Somebody at the edge whom no value of their state brings into town is no one to wait for."""
    state = d.catalogue.states.get(state_of(who))
    return state is not None and "town" in state.values


def _starts(d: Desk, who: PersonId) -> str | None:
    """The tiles' word for a job that opens at the next light, where a scene that plays then brings them in."""
    brings = any(beat.sets.get(state_of(who)) == SetTo("town") for beat in at_light(d.work))
    return d.words.own.get("clock_end:night") if brings else None
