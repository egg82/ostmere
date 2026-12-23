"""Mixes, rules, claims and the bill, from the view to the wire."""
from ...engine.core.ids import CardId
from ...engine.mixes.mixes import CardShare, Mix
from ...engine.orders.orders import AtLeast, AtMost, CardCount, Condition, SkillLevel, StoreValue
from ...game.screen import BillView, DayBar
from ...game.work import DayView, MixRule, Named
from . import around, days
from .names import Names


def bar(n: Names, d: DayBar) -> days.DayBar:
    return days.DayBar(
        claims=[days.Claim(source=c.source, name=n(Named.SOURCE, c.source), share=c.share_bp, fails=c.fails) for c in d.claims],
        hands=None if d.hands is None else days.Hands(free=d.hands[0], jobs=d.hands[1]),
    )


def mix(n: Names, m: Mix, retired: CardId | None) -> days.Mix:
    return days.Mix(
        mix=m.id, name=n(Named.MIX, m.id), retired=None if retired is None else n.thing(Named.CARD, retired),
        parts=[days.CardPart(kind="card", card=c.card, share=c.share_bp) if isinstance(c, CardShare)
               else days.MixPart(kind="mix", mix=c.mix, share=c.share_bp) for c in m.components],
    )


def _test(c: Condition) -> days.Test:
    """A rule watches a store, a skill or a card. The engine's other conditions belong to the old game."""
    if not isinstance(c, AtLeast | AtMost):
        raise ValueError("a mix rule can't watch the clock")
    match c.subject:
        case StoreValue(store):
            watched, id = days.Watched.STORE, store
        case SkillLevel(skill):
            watched, id = days.Watched.SKILL, skill
        case CardCount(card):
            watched, id = days.Watched.CARD, card
        case _:
            raise ValueError(f"a mix rule can't watch {type(c.subject).__name__}")
    return days.Test(watched=watched, id=id, turn=days.Turn.AT_LEAST if isinstance(c, AtLeast) else days.Turn.AT_MOST,
                     on_level=c.value, off_level=c.release, on_of_cap=c.value_of_cap, off_of_cap=c.release_of_cap)


def _rule(r: MixRule) -> days.Rule:
    return days.Rule(when=_test(r.when), unless=[_test(u) for u in r.unless], mix=r.mix)


def day(n: Names, d: DayView) -> days.Day:
    return days.Day(
        owner=d.who, name=n(Named.CREW if d.crew else Named.PERSON, d.who), is_crew=d.crew, active=d.active, running=d.running,
        rules=[_rule(r) for r in d.rules],
        full=[days.Waste(card=c, store=s, name=n(Named.STORE, s), wasted=rate) for c, s, rate in d.full],
    )


def bill(n: Names, b: BillView) -> around.BillCard:
    return around.BillCard(due_at=b.due_at, rows=[
        days.Bill(line=r.line, name=n(Named.BILL, r.line), costs=n.amounts(r.price), work=r.hours, unpaid=r.unpaid) for r in b.rows])
