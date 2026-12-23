"""Mixes, rules, claims and the bill, from the view to the wire."""
from ...economy.state import CardShare, Mix, Otherwise, RuleKind, SeasonIs, StoreLevel
from ...engine.core.ids import CardId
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
               else days.MixPart(kind="mix", mix=c.mix, share=c.share_bp) for c in m.parts],
    )


def _when(k: RuleKind) -> days.When:
    match k:
        case StoreLevel(store, over, level, until):
            return days.StoreLevel(kind="store", store=store, over=over, level_units=level, until_units=until)
        case SeasonIs(season):
            return days.SeasonIs(kind="season", season_id=season)
        case Otherwise():
            return days.Otherwise(kind="otherwise")


def _rule(r: MixRule) -> days.Rule:
    return days.Rule(when=_when(r.when), mix=r.mix)


def day(n: Names, d: DayView) -> days.Day:
    return days.Day(
        owner=d.who, name=n(Named.CREW if d.crew else Named.PERSON, d.who), is_crew=d.crew, active=d.active, running=d.running,
        rules=[_rule(r) for r in d.rules], passed=list(d.passed),
        full=[days.Waste(card=c, store=s, name=n(Named.STORE, s), wasted=rate) for c, s, rate in d.full],
    )


def bill(n: Names, b: BillView) -> around.BillCard:
    return around.BillCard(due_at=b.due_at, rows=[
        days.Bill(line=r.line, name=n(Named.BILL, r.line), costs=n.amounts(r.price), work=r.hours, unpaid=r.unpaid) for r in b.rows])
