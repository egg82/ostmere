"""The view as the wire sends it. Pure: the same view gives the same payload."""
from collections.abc import Iterable

from ...economy.steps import Landing
from ...game.actions import OrderList
from ...game.screen import EATING, View
from ...game.told import FeltOutView, FeltView, SeasonView
from ...game.work import REST, TURNED_AWAY, Named
from . import around, questions, view, words
from .day import days
from .answers import BookShown
from .convert_days import bar, bill, day, mix, row, tap_rule
from .convert_drawn import people, picture, places, press, sheet, sound
from .convert_work import answers, card, priced, setting
from .convert_words import beside, book_marks, chapter, end, ended, home_line, line, link, note, revision, scene, talk_line
from .names import Names
from .picture import Down


def wire_view(v: View) -> view.View:
    """Everything of `v` that the page draws. `screen` isn't read: every record in it has a typed field."""
    n = Names(v)
    queued = [row(n, r) for r in v.queue.rows]
    return view.View(
        at=v.at, actions=v.actions, town=v.town, goal=None if v.goal is None else around.Goal(text=v.goal, leads=beside(v.goal_links[0]) if v.goal_links else None,
                                                           tallies=[around.Count(have=h, of=n) for h, n in v.goal_counts]),
        season=_season(v.season) if v.season else None, home=[home_line(s) for s in v.home],
        scene=scene(n, v.scene) if v.scene else None,
        end=end(v.end) if v.end else None, ended=[ended(n, e) for e in v.ended], top_line=line(v.top_line) if v.top_line else None, stood=[line(s) for s in v.stood], talk=[talk_line(s) for s in v.talk],
        notes=[note(x) for x in v.notes], questions=_questions(n, v), changeable=_changeable(n, v),
        cards=[card(n, c) for c in v.cards], others_jobs=list(v.others_jobs), stores=[_store(n, v, i) for i, s in enumerate(v.stores) if not s.camp], skills=_skills(n, v),
        queued=queued, queued_on=v.queue.on, queued_can=v.queue.can, queued_next=None if v.queue.next is None else queued[v.queue.next].name, queued_before=None if v.queue.before is None else queued[v.queue.before].name, bar=bar(n, v.day), days=[day(n, d) for d in v.days], mixes=[mix(n, m, v.greyed_mixes.get(m.id), v.finished_parts) for m in v.mixes], spare_mixes=sorted(v.spare_mixes), stop_lesson=v.stop_lesson, away_on=v.away_on,
        orders=_orders(n, v), party_order=_party_order(v), bill=bill(n, v.bill) if v.bill else None,
        roads=_roads(n, v), needs=_needs(v), camp=_camp(n, v), coming=None if v.coming is None else around.Coming(at=v.coming.at, later=v.coming.later), felt=[_felt(n, f) for f in v.felt],
        rule_needs=[days.RuleNeed(need=x.state, name=x.name, met_by=n.things(Named.CARD, x.cards)) for x in v.rule_needs],
        picture=None if v.picture is None else picture(n, v.picture), people=people(n, v.people), down=[Down(person=x.person, bed_until=x.bed_until) for x in v.down], places=places(n, v.places),
        map=[sheet(n, s) for s in v.map], rim_top=list(v.rim_top), rim_under=list(v.rim_under), book=book_marks(v.book), sounds=[sound(s) for s in v.sounds], presses=[press(p) for p in v.presses],
        screens=[around.Screen(screen=s.screen, new=s.new) for s in v.screens],
        opened=None if v.opened is None else around.Opened(open_parts=list(v.opened.parts), open_skills=list(v.opened.skills)),
        own_words=[view.Word(word=k, text=t) for k, t in v.words.items()],
    )


def _felt(n: Names, f: FeltView) -> around.Felt:
    return around.Felt(need=f.state, name=f.name, costs_now=f.cost, tone=f.tone, need_out=f.need_out, brought=_felt_out(f.brought), ends_at=f.ends_at,
                       ends_holding=priced(n, [f.ends_holding])[0] if f.ends_holding else None,
                       helps=list(f.helps), waiting=list(f.waiting), new_rule=None if f.new_rule is None else tap_rule(n, f.new_rule),
                       for_mix=None if f.for_mix is None else around.FeltMix(owner=f.for_mix.owner, waiting=list(f.for_mix.waiting), new_rule=tap_rule(n, f.for_mix.new_rule)))


def _felt_out(line: FeltOutView | None) -> around.FeltOut | None:
    return None if line is None else around.FeltOut(text=line.text, leads=beside(line.leads))


def _camp(n: Names, v: View) -> around.Camp | None:
    c = v.camp
    return None if c is None else around.Camp(title=c.title, now=n.motion(c.now), level_from=c.since, level_to=c.to, next=c.next, held_at=c.held_at, held_says=c.waits)


def wire_book(v: View) -> BookShown:
    """The Book's own words, asked for when it is opened."""
    chapters = [chapter(p) for p in v.book]
    return BookShown(kind="book", revision=revision(chapters), chapters=chapters)


def _season(s: SeasonView) -> around.Season:
    return around.Season(season_id=s.season_id, next_id=s.next_id, name=s.name, effects=list(s.changes), next=s.next, days_left=s.days_left)


def landings(n: Names, rows: Iterable[Landing]) -> list[around.Landing]:
    return [around.Landing(card=x.card, name=n(Named.CARD, x.card), lands_at=x.at,
                           short_of=None if x.short_of is None else n.thing(Named.STORE, x.short_of)) for x in rows]


def _questions(n: Names, v: View) -> list[questions.Question]:
    asked = sorted((q for q in v.questions if not q.change), key=lambda q: -q.asked_days)
    return [questions.Question(
        question=q.question, asks=n.things(Named.PERSON, q.asks), place=q.place, paragraphs=list(q.lines), answers=answers(n, q),
        told=q.told, asked_days=q.asked_days, new=q.new, again=q.again, holds=q.holds,
        soon=q.soon and not q.again and q.holds is None, links=[link(k) for k in q.links],
    ) for q in asked]


def _changeable(n: Names, v: View) -> list[questions.Changeable]:
    out: list[questions.Changeable] = []
    for q in v.questions:
        if not q.change:
            continue
        out.append(questions.Changeable(question=q.question, place=q.place, beside=words.Beside(to=q.beside.to, id=q.beside.id),
                                   asks=n.things(Named.PERSON, q.asks), paragraphs=list(q.lines), answers=answers(n, q), told=q.told, row_line=q.row_line or "", in_full=list(q.in_full)))
    return out


def _store(n: Names, v: View, i: int) -> around.Store:
    s = v.stores[i]
    return around.Store(
        store=s.store, name=n(Named.STORE, s.store), at_place=None if s.place is None else n.thing(Named.PLACE, s.place),
        new=s.new, now=None if s.now is None else n.motion(s.now), cap=s.cap, fills_at=s.fills_at, empties_at=s.empties_at, rate_until=s.rate_until,
        sources=[around.Source(source=k, name=n(Named.SOURCE, REST if k is None else k), rate=r) for k, r in s.sources], made_by=list(s.made_by),
        wants=[around.Source(source=k, name=n(Named.SOURCE, REST if k is None else k), rate=r) for k, r in s.wants],
        split=[around.Split(consumer=k, name=n(Named.CONSUMER, k), share=bp) for k, bp in s.split], rated=s.rated, rounded_up=s.rounded_up, find=s.find,
        drains=[around.Drain(id=x.id, name=None if x.id == EATING else n(Named.SOURCE, REST if x.row is None else x.row), gets_none=x.out, rate=x.rate, movable=x.movable, source=x.row) for x in s.drains],
        wolves=s.raid, kept=s.kept, carted=s.carted,
        held_by=[around.HeldUnits(card=card, name=n(Named.CARD, card), units=units) for card, units in s.held],
    )


def _skills(n: Names, v: View) -> list[around.Skill]:
    return [around.Skill(skill=s.skill, name=n(Named.SKILL, s.skill), level=s.level, top=s.top, now=n.motion(s.now),
                         level_from=s.level_from, level_to=s.level_to, brings=s.brings, raised_by=list(s.raised_by))
            for s in v.skills]


def _orders(n: Names, v: View) -> list[days.OrderRows]:
    o = v.orders
    lists = ((OrderList.CHAIN, Named.CHAIN, o.chain), (OrderList.CARTS, Named.PLACE, o.carts), (OrderList.BILL, Named.BILL, o.bill))
    return [days.OrderRows(which=which, things=n.things(kind, ids)) for which, kind, ids in lists if ids]


def _party_order(v: View) -> days.PartyChoice | None:
    p = v.orders.party
    return None if p is None else days.PartyChoice(who=p.who, twice=p.twice, me=p.me)


def _roads(n: Names, v: View) -> list[around.Road]:
    return [around.Road(
        road=r.road, name=n(Named.PLACE, r.road), raids=None if r.place is None else _said(n, Named.RAID_WHERE, r.place),
        loses=n.amounts(r.loses), standing=[_said(n, Named.RAID_GUARD, g) for g in r.guards],
        turned=_said(n, Named.RAID_STATE, TURNED_AWAY) if r.turned else None,
        guards=[around.Guard(guard=g.guard, name=n(Named.GUARD, g.guard), on=g.on,
                             costs=None if g.cost is None else n.amounts(g.cost), work=g.hours) for g in r.guard_rows],
        posted=list(r.words), forecast=r.forecast, settings=[] if r.setting is None else [setting(n, r.setting)],
    ) for r in v.raids]


def _said(n: Names, kind: Named, id: str) -> around.Said:
    return around.Said(id=id, name=n.maybe(kind, id))


def _needs(v: View) -> list[around.NeedBar]:
    return [around.NeedBar(row=i, name=x.name, place=x.place, needs_units=x.needs, arrived_units=x.arrived, on_road_units=x.on_road,
                           short_at=x.short_at) for i, x in enumerate(v.needs)]
