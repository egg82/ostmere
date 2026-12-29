"""Talk, notes and the coming home (made.py writes them)."""
from ashfall_app.api.game import words as w
from ashfall_app.api.game.base import Thing
from ashfall_app.game.told import HomePart, LinkTo, Voice
from tests.api.reset.made_parts import LONG, MILL, PEOPLE, STORES, line, link

ORLA, _, _, PIM = PEOPLE[:4]
MAXIMILIENNE = PEOPLE[17]
type Over = dict[str, object]


def talked(i: int | str, text: str, voice: Voice = Voice.TELLING, who: Thing | None = None, links: list[w.Link] | None = None) -> w.TalkLine:
    return w.TalkLine(**dict(line(i, text, voice, who, links=links)), unheard=True, reply=False)


def home(part: HomePart, i: int | str, text: str, links: list[w.Link] | None = None, leads: w.Beside | None = None) -> w.HomeLine:
    return w.HomeLine(**dict(line(i, text, links=links).model_copy(update={"leads": leads})), home_part=part)


def note(i: int, text: str, beside: w.Beside | None = None, links: list[w.Link] | None = None) -> w.Note:
    return w.Note(line=f"n{i}", text=text, beside=beside, links=links or [], leads=None)


def thing(id: str) -> Thing:
    return Thing(id=id, name=id)


def hard() -> Over:
    """Two lines and a nag, the longest name there is among them, and a note beside each kind of thing and beside nothing."""
    return {
        "talk": [
            talked("t1", "Has anyone seen my good brush? It was on the sill, and now there's a cat on the sill.", Voice.PERSON, PIM),
            talked("t2", "It's in the soup.", Voice.PERSON, MAXIMILIENNE),
            talked("t3", "The mill door's still green. I only say so because I walk past it every morning, and so does everybody else.", Voice.PERSON, ORLA)],
        "notes": [
            note(1, "Each coat takes a day to dry.", w.Beside(to=LinkTo.CARD, id="c01")),
            note(2, "Nobody can open a store that's full. Use some first.", w.Beside(to=LinkTo.STORE, id=STORES[1].id)),
            note(3, "A question keeps. Come back to it when you like.", w.Beside(to=LinkTo.QUESTION, id="q3")),
            note(4, "The mill has its own page now, and so has the quay.", links=[link(LinkTo.PLACE, MILL, "The mill")])],
    }


def quiet_day() -> Over:
    """One short line from somebody who is nowhere the player can go, and a note as long as a line gets."""
    return {"talk": [talked("t1", "It's in the soup.", Voice.PERSON, PEOPLE[30])], "notes": [note(1, LONG)]}


def raid() -> Over:
    """The raid line has nobody's voice, and a place in it."""
    return {"talk": [talked("t1", "Somebody went through the carts at the mill in the night and took fourteen biscuits.", links=[link(LinkTo.PLACE, MILL, "the mill")]),
                     talked("t2", "Has anyone seen my good brush?", Voice.PERSON, PIM)]}


def reply() -> Over:
    return {"talk": [talked("t1", "Red, then. I'll want the big brush.", Voice.PERSON, ORLA)]}


def hushed() -> list[w.HomeLine]:
    """A coming home that says only what is waiting."""
    return [home(HomePart.WAITING, "h1", "The mill door still wants its second coat.", links=[link(LinkTo.PLACE, MILL, "The mill door")])]


def home_short() -> list[w.HomeLine]:
    return [home(HomePart.OPENER, "h1", "The kettle's on. Nobody says where you've been."),
            home(HomePart.WAITING, "h2", "Orla has something to ask you.", links=[link(LinkTo.QUESTION, thing("q3"), "something to ask you")])]


def home_hard() -> list[w.HomeLine]:
    """What was finished, what was lost and why, and five things waiting, one of them naming two pages."""
    return [
        home(HomePart.OPENER, "h1", "The gate's been painted. So has the gatekeeper's dog, a little."),
        home(HomePart.FINISHED, "h2", "They finished the long fence while you were out."),
        home(HomePart.FINISHED, "h3", "The north shed has both its coats."),
        home(HomePart.WAITING, "h5", "Orla has something to ask you.", links=[link(LinkTo.QUESTION, thing("q3"), "something to ask you")]),
        home(HomePart.WAITING, "h6", "What colour, then? Bertrand's still waiting to hear, and he has the lid off the tin.", links=[link(LinkTo.QUESTION, thing("q2"), "What colour, then?")]),
        home(HomePart.WAITING, "h7", "The south shed needs four more tins of red.", links=[link(LinkTo.CARD, thing("c01"), "The south shed")]),
        home(HomePart.WAITING, "h8", "A card's been pinned up at the mill, and another by the shed.", links=[link(LinkTo.PLACE, MILL, "the mill"), link(LinkTo.CARD, thing("c14"), "the shed")]),
        home(HomePart.WAITING, "h9", "The painters are out of marbles.", links=[link(LinkTo.STORE, STORES[4], "marbles")]),
        home(HomePart.LOST, "h4", "The damp got into twelve sheets of blotting paper. The back shed has no door."),
    ]
