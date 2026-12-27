"""The hard cases of the page's head (made.py writes them): the goal, the season and the stores."""
from ashfall_app.api.game import around as a
from ashfall_app.api.game import words as w
from ashfall_app.api.game.base import Thing
from ashfall_app.game.told import LinkTo
from tests.api.reset.made_parts import MILL, QUAY, STORES, card, source, store

GOAL = ("Get the mill door painted, both sides and the edges, before the rain comes in off the quay and somebody has to stand there "
        "holding a blanket over it again.")
MORE = [Thing(id=f"s{i:02}", name=x) for i, x in enumerate((
    "brushes", "green paint", "string", "jars with lids", "sandpaper", "door hinges that don't match", "soap"), 8)]
DAMP = source("e1", "The damp in the back shed", -750)


def hard() -> dict[str, object]:
    """Fifteen stores in town and four at each of two outposts, a sign counting, and a goal of several lines that waits on a card."""
    town = [store(t, 12 + 23 * i, 400, [source(i, f"Sorting, row {i + 1}", 400 + 330 * i)]
                  + ([source("e2", "What the painters take every morning", -1900)] if i % 4 == 1 else [])
                  + ([DAMP] if i % 3 == 0 else [])) for i, t in enumerate([*STORES, *MORE])]
    town[3] = store(STORES[3], 61.5, 400, [
        source("c03", "Pressing paper by hand", 2125), source("c04", "Pressing paper at the mill", 1333), source("e3", "Two dry rooms", 346), DAMP,
        source("p03", "Pim, who writes everything down twice", -4210), source(None, "Other changes", -620)])
    away = [store(t, 18 + 9 * i, 60, [source(f"t{i}", "The cart from town", 900), source("e4", "The people who live here", -350 * i)], at_place=p)
            for p in (MILL, QUAY) for i, t in enumerate(STORES[:4])]
    return {
        "goal": a.Goal(text=GOAL, leads=w.Beside(to=LinkTo.CARD, id="c01"), tallies=[]),
        "season": a.Season(season_id="dry", next_id=None, name="The dry weeks", effects=["Paint dries in half the time.", "The quay road is open, so carts go twice a day."],
                           next="The long wet", days_left=4),
        "stores": town + away, "cards": [card(i) for i in range(12)],
    }


def last_day() -> dict[str, object]:
    """A sign on its last day, one store, and a long goal that waits on nothing."""
    return {"goal": a.Goal(text=GOAL, leads=None, tallies=[]), "stores": [store(STORES[0], 3, 40, [source(0, "Sorting, row 1", 1250)])],
            "season": a.Season(season_id="dry", next_id="wet", name="The dry weeks", effects=["Paint dries in half the time."], next="The long wet", days_left=1)}


def ends() -> dict[str, object]:
    """A store at each end: empty and drawn on, full and fed, untouched, balanced, without a cap, very slow, and never counted. Then one that
    comes by a claim, and an empty one whose lamp is out."""
    rows = [
        store(STORES[0], 0, 40, [source(0, "Sorting, row 1", 250), DAMP]), store(STORES[1], 40, 40, [source(1, "Mixing", 1250)]),
        store(STORES[2], 7, 40, []), store(STORES[3], 9, 40, [source(3, "Pressing", 750), DAMP]),
        store(STORES[4], 1204, None, [source(4, "Marbles come back by themselves", 5000)]), store(STORES[5], 6, 40, [source("e5", "Moths", -4)]),
        store(STORES[6], 0, None, [], now=None), store(STORES[7], 18, None, [], rated=False),
        store(Thing(id="s08", name="lamp wicks"), 0, 40, [],
              drains=[a.Drain(id="e6", name="The porch lamp", gets_none=True, rate=1000, movable=False, source="e6")]),
    ]
    return {"stores": rows}


def bare() -> dict[str, object]:
    """The first visit: no store yet, and no season."""
    return {"stores": [], "season": None,
            "goal": a.Goal(text="Find a brush.", leads=None, tallies=[])}
