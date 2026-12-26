"""The job that has somebody's hands before their own mix does (781): one that they are out on, one that names them alone and ends,
or a crew's that is under way, in the order their day takes them."""
from ...design.ids import PersonId
from ...engine.core.ids import CardId
from ..hands.pace import fit
from ..hands.people import Folk
from ..shares import alike, without
from ..stores import Town
from .hurts import off_work
from .own_jobs import firsts


def job_of(town: Town, who: PersonId) -> CardId | None:
    """For anybody but the player, whose own is `Day.tap`. None while their mix has them."""
    folk = Folk(town)
    away, crew = folk.away.get(who), folk.crew_of.get(who)
    if not fit(town, who) or away is None and folk.food is not None:
        return None
    mine = firsts(town, who, folk.own(who))
    under_way = {card.id for card in folk.for_crew.get(crew, ()) if not card.standing} if crew else set[CardId]()
    ahead = folk.day_of(who) if away else (*alike(mine), *(folk.work_of(crew) if crew else ()))
    return next((card for head in without(ahead, off_work(town, who))[:1] for card in head if card == away or card in mine or card in under_way), None)
