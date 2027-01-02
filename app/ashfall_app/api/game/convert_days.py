"""Mixes, rules, claims and the bill, from the view to the wire."""
from ...economy.state import QueuedHours, QueuedMix, QueuedRun, QueuedTap, Rule, SkillAt, StoreAt, StoreShare, TapRule, Until, Waits
from ...engine.core.ids import CardId
from ...engine.core.units import RATE_SCALE
from ...game.screen import BillView, ClaimView, DayBar
from ...game.work import CardShare, DayKind, DayView, Mix, Named, AmountMark, Mark, NeedIs, OnStore, Otherwise, QueueRow, RuleKind, SeasonIs
from . import around
from .convert_work import block, priced
from .day import days
from .next import rows
from .names import Names


def bar(n: Names, d: DayBar) -> days.DayBar:
    return days.DayBar(
        claims=[_claim(n, c) for c in d.claims],
        hands=None if d.hands is None else days.Hands(free=d.hands[0], jobs=d.hands[1]),
        idle=d.idle, empty=list(d.empty),
    )


def _claim(n: Names, c: ClaimView) -> days.Claim:
    return days.Claim(source=c.source, name=n.maybe(Named.SOURCE, c.source), share=c.share_bp, fails=c.fails, ends=c.ends)


def mix(n: Names, m: Mix, stopped: tuple[CardId, CardId] | None, finished: frozenset[CardId]) -> days.Mix:
    return days.Mix(
        mix=m.id, name=n(Named.MIX, m.id), retired=None if stopped is None else days.Retired(id=stopped[0], name=n(Named.CARD, stopped[0]), heir=n.thing(Named.CARD, stopped[1])),
        parts=[days.CardPart(kind="card", card=c.card, share=c.share_bp, name=n.maybe(Named.CARD, c.card), finished=c.card in finished) if isinstance(c, CardShare)
               else days.MixPart(kind="mix", mix=c.mix, share=c.share_bp) for c in m.parts],
    )


def _mark(m: Mark) -> days.Mark:
    if isinstance(m, AmountMark):
        return days.AmountMark(kind="units", units=m.units)
    return days.ShareMark(kind="share", share=m.share_bp)


def _on_store(n: Names, k: OnStore) -> days.OnStore:
    return days.OnStore(kind="store", store=k.store, over=k.over, comes_on=_mark(k.at), lets_go=_mark(k.until), name=n(Named.STORE, k.store))


def _when(n: Names, k: RuleKind) -> days.When:
    return days.Otherwise(kind="otherwise") if isinstance(k, Otherwise) else _waits(n, k)


def _waits(n: Names, k: Waits) -> days.OnStore | days.SeasonIs | days.NeedIs:
    match k:
        case OnStore():
            return _on_store(n, k)
        case SeasonIs(season):
            return days.SeasonIs(kind="season", season_id=season, name=n.maybe(Named.SEASON, season))
        case NeedIs(state):
            return days.NeedIs(kind="need", need=state, name=n.maybe(Named.FELT, state))


def tap_rule(n: Names, r: TapRule) -> days.TapRule:
    also = r.and_when and _waits(n, r.and_when)
    return days.TapRule(kind="tap", card=r.card, name=n(Named.CARD, r.card), when=_when(n, r.when), and_when=also)


def _rule(n: Names, r: Rule) -> days.MixRule | days.TapRule:
    also = r.and_when and _waits(n, r.and_when)
    if isinstance(r, TapRule):
        return tap_rule(n, r)
    return days.MixRule(kind="mix", when=_when(n, r.when), and_when=also, mix=r.mix)


def row(n: Names, r: QueueRow) -> rows.TapRow | rows.RunRow | rows.MixRow | rows.HoursRow:
    lacks = priced(n, ((s, need, have) for s, have, need in r.lacks), r.laid)
    held = n.words[r.held.line] if r.held and r.held.line else None
    after = n.thing(Named.CARD, r.after) if r.after else None
    kept = [rows.KeptStore(kept_store=n.thing(Named.STORE, store), kept_for=n.thing(Named.CARD, job)) for store, job in r.kept]
    match r.entry:
        case QueuedTap(card):
            return rows.TapRow(kind="tap", card=card, name=n(Named.CARD, card), times=r.entry.times, before_rules=r.entry.before_rules, after_job=after, answered=r.entry.answered, lacks=lacks, kept_stores=kept, held=held, ready=r.ready, all_day=r.all_day, left_s=r.left_s,
                               starts_at=r.stay and r.stay[0], back_at=r.stay and r.stay[1])
        case QueuedRun(card, done):
            return rows.RunRow(kind="run", card=card, name=n(Named.CARD, card), done_work=min(r.work, done // RATE_SCALE), work=r.work, left_s=r.left_s, times=r.entry.times, before_rules=r.entry.before_rules, after_job=after, lacks=lacks, kept_stores=kept, held=held)
        case QueuedHours(source):
            assert (bar := n.progress(r.bar)) is not None
            return rows.HoursRow(kind="hours", source=source, name=r.name, done_work=r.done, work=r.work, progress=bar, steps=r.steps, step_ends_at=r.ends)
        case QueuedMix(mix, until):
            return rows.MixRow(kind="mix", mix=mix, name=n(Named.MIX, mix), until=reached(n, until), cant_start=r.waits, job=r.job, lacks=lacks, held=held)


def reached(n: Names, u: Until) -> rows.StoreReached | rows.ShareReached | rows.SkillReached:
    match u:
        case StoreAt(store, level):
            return rows.StoreReached(kind="store", store=store, name=n(Named.STORE, store), level_units=level)
        case StoreShare(store, share_bp):
            return rows.ShareReached(kind="share", store=store, name=n(Named.STORE, store), share=share_bp)
        case SkillAt(skill, level):
            return rows.SkillReached(kind="skill", skill=skill, name=n(Named.SKILL, skill), level=level)


OF_KIND = {DayKind.PERSON: Named.PERSON, DayKind.CREW: Named.CREW, DayKind.TOWN_MIX: Named.TOWN_MIX}


def day(n: Names, d: DayView) -> days.Day:
    return days.Day(
        owner=d.who, name=n(Named.PERSON, d.person) if d.person else n(OF_KIND[d.kind], d.who), kind=d.kind, person_ids=list(d.people), idle=d.idle_bp, person=d.person, active=d.active, own_mix=d.own_mix, running=d.running, job=d.job,
        rules=[_rule(n, r) for r in d.rules], passed=list(d.passed), rules_over=[days.RuleOver(rule=n, over_by=why) for n, why in d.rules_over], stands_idle=d.idle, day_off=d.day_off, cannot=list(d.cannot), rule_on=d.on, holding=list(d.holding), background_on=list(d.background_on), and_waits=list(d.and_waits), may_add=list(d.may_add), kept_out=list(d.kept_out), under_next=d.under_next, job_parts=[days.JobPart(card=card, share=share) for card, share in d.job_parts], claims=[_claim(n, c) for c in d.claims], crew_has=d.crew_has, mix_has=d.mix_has, job_has=d.job_has,
        line_waits=[days.LineWait(card=card, blocked=b) for card, why in d.line_waits if (b := block(n, why))],
        full=[days.Waste(card=c, store=s, name=n(Named.STORE, s), one=n.maybe(Named.ONE_OF, s), wasted=rate) for c, s, rate in d.full],
    )


def bill(n: Names, b: BillView) -> around.BillCard:
    return around.BillCard(due_at=b.due_at, rows=[
        around.Bill(line=r.line, name=n(Named.BILL, r.line), costs=n.amounts(r.price), work=r.hours, unpaid=r.unpaid) for r in b.rows])
