"""The town's list of people (SC72, ruling 522): whoever is met and in town now, the player left out."""
from ....design.ids import PLAYER
from ....economy.hands.people import getting_food, in_town
from ...drawn import PersonView
from ...town.figures import face_of
from ...town.now import now_of
from ..desk import TOWN, Desk
from ..names import card_name
from ..said import called


def townsfolk(d: Desk) -> tuple[PersonView, ...]:
    """`doing` is the whole sentence. It names a card only where that card is on screen, the newest of those they have hands on."""
    hands = now_of(d.catalogue, d.save.story, d.at).running
    shown = [card.id for card in reversed(d.cards)]
    template = d.words.own.get("state:doing", "")
    fed, food = getting_food(d.at.town), d.words.own.get("state:getting_food", "")
    out = list[PersonView]()
    for who in in_town(d.at.town):
        if who == PLAYER or who not in d.met:
            continue
        job = food if who in fed else next((card_name(d, c) for c in shown if c in hands.get(who, ())), "")
        doing = template.replace("{person}", called(d, who, d.facts)).replace("{job}", job) if job else ""
        out.append(PersonView(who, face_of(who, d.words.looks.get(who, ()), d.words.drawn, d.facts), None, TOWN, doing or None, None))
    return tuple(out)
