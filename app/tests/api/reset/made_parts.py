"""Pieces of the made-up payloads (made.py). Nothing here is from the sheets: the people, places and words are invented for the
screens to be tried on, and one id is never a name."""
from ashfall_app.api.game import around as a, picture as p, questions as qs, words as w, work as k
from ashfall_app.api.game.day import days as d
from ashfall_app.api.game.base import Amount, Motion, Price, Progress, Thing
from ashfall_app.engine.core.units import QUANTITY_SCALE as Q
from ashfall_app.game.drawn import Layer, Light
from ashfall_app.game.told import LinkTo, Voice
from ashfall_app.game.work import CardGroup, DayKind, Matters

DAY = 86_400
NOW = 200 * DAY
NAMES = ("Orla", "Bertrand", "Sunniva", "Pim", "Ghislaine", "Tobiah", "Wen", "Maximilienne", "Rufus", "Ilse")
SURNAMES = ("Attercliffe", "Featherstonehaugh", "Moss", "Vandersteen")
PEOPLE = [Thing(id=f"p{i:02}", name=f"{NAMES[i % 10]} {SURNAMES[i // 10]}") for i in range(40)]
TOWN, MILL, QUAY = Thing(id="town", name="Lower Example"), Thing(id="l1", name="The mill at Farthing Bottom"), Thing(id="l2", name="The quay")
STORES = [Thing(id=f"s{i:02}", name=x) for i, x in enumerate((
    "buttons", "red paint", "tin kettles", "sheets of hand-pressed blotting paper", "marbles", "rope", "candles", "biscuits"))]
ONE = {"s00": "button", "s02": "tin kettle", "s03": "sheet of hand-pressed blotting paper", "s04": "marble", "s06": "candle", "s07": "biscuit"}
LONG = ("The kettle has been on since before anybody was up, and the painter is still explaining why the green door has to be red. He "
        "says a green door looks shut even when it's open. She says it looked open enough to him on Tuesday, when he walked through it "
        "with both hands full of her best biscuits and said nothing about the paint at all. Somebody at the back asks whether there are "
        "any biscuits left. There aren't, and nobody will say who had the last one, though two people look at the floor.")
"""As long as the longest line a scene has (SC5, 490 characters)."""


def line(i: int | str, text: str, voice: Voice = Voice.TELLING, who: Thing | None = None, name: str | None = None, struck: bool = False,
         tap: w.TapOn | None = None, links: list[w.Link] | None = None) -> w.Line:
    return w.Line(line=f"x{i}", text=text, voice=voice, person=who.id if who else None, name=name or (who.name if who else None),
                  face=f"face_{who.id}" if who else None, struck=struck, tap=tap, links=links or [], leads=None)


def picture(drawing: str = "town", light: Light = Light.DAY, figures: int = 8) -> p.Picture:
    return p.Picture(
        drawing=drawing, shows="A yard with three sheds and a painted door", width=960, height=832, light=light,
        pieces=[p.Piece(piece=f"shed_{i}", state="whole", x=90 + 210 * i, y=300 + 60 * i, layer=Layer.STANDING,
                        loop=p.Loop(frames=8, ms=160) if i == 3 else None) for i in range(4)],
        figures=[p.Figure(person=t.id, name=t.name, sprite=f"sprite_{t.id}", pose="standing", x=100 + 22 * (i % 30), y=340 + 40 * (i // 30), face=f"face_{t.id}")
                 for i, t in enumerate(PEOPLE[:figures])],
        focus=p.Focus(x=320, y=360),
        ash=[p.Box(x0=0, y0=0, x1=960, y1=832)], ash_amount=1,
    )


def amount(store: int, items: float) -> Amount:
    return Amount(store=STORES[store].id, name=STORES[store].name, one=ONE.get(STORES[store].id), units=int(items * Q))


def price(store: int, need: float, have: float) -> Price:
    return Price(store=STORES[store].id, name=STORES[store].name, need_units=int(need * Q), have_units=int(have * Q), laid_units=0, gathering=None, one=ONE.get(STORES[store].id))


def link(to: LinkTo, thing: Thing, words: str | None = None) -> w.Link:
    return w.Link(to=to, id=thing.id, words=words or thing.name)


def store(thing: Thing, have: float, cap: int | None, sources: list[a.Source], **over: object) -> a.Store:
    """The rate is what the sources come to, and the times follow from it, so neither can be written wrong."""
    rate, units, most = sum(x.rate for x in sources), int(have * Q), None if cap is None else cap * Q
    base = {
        "store": thing.id, "name": thing.name, "at_place": None, "new": False, "cap": most, "sources": sources, "made_by": [], "split": [], "held_by": [], "wants": [], "drains": [], "rated": True, "rounded_up": False, "find": False, "wolves": None, "kept": None, "carted": 0, "rate_until": None,
        "now": Motion(since=NOW, value=units, rate=rate, limit=0 if rate < 0 else most),
        "fills_at": NOW + (most - units) // rate if most is not None and rate > 0 and units < most else None,
        "empties_at": NOW + units // -rate if rate < 0 and units > 0 else None,
    }
    return a.Store.model_validate({**base, **over})


def source(i: int | str | None, name: str, rate: int) -> a.Source:
    return a.Source(source=f"c{i:02}" if isinstance(i, int) else i, name=name, rate=rate)


def stores() -> list[a.Store]:
    return [store(
        s, 40 + i, 44 if i == 4 else 200,
        [source(i, f"Sorting, row {i + 1}", 1250 + 100 * i)] + ([source("e1", "The damp in the back shed", -750 * (i % 3))] if i % 3 else []),
        at_place=MILL if i > 5 else None, new=i == 7, made_by=[f"c{i:02}"],
        split=[a.Split(consumer="u1", name="The front shed", share=6000), a.Split(consumer="u2", name="The back shed", share=4000)] if i == 6 else [],
    ) for i, s in enumerate(STORES)]


def card(i: int, group: CardGroup | None = CardGroup.COULD_START, **over: object) -> k.Card:
    base = k.Card(
        card=f"c{i:02}", name=f"Repaint the {('green door', 'north shed', 'long fence behind the bakery', 'boat')[i % 4]} ({i + 1})",
        paragraphs=["Two coats, and a day to dry between them."], upside=None, at_place=TOWN, group=group, changes=[], matters=Matters.PRICE, stage=1,
        stages=[k.Stage(stage=1, done=False, takes=[amount(1, 6)], waits=[])], price=[price(1, 6, 9)], price_if_tapped=None,
        ready_at=None, back_at=None, out=[], least=0, most=0, if_empty=None, usual=[], settings=[], count=None, links=[], progress=None, work_a_day=None,
        work=6 * 3600, unfilled=None, nobody_on=False, all_day=False, needs_home=False, press=None, share_ask=False, tap_takes=None, rest_takes=None, steps=None, step_ends_at=None, job_order=None, in_next=0, no_room=False, laid_for=None, mixable=True, rule_takes=over.get("stages") == [], crews_job=False, theirs=None, one_tap=None, blocked=None, unmet_need=None, unmet_link=None, unmet_halves=None, goes_at=None, cannot_go=[], hurts=[], queue_as=None, cuts_in=False, may_queue=False, opens_at=None, glows=False, in_sight=False, times=None, gives=[t for n, t in enumerate(STORES) if n == i], makes=[], makes_whole=[], hour=None, round_hour=None, fill=None, bars=[],
    )
    made = k.Card.model_validate({**{f: getattr(base, f) for f in k.Card.model_fields}, **over})
    if made.ready_at is None or "progress" in over:
        return made
    whole, left = made.work * 1000, min(made.work, made.ready_at - NOW) * 1000
    return made.model_copy(update={"progress": Progress(since=NOW, done_ms=whole - left, gain_ms=1000, whole_ms=whole)})


def answer(i: int, button: str, text: str, **over: object) -> qs.Answer:
    base = {"answer": f"a{i}", "button": button, "sections": [qs.Section(heading=None, text=text)], "cost": [], "cost_work": 0, "work_name": None, "work_one": None,
            "blocked": None, "stands": False, "picks_job": False, "hours_next": False, "starts": None}
    return qs.Answer.model_validate({**base, **over})


def day(i: int, crew: bool = False, **over: object) -> d.Day:
    owner = Thing(id="player", name="You") if i == 0 else Thing(id="g1", name="The painters") if crew else PEOPLE[i]
    return d.Day.model_validate({"owner": owner.id, "name": owner.name, "stands_idle": False, "day_off": False, "kind": DayKind.CREW if crew else DayKind.PERSON, "person_ids": [], "idle": None, "person": None, "active": "m1", "own_mix": None, "running": "m1", "job": None, "job_parts": [], "line_waits": [], "job_has": None, "claims": [], "crew_has": None, "mix_has": None, "rules": [], "passed": [], "rule_on": None, "holding": [], "and_waits": [], "under_next": 0 if i == 0 else None, "may_add": [], 
                                 "full": [], **over})
