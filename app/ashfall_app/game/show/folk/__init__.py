"""The town's list of people (SC72, ruling 522): whoever is met and in town now, the player left out."""
from ....design.ids import PLAYER, PersonId, StateId
from ....economy.cardlife.hurts import in_bed
from ....economy.cardlife.parties import busy_with
from ....economy.hands.people import crews_by, getting_food, in_town
from ...actions import Refusal, Why
from ...drawn import PersonView
from ...town.figures import face_of
from ...town.now import now_of
from ...work import Named
from ..desk import TOWN, Desk
from ..kept import kept_words
from ..names import card_name
from ..said import called


def townsfolk(d: Desk) -> tuple[PersonView, ...]:
    """`doing` is the whole sentence. It names a card only where that card is on screen, the newest of those they have hands on.
    `crew` is one with a word of its own, so that the list has a row to put them under."""
    hands = now_of(d.catalogue, d.save.story, d.at).running
    shown = [card.id for card in reversed(d.cards)]
    template = d.words.own.get("state:doing", "")
    fed, food = getting_food(d.at.town), d.words.own.get("state:getting_food", "")
    crews = crews_by(d.at.town)
    out = list[PersonView]()
    for who in in_town(d.at.town):
        if who == PLAYER or who not in d.met:
            continue
        job = food if who in fed else next((card_name(d, c) for c in shown if c in hands.get(who, ())), "")
        doing = template.replace("{person}", called(d, who, d.facts)).replace("{job}", job) if job else ""
        crew = crews.get(who)
        out.append(PersonView(who, face_of(who, d.words.looks.get(who, ()), d.words.drawn, d.facts), crew if f"crew:{crew}" in d.words.own else None,
                              TOWN, doing or None, _kept(d, who)))
    return tuple(out)


def _kept(d: Desk, who: PersonId) -> str | None:
    """Why no card can take them now, in the party board's words. A card that keeps them is never in their sentence: no hands are on it."""
    job = busy_with(d.at.town.economy, d.catalogue, who)
    if job is not None:
        why, by = Why.BUSY, job
    elif who in in_bed(d.at.town):
        why, by = Why.HURT, StateId(Why.HURT.value)
    else:
        return None
    return kept_words(d, (Refusal(why, people=((who, by),)),)).get((Named.KEEPS, by))
