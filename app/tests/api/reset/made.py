"""The example payloads in client/fixtures/reset, one function for each file. In app/, `python -m tests.api.reset.made` writes them.
Made up from end to end (made_parts.py), but for the page's own words, which are the sheet's."""
import json
from collections.abc import Callable
from functools import partial
from pathlib import Path

from ashfall_app.api.game import answers as r, around as a, picture as p, questions as qs, words as w, work as k
from ashfall_app.api.game.day import days as d
from ashfall_app.api.game.next import rows as q
from ashfall_app.api.game.base import Motion, Thing, Wire
from ashfall_app.api.game.view import View, Word
from ashfall_app.economy.state import Me, Pick
from ashfall_app.game.actions import OrderList, Why
from ashfall_app.game.drawn import Light, Plays
from ashfall_app.game.show.own import OWN_WORDS
from ashfall_app.game.told import HomePart, LinkTo, Voice
from ashfall_app.game.work import CardChange, CardGroup, CardTap, Matters, ScreenKind
from tests.api.reset.made_party import PARTIES
from tests.api.reset import made_book as books, made_head as head, made_map as drawn, made_opening as early, made_places as at, made_talk as talk
from tests.api.reset.made_parts import (
    DAY, LONG, MILL, NOW, PEOPLE, Q, QUAY, STORES, TOWN, amount, answer, card, day, line, link, picture, price, stores,
)

OUT = Path(__file__).resolve().parents[3] / "client/fixtures/reset"
SHEETS = Path(__file__).resolve().parents[4] / "content/reset/sheets"
COMING = Path(__file__).with_name("coming_words.jsonl")
ORLA, BERTRAND, SUNNIVA, PIM = PEOPLE[:4]


def _key(row: dict[str, str]) -> str:
    return f"{row['kind']}/{row['id']}" if row["kind"] in ("heading", "wait") else row["id"]


def own_words() -> list[Word]:
    rows = [json.loads(row) for f in [SHEETS / "i-0/ui-words.jsonl", *sorted(SHEETS.glob("ui-words-*.jsonl")), COMING] for row in f.read_text(encoding="utf-8").splitlines()]
    said = {_key(row): row["text"] for row in rows}
    said |= {f"many/{row['id']}": row["plural"] for row in rows if row.get("plural")}
    said |= {f"{part}/{row['id']}": row[part] for row in rows if row.get("link_words") for part in ("link_words", "link")}
    coming = [_key(json.loads(row)) for row in COMING.read_text(encoding="utf-8").splitlines()]
    return [Word(word=i, text=said[i]) for i in dict.fromkeys([*OWN_WORDS, *coming])]


def view(**over: object) -> r.Shown:
    """An ordinary visit with nothing waiting, and `over` on top."""
    base: dict[str, object] = {
        "at": NOW, "actions": 312, "town": TOWN.name, "home": [], "scene": None, "end": None, "ended": [], "top_line": None, "stood": [], "talk": [],
        "goal": a.Goal(text="Paint the mill door before the rain comes.", leads=w.Beside(to=LinkTo.PLACE, id=MILL.id), tallies=[a.Count(have=1, of=3)]),
        "season": a.Season(season_id="dry", next_id=None, name="The dry weeks", effects=["Paint dries in half the time."], next=None, days_left=None),
        "notes": [], "questions": [], "changeable": [], "cards": [card(i) for i in range(3)], "stores": stores(),
        "skills": [a.Skill(skill="k1", name="Painting", level=4, top=10, now=Motion(since=NOW, value=40 * Q, rate=1250, limit=200 * Q),
                          level_from=30 * Q, level_to=200 * Q, brings="Level 5: work 10% faster", raised_by=[])],
        "bar": d.DayBar(claims=[], hands=None, idle=0, empty=[]), "queued": [], "queued_on": None, "queued_can": False, "queued_next": None, "away_on": None, "days": [day(0)], "mixes": [mix(3)], "spare_mixes": [], "others_jobs": [], "stop_lesson": None, "orders": [], "party_order": None, "bill": None, "camp": None, "coming": None, "felt": [], "rule_needs": [], "down": [],
        "roads": [], "needs": [], "picture": picture(), "people": people(4), "places": [place(TOWN), place(MILL)], "map": [], "rim_top": [], "rim_under": [], "sounds": [], "presses": [],
        "opened": None, "book": books.marks(books.few()), "screens": [a.Screen(screen=s, new=False) for s in (ScreenKind.WORK, ScreenKind.TOWN, ScreenKind.RULES, ScreenKind.BOOK)],
        "own_words": own_words(),
    }
    return r.Shown(kind="view", view=View.model_validate({**base, **over}))


def part(card_id: str, share: int, finished: bool = False) -> d.CardPart:
    return d.CardPart(kind="card", card=card_id, share=share, name=card(int(card_id[1:])).name, finished=finished)


def mix(parts: int, retired: d.Retired | None = None) -> d.Mix:
    return d.Mix(mix="m1", name="Weekdays, with the long fence", retired=retired, parts=[
        part(f"c{i:02}", 10_000 // parts) for i in range(parts)])


def people(count: int) -> list[p.Person]:
    kept = {1: "In bed until Thursday, with a paint tin's dent in one foot.", 2: "Out at the quay until tomorrow."}
    return [p.Person(person=t.id, name=t.name, face=f"face_{t.id}", stands_idle=False, day_off=False, no_work=False, short_jobs=[], in_group=None, can_go=[], crews_to_go=[], stays=None, bent=[], in_crew=Thing(id=f"g{i % 4}", name=f"Painters, table {i % 4 + 1}"),
                     at_place=QUAY if i == 2 else TOWN, doing=None if i % 3 == 0 else f"{t.name}: mixing red paint by the back shed", job_name=None if i % 3 == 0 else "mixing red paint by the back shed", kept=kept.get(i), card=None)
            for i, t in enumerate(PEOPLE[:count])]


def place(t: Thing, **over: object) -> p.Place:
    return p.Place.model_validate({"place": t.id, "name": t.name, "new": False, "picture": picture(t.id), "reached": None, "counts": [],
                                   "became": None, "past": [], **over})


def quiet() -> r.Shown:
    return view()


def scene_45_lines() -> r.Shown:
    lines = [line(i, f"That's {i} brushes counted, and the tin's still open.", Voice.PERSON, PEOPLE[i % 2]) for i in range(45)]
    lines[0] = line(0, "The whole street has come out to look at a door.")
    lines[1] = line(1, LONG, Voice.PERSON, ORLA)
    lines[5] = line(5, "There's a tin on the step with no lid on it.", tap=w.TapOn(name="The open tin", x=300, y=360))
    lines[6] = line(6, "Paint it blue.", struck=True)
    lines[7] = line(7, "We counted the brushes twice today.", Voice.JOURNAL)
    lines[8] = line(8, "You can call me Pim.", Voice.PERSON, PIM, name="The man with the ladder")
    lines[9] = line(9, "Everyone does, once I'm down.", Voice.PERSON, PIM)
    return view(scene=w.Scene(scene_id="b1", at=NOW, more=False, lines=lines, picture=picture("street", Light.DUSK, 4), moved=[amount(1, -4), amount(0, 12)]))


def scene_taps() -> r.Shown:
    """Four things to tap, two of them one after the other, with all three voices between."""
    spots = [("The open tin", 140, 380), ("The brush on the wall", 300, 360), ("The painted door", 620, 470), ("The ladder", 900, 520)]
    tin, brush, door, ladder = (w.TapOn(name=n, x=x, y=y) for n, x, y in spots)
    lines = [
        line(1, "Somebody has left everything out."), line(2, "Mind the tin.", Voice.PERSON, ORLA, tap=tin),
        line(3, "The brush has gone hard.", tap=brush), line(4, "It was soft on Tuesday.", Voice.PERSON, BERTRAND),
        line(5, "The brush was soft on Tuesday.", Voice.JOURNAL, struck=True), line(6, "The brush was never soft.", Voice.JOURNAL),
        line(7, "The door is still wet.", tap=door), line(8, "Then hold the ladder, would you?", Voice.PERSON, PIM, tap=ladder),
        line(9, "It holds.")]
    return view(scene=w.Scene(scene_id="b4", at=NOW, more=False, lines=lines, picture=picture("street", Light.DAY, 3), moved=[amount(0, 1)]))


def scene_light(light: Light) -> r.Shown:
    return view(picture=picture(light=light),
                scene=w.Scene(scene_id="b2", at=NOW, more=False, lines=[line(1, "The door's still wet.")], picture=picture("street", light, 3), moved=[]))


def questions(have: float = 40, soon: bool = False) -> r.Shown:
    """`q1` has a fourth answer that isn't on screen, and the payload says nothing of it. `have` is what there is towards its first."""
    short = k.Block(reason=None, short=[amount(1, 7)], unmet=[], halves=[], waits_for=[], unfelt=None)
    greyed = k.Block(reason="Not while the ladder's at the quay.", short=[], unmet=[], halves=[], waits_for=[], unfelt=None)
    rows = [("Who holds the brush", "You do."), ("What it costs you", LONG), ("What it costs the town", "The kettle, most mornings.")]
    asked = [
        ("q1", [answer(1, "Red", "Two coats.", cost=[price(0, 4, have)],
                       blocked=k.Block(reason=None, short=[amount(0, 4 - have)], unmet=[], halves=[], waits_for=[], unfelt=None) if have < 4 else None), answer(2, "Green", "As it was.", cost=[price(1, 16, 9)], blocked=short),
                answer(3, "Ask at the quay", "They have a man for it.", blocked=greyed, cost_work=6 * 3600, work_name="hours of work", work_one="hour of work")], None, False),
        ("q2", [answer(i, f"Plan {i}", "x", sections=[qs.Section(heading=h, text=t) for h, t in rows]) for i in (4, 5, 6)],
         "The mill can't open until this is settled.", False),
        ("q3", [answer(7, "Yes", "She can have the biscuits.", stands=True), answer(8, "No", "They're for the painters.")], None, True)]
    return view(
        questions=[qs.Question(question=q, asks=[PEOPLE[i]], place=TOWN.id, paragraphs=["What colour, then?", LONG] if i else ["What colour?"],
                              answers=given, told="Somebody will remember what you say.", asked_days=3 - i, new=i == 2,
                              again=again, holds=holds, soon=soon and i == 0, links=[link(LinkTo.PLACE, MILL, "the mill")] if i else [])
                   for i, (q, given, holds, again) in enumerate(asked)],
        changeable=[qs.Changeable(question="q4", place=MILL.id, beside=w.Beside(to=to, id=on), asks=[], paragraphs=["Who keeps the key to the paint shed?"],
                                 answers=[answer(9, "Orla", "She has it now.", stands=True),
                                          answer(10, "Nobody", "Leave it on the hook.", cost=[price(0, 2, 40)])],
                                 told="She'll notice.", row_line="The paint shed key",
                                 in_full=["Who keeps the key to the paint shed?"]) for to, on in ((LinkTo.PLACE, MILL.id), (LinkTo.PERSON, ORLA.id))])


def without(q: str) -> View:
    """The save after `q` closed by itself."""
    view = questions().view
    return view.model_copy(update={"questions": [x for x in view.questions if x.question != q]})


def three_ask() -> r.Shown:
    """The newest question is three people's."""
    view = questions().view
    newest = view.questions[-1].model_copy(update={"asks": [ORLA, BERTRAND, PIM]})
    return r.Shown(kind="view", view=view.model_copy(update={"questions": [*view.questions[:-1], newest]}))


def unmet_asks() -> r.Shown:
    """The newest question hasn't been opened, and whoever asks it isn't met."""
    view = questions().view
    return r.Shown(kind="view", view=view.model_copy(update={"questions": [*view.questions[:-1], view.questions[-1].model_copy(update={"asks": []})]}))


def answered(q: str, **over: object) -> r.Shown:
    """The save after `q` was answered."""
    left = questions().view
    return view(actions=313, questions=[x for x in left.questions if x.question != q], changeable=left.changeable, **over)


def party(known: bool = True) -> k.Party:
    def odds(good: int) -> k.Odds:
        rows = [("o1", "The door is red", good), ("o2", "The door is pink", 99 - good), ("o3", "The ladder goes", 1)]
        return k.Odds(known=known, chances=[k.Chance(outcome=o, name=n, percent=x) for o, n, x in rows] if known else [])

    rows = people(10)
    return k.Party(
        card="c20", going=[ORLA, PIM], along=[], unnamed=0, odds=odds(62), blocked=None, cannot_go=[], trip=2 * DAY, cold=[PIM.id], coats=[ORLA.id],
        others=[k.Candidate(person=t.person, name=t.name, kept=t.kept, odds=None if t.kept else odds(64 + i))
                for i, t in enumerate(rows) if t.person not in (ORLA.id, PIM.id)], food_units=12 * Q, fuel=[amount(6, 3)], hurts=[], bars=[])


def thirty_cards() -> r.Shown:
    options = [k.Option(option="slow", name="Slowly", effect="Uses half the paint, and takes a day more.", cost=[], blocked=None),
               k.Option(option="fast", name="Fast", effect="Done by tonight.", cost=[], blocked=None)]
    setting = [k.Setting(setting=f"v{i}", name="How to paint", at_place=t, option="slow", options=options, counts_from="From the next coat.")
               for i, t in enumerate((MILL, QUAY))]
    stages = [k.Stage(stage=i, done=i < 3, takes=[amount(1, 6), amount(5, 2)],
                      waits=["Four painters, and there are three.", "A dry day."] if i == 3 else []) for i in range(1, 6)]
    cards = [card(i) for i in range(30)]
    cards[0] = card(0, CardGroup.CHANGED, changes=[CardChange.FIRST_SHOWN], paragraphs=[LONG])
    cards[1] = card(1, CardGroup.CHANGED, changes=[CardChange.NEW_STAGE, CardChange.NEED_MET, CardChange.PRICE], stage=3, stages=stages,
                    matters=Matters.SHORT, price=[price(1, 6, 2), price(5, 2, 2)])
    for i in range(2, 9):
        cards[i] = card(i, CardGroup.UNDER_WAY, matters=Matters.TIME_LEFT, ready_at=NOW + i * 5000)
    cards[8] = card(8, CardGroup.UNDER_WAY, matters=Matters.TIME_LEFT, nobody_on=True)
    cards[9] = card(9, CardGroup.UNDER_WAY, matters=Matters.TIME_LEFT, back_at=NOW + DAY, out=[SUNNIVA], least=1, most=2)
    cards[5] = card(5, CardGroup.UNDER_WAY, stages=[], price=[], matters=Matters.NOTHING, one_tap=CardTap.STOP, out=[ORLA, PIM], least=1, most=2)
    cards[4] = card(4, CardGroup.UNDER_WAY, stages=[], matters=Matters.NOTHING)
    for i in range(10, 14):
        cards[i] = card(i, one_tap=CardTap.START)
    cards[14] = card(14, at_place=MILL, matters=Matters.SHORT, price=[price(3, 12, 0), price(1, 6, 9)])
    cards[15] = card(15, price=[], one_tap=CardTap.START)
    cards[20] = card(20, least=1, most=3, if_empty=party(), price_if_tapped=[amount(1, 9)], links=[link(LinkTo.PLACE, MILL)])
    cards[28] = card(28, None, at_place=MILL, stages=[], price=[], matters=Matters.COUNT, count="14 doors painted")
    cards[29] = card(29, None, at_place=MILL, stages=[], price=[], matters=Matters.NOTHING, settings=setting)
    return view(cards=cards, places=[place(TOWN), place(MILL)],
                days=[day(0, full=[d.Waste(card="c04", store="s04", name="marbles", one="marble", wasted=1600)])])


def one_new_card() -> r.Shown:
    """The same visit with everything looked at but one card, which the server lists last."""
    rest = [c.model_copy(update={"changes": [], "group": CardGroup.COULD_START if c.group is CardGroup.CHANGED else c.group})
            for c in thirty_cards().view.cards]
    return view(cards=[*rest, card(30, CardGroup.CHANGED, changes=[CardChange.FIRST_SHOWN], at_place=QUAY, one_tap=CardTap.START)],
                places=[place(TOWN), place(MILL)])


def largest_mix() -> r.Shown:
    big = mix(24)
    nested = d.Mix(mix="m2", name="Sundays", retired=d.Retired(id="c31", name="Repaint the weathercock", heir=Thing(id="c32", name="Gild the weathercock")),
                   parts=[d.MixPart(kind="mix", mix="m1", share=5000), part("c31", 2500, True)])
    rules = [d.MixRule(kind="mix", when=d.OnStore(kind="store", store="s01", over=False, comes_on=d.AmountMark(kind="units", units=2000), lets_go=d.AmountMark(kind="units", units=4000), name=STORES[1].name), mix="m2"),
             d.MixRule(kind="mix", when=d.SeasonIs(kind="season", season_id="wet", name="The long wet"), mix="m1"), d.MixRule(kind="mix", when=d.Otherwise(kind="otherwise"), mix="m1"),
             d.TapRule(kind="tap", when=d.OnStore(kind="store", store="s01", over=False, comes_on=d.ShareMark(kind="share", share=2500), lets_go=d.ShareMark(kind="share", share=7500), name=STORES[1].name), card="c01", name=card(1).name)]
    queued = [q.TapRow(kind="tap", card="c01", name=card(1).name, times=2, before_rules=False, after_job=None, answered=False, lacks=[price(1, 6, 24)], ready=False, all_day=False, left_s=None, starts_at=None, back_at=None, kept_stores=[], held=None), q.RunRow(kind="run", card="c02", name=card(2).name, done_work=3600, left_s=18000, kept_stores=[], held=None, work=7200, times=3, before_rules=False, after_job=None, lacks=[]),
              q.MixRow(kind="mix", mix="m2", name="Sundays", until=q.StoreReached(kind="store", store="s01", name=STORES[1].name, level_units=40 * Q), cant_start=False, job=None, lacks=[], held=None)]
    waste = d.Waste(card="c04", store="s04", name="marbles", one="marble", wasted=1600)
    claims = [("e2", "The first coat on the mill", 5000, False), ("e3", "What you promised the bakery", 4000, False),
              ("e4", "Carrying the ladder home", 2500, True)]
    return view(
        cards=[card(i, queue_as={1: "tap", 2: "run", 3: "tap", 4: "tap"}.get(i), may_queue=i in (3, 4), opens_at=NOW + 5400 if i == 3 else None) for i in range(24)], mixes=[big, nested], spare_mixes=[], queued=queued, queued_on=1, queued_can=True,
        bar=d.DayBar(claims=[d.Claim(source=s, name=n, share=x, fails=f, ends=False) for s, n, x, f in claims], hands=d.Hands(free=3, jobs=5), idle=0, empty=[]),
        days=[day(0, rules=rules, rule_on=0, running="m2", full=[waste]), day(1), day(2), day(9, crew=True)])


def small_mix(share: int = 5000) -> r.Shown:
    """Three cards with room left, one of them with a full store, and a second mix that has a retired card."""
    parts: list[d.Part] = [part("c00", share), part("c01", 2000),
             part("c04", 1000)]
    old = d.Mix(mix="m2", name="Sundays", retired=d.Retired(id="c31", name="Repaint the weathercock", heir=Thing(id="c32", name="Gild the weathercock")),
                parts=[part("c02", 5000), part("c31", 2500, True)])
    return view(
        cards=[card(i) for i in range(6)], spare_mixes=[], mixes=[d.Mix(mix="m1", name="Weekdays", retired=None, parts=parts), old],
        days=[day(0, full=[d.Waste(card="c04", store="s04", name="marbles", one="marble", wasted=1600)]), day(1, active="m2", running=None)])


def preview(bar: d.DayBar, wasted: int) -> r.Preview:
    waste = d.Waste(card="c04", store="s04", name="marbles", one="marble", wasted=wasted)
    return r.Preview(kind="preview", until_at=NOW + 14 * DAY, bar=bar, rows_full=[r.RowFull(owner=day(0).owner, full=[waste])], stores_after=[
        r.StoreAfter(store=s.store, rate=s.now.rate + 150, fills_at=None if s.fills_at is None else s.fills_at - 900, empties_at=s.empties_at)
        for s in stores() if s.now], whole=True, mix_names=[r.MixName(mix="m1", name="Weekdays")], landings=[a.Landing(card="c01", name=card(1).name, lands_at=NOW + 2 * DAY, short_of=STORES[1])], goals=mix_goals(), skill_levels=skill_lines())


def skill_lines() -> list[r.SkillAhead]:
    """One that the edit leaves as it is, one brought nearer and one stopped."""
    return [r.SkillAhead(skill="k2", name="Sweeping", level=3, now_at=NOW + 4 * DAY, then_at=NOW + 4 * DAY),
            r.SkillAhead(skill="k1", name="Painting", level=5, now_at=NOW + 3 * DAY, then_at=NOW + 2 * DAY),
            r.SkillAhead(skill="k3", name="Mending", level=2, now_at=NOW + 6 * DAY, then_at=None)]


def mix_goals() -> list[q.MixGoal]:
    paint, tins = STORES[1], STORES[3]
    return [q.MixGoal(until=q.StoreReached(kind="store", store=paint.id, name=paint.name, level_units=60 * 3_600_000), lands_at=NOW + 5 * 3600 + 600),
            *(q.MixGoal(until=q.ShareReached(kind="share", store=s.id, name=s.name, share=bp), lands_at=NOW + bp * n)
              for s, n in ((paint, 6), (tins, 9)) for bp in (2500, 5000, 7500, 10_000)),
            q.MixGoal(until=q.SkillReached(kind="skill", skill="k1", name="Painting", level=5), lands_at=NOW + 2 * DAY)]


def home_after_60_days() -> r.Shown:
    return view(
        home=[talk.home(HomePart.OPENER, 1, "The gate's been painted. So has the gatekeeper's dog, a little."),
              talk.home(HomePart.FINISHED, 2, "They finished the long fence while you were out."),
              talk.home(HomePart.WAITING, 3, "Orla has something to ask you.", [link(LinkTo.QUESTION, Thing(id="q3", name="q"), "something to ask you")]),
              talk.home(HomePart.LOST, 4, "The damp got into twelve sheets of blotting paper.")],
        scene=w.Scene(scene_id="b3", at=NOW, more=False, lines=[line(5, LONG, Voice.PERSON, BERTRAND)], picture=picture("gate", Light.MORNING, 3), moved=[]),
        questions=questions().view.questions[2:], ended=[
            w.Ended(card="c21", replaced=False, at=86000, unheard=False, left_undone=False, gained=[], name="Hang the shutters", result=Thing(id="o2", name="One shutter short"), hurts=[
                w.Hurt(person=BERTRAND.id, name=BERTRAND.name, bed_until=NOW + 2 * DAY, work_until=NOW + 5 * DAY)],
                lines=[line(6, "It held until he let go of it.", Voice.PERSON, BERTRAND)]),
            w.Ended(card="c22", replaced=False, at=86000, unheard=False, left_undone=False, gained=[], name="Wash the brushes", result=None, lines=[line(7, "They're clean.")], hurts=[])])


def places() -> r.Shown:
    lane = Thing(id="l3", name="Cooper's Lane")
    marks = [p.MapMark(place=t.id, name=t.name, x=200 + 90 * i, y=300) for i, t in enumerate((TOWN, MILL, QUAY, lane))]
    guards = [a.Guard(guard="w1", name="A lamp on the bridge", on=True, costs=[amount(6, 2)], work=0),
              a.Guard(guard="w2", name="A dog", on=False, costs=[amount(7, 5)], work=0)]
    loses = [amount(7, 14)]
    kinds = (ScreenKind.MAP, ScreenKind.ROADS, ScreenKind.NEEDS, ScreenKind.BILL, ScreenKind.ORDERS)
    return view(
        places=[place(TOWN), place(MILL, new=True, reached="The bridge road, by cart.", counts=["3 nights of candles left"]), place(QUAY),
                place(lane, picture=None, became="Finished. Every door on it is red.")],
        map=[p.MapSheet(sheet="n1", title="The near side", new=False, picture=picture("map_near"), marks=marks[:2], names=[], lamps=[], rim=[], dunes=False),
             p.MapSheet(sheet="n2", title="Over the bridge", new=True, picture=picture("map_far"), marks=marks[2:], names=[], lamps=[], rim=[], dunes=False)],
        roads=[a.Road(road="r1", name="The bridge road", raids=a.Said(id=MILL.id, name=MILL.name), loses=loses, guards=guards, standing=[a.Said(id="s1", name="A lamp")], turned=a.Said(id="s2", name=None), posted=[], forecast=True, settings=[]),
               a.Road(road="r2", name="The quay road", raids=None, loses=[], guards=[a.Guard(guard="w3", name="A gate", on=True, costs=None, work=0)], standing=[], turned=None, posted=[], forecast=True, settings=[])],
        needs=[a.NeedBar(row=i, name=t.name, place=t.id, needs_units=90 * Q, arrived_units=(40 + 9 * i) * Q, on_road_units=12 * Q,
                         short_at=None if i else NOW + 4 * DAY) for i, t in enumerate((MILL, QUAY, lane))],
        season=a.Season(season_id="dry", next_id="rain", name="The dry weeks", effects=["Paint dries in half the time."], next="Rain, by the look of the hill.", days_left=6),
        bill=a.BillCard(due_at=NOW + 6 * DAY, rows=[a.Bill(line="z1", name="Whitewash", costs=[amount(1, 20)], work=0, unpaid=False),
                                                    a.Bill(line="z2", name="Sweeping", costs=[], work=9 * 3600, unpaid=True)]),
        orders=[d.OrderRows(which=OrderList.CARTS, things=[MILL, QUAY]),
                d.OrderRows(which=OrderList.BILL, things=[Thing(id="z1", name="Whitewash"), Thing(id="z2", name="Sweeping")])],
        party_order=d.PartyChoice(who=Pick.RESTED, twice=True, me=Me.DARK), screens=[a.Screen(screen=s, new=s is ScreenKind.NEEDS) for s in kinds],
        cards=[card(1, None, at_place=MILL, stages=[], count="14 doors painted", matters=Matters.COUNT)])


def forty_people() -> r.Shown:
    sounds: list[tuple[str, Plays, list[str], str | None, str | None]] = [
        ("y1", Plays.BED, ["wind"], None, None), ("y2", Plays.BED, ["kettle"], MILL.id, None), ("y3", Plays.MUSIC, ["tune_a", "tune_b"], None, None),
        ("y4", Plays.ONCE, ["bell"], None, "A bell, three times."), ("y5", Plays.SILENCE, [], QUAY.id, None)]
    return view(
        people=people(40), picture=picture(figures=40), talk=[talk.talked(1, "Has anyone seen my good brush?", Voice.PERSON, PIM),
                                                              talk.talked(2, "It's in the soup.", Voice.PERSON, SUNNIVA)],
        notes=[w.Note(line="x90", text="Each coat takes a day to dry.", beside=w.Beside(to=LinkTo.CARD, id="c01"), links=[], leads=None),
               w.Note(line="x91", text=LONG, beside=None, links=[], leads=None),
               w.Note(line="x92", text="The mill has its own page.", beside=None, links=[link(LinkTo.PLACE, MILL, "The mill")], leads=None)],
        sounds=[p.Sound(sound=s, plays=how, recordings=files, place=at, keeps=["y1"] if how is Plays.SILENCE else [], caption=c, placed=None)
                for s, how, files, at, c in sounds])


def close_end() -> r.Shown:
    return view(end=w.End(lines=[line(1, "Every door on the street is red."), line(2, "Thank you for the paint.")], button="Go on", title=None, edge=None),
                season=a.Season(season_id="evening", next_id=None, name="The long evening", effects=["Nothing dries, and nothing needs to."], next=None, days_left=None))


def edge_end() -> r.Shown:
    return view(end=w.End(lines=[line(1, "The next street isn't painted yet."), line(2, "Paint on, and come back for it.")], button="Paint on",
                          title="As far as the paint goes", edge="s2"))


def catching_up(days: int = 20) -> r.CatchingUp:
    return r.CatchingUp(kind="catching_up", town=TOWN.name, picture=picture(), reached_at=NOW - days * DAY, until_at=NOW,
                        own_words=[x for x in own_words() if x.word == "catching_up"])


def thirty_and_asks() -> dict[str, object]:
    """Everything the home screen can hold at once: thirty cards and three questions."""
    full = thirty_cards().view
    return {"cards": full.cards, "places": full.places, "days": full.days, "questions": questions().view.questions,
            "people": people(40)}


def refused(why: Why, block: k.Block | None = None, kept: list[k.Kept] | None = None, now: View | None = None) -> r.Refused:
    return r.Refused(kind="refused", why=why, blocked=block, cannot_go=kept or [], view=now)


MADE: dict[str, Callable[[], Wire]] = {
    "quiet": quiet, "scene_45_lines": scene_45_lines, "scene_taps": scene_taps,
    "questions": questions, "thirty_cards": thirty_cards, "one_new_card": one_new_card, "largest_mix": largest_mix,
    "home_after_60_days": home_after_60_days, "places": places, "forty_people": forty_people, "close_end": close_end,
    "edge_end": edge_end,
    "scene_night": lambda: scene_light(Light.NIGHT), "scene_morning": lambda: scene_light(Light.MORNING),
    "scene_day": lambda: scene_light(Light.DAY), "catching_up": catching_up, "preview": lambda: preview(largest_mix().view.bar, 1600), "mixes/small_after": lambda: preview(small_mix().view.bar, 900),
    "mixes/small": small_mix, "mixes/small_changed": lambda: small_mix(4000),
    "party": lambda: r.PartyShown(kind="party", party=party()), "party_unknown_odds": lambda: r.PartyShown(kind="party", party=party(False)),
    "asked/soon": lambda: questions(soon=True), "asked/answered": lambda: answered("q1"),
    "asked/reply": lambda: answered("q1", scene=w.Scene(scene_id="b5", at=NOW, more=False, picture=picture("street", Light.DAY, 3), moved=[], lines=[
        line(1, "Red, then. I'll want the big brush.", Voice.PERSON, ORLA)])),
    "asked/moved": lambda: refused(Why.STALE, now=questions(have=2.96).view),
    "asked/gone": lambda: refused(Why.GONE, now=without("q1")), "asked/three": three_ask, "asked/unmet": unmet_asks,
    "talk/hard": lambda: view(**{**thirty_and_asks(), **talk.hard()}), "talk/quiet": lambda: view(**talk.quiet_day()),
    "talk/raid": lambda: view(**talk.raid()), "talk/reply": lambda: answered("q1", **talk.reply()),
    "talk/hushed": lambda: view(home=talk.hushed()), "home/short": lambda: view(home=talk.home_short(), questions=questions().view.questions[2:]),
    "home/hard": lambda: view(**{**thirty_and_asks(), "home": talk.home_hard(), "scene": home_after_60_days().view.scene}),
    "catching/half": lambda: catching_up(8),
    "book/visit": lambda: view(**books.visit(), questions=questions().view.questions), "book/visit_words": lambda: books.shown(books.few()),
    "book/read": lambda: view(book=books.all_read(), screens=[a.Screen(screen=s, new=False) for s in (ScreenKind.WORK, ScreenKind.TOWN, ScreenKind.BOOK)]),
    "book/full": lambda: view(**books.full_view(), people=people(40), questions=questions().view.questions),
    "book/full_words": lambda: books.shown(books.full()), "book/day": books.day,
    "head/hard": lambda: view(**head.hard()), "head/last_day": lambda: view(**head.last_day()),
    "head/ends": lambda: view(**head.ends()), "head/bare": lambda: view(**head.bare()),
    "place/hard": lambda: view(**at.hard()), "place/early": lambda: view(**at.early()),
    "refused/stale": lambda: refused(Why.STALE, now=quiet().view),
    "first_day": lambda: view(**early.first_day()),
    **{f"head/{make.__name__}": lambda make=make: view(**make()) for make in (early.camp_held, early.camp_last, early.camp_unnamed, early.camp_reached, early.one_cause)},
    "refused/short": lambda: refused(Why.SHORT, k.Block(reason=None, short=[amount(1, 7), amount(5, 2)], unmet=[], halves=[], waits_for=[], unfelt=None)),
    "refused/left_out": lambda: refused(Why.LEFT_OUT, kept=[k.Kept(person=BERTRAND.id, name=BERTRAND.name, because="In bed until Thursday.")]),
    **{name: partial(view, **over) for name, over in PARTIES.items()},
    **{name: lambda make=make: view(**make()) for name, make in drawn.MADE.items()},
}


def off(stores: list[a.Store]) -> list[str]:
    """The stores whose sources don't add up to the rate."""
    return [s.name for s in stores if sum(x.rate for x in s.sources) != (s.now.rate if s.now else 0)]


def text(name: str) -> str:
    made = MADE[name]()
    shown = getattr(made, "view", None)
    if isinstance(shown, View) and off(shown.stores):
        raise ValueError(f"{name}: what changes {off(shown.stores)} doesn't add up to the rate")
    return json.dumps(made.model_dump(mode="json"), indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    for made in MADE:
        (OUT / made).parent.mkdir(exist_ok=True)
        (OUT / f"{made}.json").write_text(text(made), encoding="utf-8")
