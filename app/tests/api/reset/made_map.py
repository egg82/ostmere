"""The payloads for the drawn map, a road's page and the Rim screen (made.py): one sheet, all five, new ground, a road with its
costs and without, the Rim at its fullest and after the ending. Made up like made_parts.py."""
from ashfall_app.api.game import around as a, picture as p, work as k
from ashfall_app.api.game.base import Amount, Thing
from ashfall_app.game.work import ScreenKind
from ashfall_app.engine.core.units import QUANTITY_SCALE as Q
from tests.api.reset.made_parts import DAY, MILL, NOW, QUAY, TOWN, amount, stores
from tests.api.reset.made_places import LANE, LOFT, YARD, people, place

PLACES = (TOWN, MILL, QUAY, LANE, YARD, LOFT)
BRIDGE = Thing(id="r1", name="The bridge road")
QUAY_ROAD = Thing(id="r2", name="The road along the quay to the sail loft")
TITLES = ("The near side", "Over the bridge", "The dye works and the hill behind them", "Downriver", "The far bank")
# the last two stand close
SPOTS = ((TOWN, 470, 470), (MILL, 170, 250), (QUAY, 760, 620), (LANE, 250, 690), (YARD, 700, 200), (LOFT, 748, 232))

NAMES = [p.MapName(text="The Long Water", x=470, y=560), p.MapName(text="Withy Hill", x=240, y=120)]
"""Of the first two sheets."""


def mark(t: Thing, x: int, y: int) -> p.MapMark:
    return p.MapMark(place=t.id, name=t.name, x=x, y=y)


def sheet(i: int, new: bool = False, marks: tuple[tuple[Thing, int, int], ...] = SPOTS) -> p.MapSheet:
    drawn = p.Picture(drawing=f"map_{i + 1}", shows="A river, two bridges and the roofs along them, drawn from above", width=960,
                      height=832, light=p.Light.DAY, pieces=[p.Piece(piece=f"map_road_{i + 1}", state="whole", x=480, y=560, layer=p.Layer.STANDING, loop=None)], figures=[], focus=None, ash=[], ash_amount=0)
    return p.MapSheet(sheet=f"n{i + 1}", title=TITLES[i], new=new, picture=drawn, marks=[mark(*m) for m in marks], names=NAMES[i:i + 1], lamps=[], rim=[], dunes=False)


def places(new: str | None = None) -> list[p.Place]:
    return [place(t, new=t.id == new) for t in PLACES]


def screens(new: ScreenKind | None = None) -> list[a.Screen]:
    kinds = (ScreenKind.WORK, ScreenKind.TOWN, ScreenKind.MAP, ScreenKind.BOOK, ScreenKind.ROADS, ScreenKind.NEEDS)
    return [a.Screen(screen=s, new=s is new) for s in kinds]


Paid = tuple[str, str, list[Amount], int]


def road(t: Thing, goes: a.Said | None, loses: list[Amount], costs: bool, paid: tuple[Paid, ...], standing: list[a.Said] | None = None,
         turned: a.Said | None = None, setting: k.Setting | None = None) -> a.Road:
    """`paid` is the guards that are paid for, each with its price in stores and in hours."""
    return a.Road(road=t.id, name=t.name, raids=goes, loses=loses, posted=[], standing=standing or [], turned=turned, forecast=True,
                  settings=[] if setting is None else [setting],
                  guards=[a.Guard(guard=g, name=n, on=True, costs=c if costs else None, work=w) for g, n, c, w in paid])


BOATS = k.Setting(setting="s9", name="Boats on the run", at_place=None, option="big", counts_from=None,
                  options=[k.Option(option="big", name="Barges", effect="A barge takes 3 days and carries more.", cost=[], blocked=None),
                           k.Option(option="small", name="Skiffs", effect="Skiffs go 2x as often and carry less.", cost=[], blocked=None)])


def roads(costs: bool = True) -> list[a.Road]:
    """One that nothing stands on, and one that the whole road's guards turn away."""
    open_paid = (("w1", "Guard for the food carts", [amount(6, 2)], 0), ("w2", "Iron pins for the carts", [amount(7, 5), amount(1, 3)], 0),
                 ("w4", "Guard for the wood carts", [amount(2, 12)], 0))
    line = (("w3", "Guard for the causeway's carts", [amount(2, 40)], 7200),)
    return [road(BRIDGE, a.Said(id="wood", name="the wood carts"), [amount(7, 14), amount(1, 2.5)], costs, open_paid, setting=BOATS),
            road(QUAY_ROAD, a.Said(id="fuel", name="the fuel carts"), [], costs, line,
                 [a.Said(id="escort", name="an escort"), a.Said(id="lamps", name="lamps")], a.Said(id="raid_turned", name="It would be turned away."))]


def need(row: int, t: Thing, needs: int, arrived: int, on_road: int, short_days: int | None) -> a.NeedBar:
    return a.NeedBar(row=row, name=t.name, place=t.id, needs_units=needs * Q, arrived_units=arrived * Q, on_road_units=on_road * Q,
                     short_at=None if short_days is None else NOW + short_days * DAY)


def base(**over: object) -> dict[str, object]:
    return {"places": places(), "people": people(), "stores": stores(), "screens": screens(), **over}


def one() -> dict[str, object]:
    return base(map=[sheet(0)])


def every() -> dict[str, object]:
    return base(map=[sheet(i, marks=SPOTS if i == 0 else SPOTS[i:i + 2]) for i in range(5)])


def new_ground() -> dict[str, object]:
    return base(map=[sheet(0), sheet(1, new=True, marks=SPOTS[1:3])], places=places(new=QUAY.id), screens=screens(ScreenKind.MAP))


def road_costs() -> dict[str, object]:
    return base(map=[sheet(0)], roads=roads())


def road_bare() -> dict[str, object]:
    return base(map=[sheet(0)], roads=roads(costs=False))


def rim_full() -> dict[str, object]:
    bars = [need(0, TOWN, 120, 120, 0, None), need(1, MILL, 90, 40, 30, 9), need(2, QUAY, 90, 62, 12, 4), need(3, LANE, 60, 0, 60, 2),
            need(4, YARD, 1400, 350, 0, 11), need(5, LOFT, 40, 55, 10, None)]
    return base(map=[sheet(0)], needs=bars, screens=screens(ScreenKind.NEEDS),
                rim_top=["Everything past the painted line needs paint sent out to it before the cold."],
                rim_under=["A bar counts what has got there and what is still on the way. Only what has got there is used."])


def rim_ended() -> dict[str, object]:
    return base(map=[sheet(0)], needs=[need(i, t, 90, 90, 0, None) for i, t in enumerate((MILL, QUAY, LANE))],
                rim_top=["The paint is in. The line on the hill stays where it is."])


MADE = {"map/one": one, "map/all": every, "map/new_ground": new_ground, "map/road": road_costs, "map/road_no_cost": road_bare,
        "map/rim_full": rim_full, "map/rim_ended": rim_ended}
