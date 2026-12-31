"""The payloads for the places (made.py): the town at its fullest, an outpost, a place that is finished, and the first visit's one
tab. Made up like made_parts.py."""
from ashfall_app.api.game import around as a, picture as p, questions as qs, words as w
from ashfall_app.api.game.base import Thing
from ashfall_app.game.told import LinkTo
from ashfall_app.game.work import CardGroup, Matters, ScreenKind
from tests.api.reset.made_parts import DAY, LONG, MILL, NOW, PEOPLE, QUAY, TOWN, answer, card, day, link, picture, price, stores

LANE, YARD, LOFT = Thing(id="l3", name="Cooper's Lane"), Thing(id="l4", name="The dye yard"), Thing(id="l5", name="The sail loft")
ORLA, BERTRAND = PEOPLE[0], PEOPLE[1]


def place(t: Thing, **over: object) -> p.Place:
    return p.Place.model_validate({"place": t.id, "name": t.name, "new": False, "picture": picture(t.id), "reached": None, "counts": [],
                                   "became": None, "past": [], **over})


def people() -> list[p.Person]:
    at = {i: MILL for i in (1, 2, 3)} | {4: QUAY}
    return [p.Person(person=t.id, name=t.name, face=f"face_{t.id}", stands_idle=False, day_off=False, no_work=False, short_jobs=[], in_group=None, can_go=[], crews_to_go=[], stays=None, bent=[], in_crew=None, at_place=at.get(i, TOWN), doing=None if i % 3 == 0 else f"{t.name}: mixing red paint", job_name=None if i % 3 == 0 else "mixing red paint", card=None,
                     kept="In bed until Thursday." if i == 2 else None) for i, t in enumerate(PEOPLE)]


def changeable(q: str, at: Thing, who: Thing | None, ask: str) -> qs.Changeable:
    return qs.Changeable(question=q, place=at.id, beside=w.Beside(to=LinkTo.PERSON if who else LinkTo.PLACE, id=(who or at).id), asks=[], paragraphs=[ask], told="She'll notice.", row_line=ask, in_full=[ask], answers=[
        answer(9, "Orla", "She has it now.", stands=True), answer(10, "Nobody", "Leave it on the hook.", cost=[price(0, 2, 40)])])


def hard() -> dict[str, object]:
    cards = [card(i) for i in range(30)]
    cards[2] = card(2, at_place=MILL, links=[link(LinkTo.PERSON, BERTRAND, "Bertrand")], paragraphs=["Ask Bertrand for the big brush."])
    cards[3] = card(3, CardGroup.UNDER_WAY, at_place=MILL, matters=Matters.TIME_LEFT, ready_at=NOW + DAY, out=[BERTRAND])
    cards[4] = card(4, None, at_place=MILL, stages=[], price=[], matters=Matters.COUNT, count="14 doors painted")
    cards[5] = card(5, at_place=LANE, paragraphs=["The same red as the mill."], links=[link(LinkTo.PLACE, MILL, "the mill")])
    return {
        "screens": [a.Screen(screen=s, new=s is ScreenKind.MAP) for s in (ScreenKind.WORK, ScreenKind.TOWN, ScreenKind.MAP, ScreenKind.BOOK)],
        "places": [place(TOWN, counts=["3 nights of candles left"]), place(MILL, new=True, reached="The bridge road, by cart.",
                   counts=["2 sacks of chalk"]), place(QUAY), place(LANE, became="Finished. Every door on it is red.",
                   past=["The first door was painted twice.", LONG]), place(YARD), place(LOFT, picture=None)],
        "people": people(), "cards": cards, "stores": stores(),
        "days": [day(0), day(1), day(2), day(9, crew=True)],
        "changeable": [changeable("q4", TOWN, None, "Who keeps the key to the paint shed?"),
                       changeable("q5", MILL, None, "Who has the key to the mill?"), changeable("q6", MILL, BERTRAND, "Who holds his ladder?")],
        "questions": [qs.Question(question="q1", asks=[ORLA], place=TOWN.id, paragraphs=["What colour for the door at the mill, then?"],
                                 answers=[answer(1, "Red", "Two coats."), answer(2, "Green", "As it was.")], told="Somebody will remember.",
                                 asked_days=1, new=True, again=False, holds=None, soon=False,
                                 links=[link(LinkTo.PLACE, MILL, "the mill")])],
        "goal": a.Goal(text="Paint the mill door before the rain comes.", leads=w.Beside(to=LinkTo.PLACE, id=MILL.id), tallies=[]),
    }


def early() -> dict[str, object]:
    return {"screens": [a.Screen(screen=ScreenKind.WORK, new=False)], "cards": [card(0)], "places": [place(TOWN)],
            "days": [day(0)]}
