"""Questions, cards and parties, from the view to the wire."""
from collections.abc import Iterable, Mapping
from types import MappingProxyType

from ...economy.cardlife.odds import percents
from ...engine.core.ids import StoreId
from ...game.actions import Refusal, Why
from ...economy.steps import Odds
from ...game.views.choices import AnswerView, Asked, Bar, CardView, Hour, Party, QuestionView
from ...game.work import WORK, Named, SettingView
from . import questions, work
from .base import Gathering
from .convert_words import hurts, link
from .names import Names

def block(n: Names, r: Refusal | None) -> work.Block | None:
    """GREYED and SHORT say why in themselves, and so does whoever is out or away, by being named among who can't go. Any other `why` is
    one of the page's own words, sent under its name. BUSY's card is the one that has the hands, whose needs aren't this one's."""
    if r is None:
        return None
    waits = None if r.why is Why.BUSY else r.card
    needs = n.listed(Named.NEED, waits) if waits else []
    unfelt = n.maybe(Named.FELT, r.unfelt) if r.unfelt else None
    if unfelt is not None:
        reason = None
    elif r.line is not None:
        reason = n.words[r.line] or None
    else:
        named = r.why is Why.SHORT or r.why in (Why.BUSY, Why.GONE) and bool(r.people)
        reason = None if needs or named else n.maybe(Named.KEEPS, r.why.value)
    return work.Block(reason=reason, unmet=needs, halves=[_need(a) for a in n.halves.get(waits, ())] if waits else [], short=n.amounts(r.short), waits_for=list(r.waits), unfelt=unfelt)


def _need(a: Asked) -> work.Need:
    return work.Need(asked=a.asked, have=a.have)


def _kept(n: Names, r: Refusal) -> str:
    return n(Named.KEEPS, r.people[0][1] if r.people else r.why.value)


def answers(n: Names, q: QuestionView) -> list[questions.Answer]:
    """All but one that can't be picked, doesn't stand and has no reason to show: that one isn't on screen (SC18)."""
    out = [_answer(n, a) for a in q.answers]
    return [a for a in out if a.blocked is None or a.stands or a.blocked.reason is not None or a.blocked.short]


def _answer(n: Names, a: AnswerView) -> questions.Answer:
    return questions.Answer(
        answer=a.answer, button=a.lines[0], sections=[questions.Section(heading=h, text=t) for h, t in a.sections],
        cost=priced(n, a.cost), cost_work=a.hours,
        work_name=n(Named.STORE, WORK) if a.hours else None, work_one=n.maybe(Named.ONE_OF, WORK) if a.hours else None, blocked=block(n, a.refusal), stands=a.stands, picks_job=a.picks, hours_next=a.hours_next,
        starts=a.starts and questions.Starts(cost=priced(n, a.starts.cost), stages_left=a.starts.stages_left),
    )


def _gathering(seen: tuple[int, int | None] | None) -> Gathering | None:
    return None if seen is None else Gathering(rate=seen[0], enough_at=seen[1])


def priced(n: Names, rows: Iterable[tuple[str, int, int | None]], laid: Mapping[StoreId, int] = MappingProxyType({}), gathered_at: Mapping[StoreId, tuple[int, int | None]] = MappingProxyType({})) -> list[work.Price]:
    """Rows of a store, what is needed and what there is, and what is laid by of it."""
    return [work.Price(store=s, name=n(Named.STORE, s), need_units=need, have_units=have, laid_units=laid.get(StoreId(s), 0), gathering=_gathering(gathered_at.get(StoreId(s))), one=n.maybe(Named.ONE_OF, s)) for s, need, have in rows]


def _odds(n: Names, odds: Odds | None) -> work.Odds | None:
    if odds is None:
        return None
    if not odds.known:
        return work.Odds(known=False, chances=[])
    shown = percents(tuple(c for _, c in odds.chances))
    return work.Odds(known=True, chances=[work.Chance(outcome=o, name=n(Named.OUTCOME, o), percent=p)
                                          for (o, _), p in zip(odds.chances, shown, strict=True)])


def party(n: Names, card_id: str, p: Party) -> work.Party:
    return work.Party(
        card=card_id, going=n.things(Named.PERSON, p.people), unnamed=p.unnamed, along=list(p.along), odds=_odds(n, p.odds),
        others=[work.Candidate(person=who, name=n(Named.PERSON, who), kept=_kept(n, x) if isinstance(x, Refusal) else None,
                               odds=None if isinstance(x, Refusal) else _odds(n, x)) for who, x in p.others],
        blocked=block(n, p.refusal),
        cannot_go=_cannot_go(n, (p.refusal,) if p.refusal else ()),
        trip=p.out or 0, cold=list(p.cold), coats=list(p.coats), food_units=p.food, fuel=n.amounts(p.fuel), hurts=hurts(n, p.hurts), bars=_bars(n, p.bars),
    )


def _bars(n: Names, bars: Iterable[Bar]) -> list[work.Bar]:
    return [work.Bar(person=b.person, name=n(Named.PERSON, b.person), percent=b.now, adds=b.adds) for b in bars]


def _cannot_go(n: Names, refusals: Iterable[Refusal]) -> list[work.Kept]:
    return [work.Kept(person=who, name=n(Named.PERSON, who), because=n.maybe(Named.KEEPS, by)) for r in refusals for who, by in r.people]


def _option(n: Names, s: SettingView, option: str, name: str, does: str | None) -> work.Option:
    asks = s.costs.get(option)
    return work.Option(option=option, name=name, effect=does, cost=priced(n, asks.cost) if asks else [], blocked=block(n, asks.refusal) if asks else None)


def setting(n: Names, s: SettingView) -> work.Setting:
    return work.Setting(
        setting=s.state, name=n(Named.SETTING, s.state), at_place=None if s.place is None else n.thing(Named.PLACE, s.place),
        option=s.now, options=[_option(n, s, *row) for row in s.options], counts_from=s.counts_from,
    )


def _hour(n: Names, h: Hour | None) -> work.Hour | None:
    return None if h is None else work.Hour(price=priced(n, ((s, need, have) for s, have, need in h.takes)), makes=n.amounts(h.makes))


def card(n: Names, c: CardView) -> work.Card:
    return work.Card(
        card=c.card, name=n(Named.CARD, c.card), paragraphs=list(c.lines), upside=c.upside, at_place=n.maybe_thing(Named.PLACE, c.place), group=c.group,
        changes=list(c.changes), matters=c.matters, stage=c.stage,
        stages=[work.Stage(stage=s.stage, done=s.done, takes=n.amounts(s.takes), waits=list(s.waits) if s.stage == c.stage else [])
                for s in c.stage_rows],
        price=priced(n, ((s, need, have) for s, have, need in c.inputs), c.laid, c.gathered_at),
        price_if_tapped=None if c.if_tapped is None else n.amounts(c.if_tapped), ready_at=c.ready_at, back_at=c.back_at,
        out=n.things(Named.PERSON, c.out), least=c.least, most=c.most, if_empty=party(n, c.card, c.if_empty) if c.if_empty else None,
        usual=list(c.usual),
        settings=[setting(n, s) for s in c.setting_rows], count=c.count, links=[link(k) for k in c.links],
        work=c.work, unfilled=c.unfilled, nobody_on=c.nobody_on, all_day=c.all_day, needs_home=c.needs_home, no_room=c.no_room, laid_for=n.maybe_thing(Named.CARD, c.laid_for) if c.laid_for else None, share_ask=c.share_ask, tap_takes=c.tap_takes, rest_takes=c.rest_takes, steps=c.steps, step_ends_at=c.step_ends_at, one_tap=c.one_tap, blocked=block(n, c.lacks), unmet_need=c.unmet_need, unmet_halves=None if c.unmet_halves is None else _need(c.unmet_halves), unmet_link=None if c.unmet_link is None else link(c.unmet_link), goes_at=c.goes_at, cannot_go=_cannot_go(n, c.cannot_go), hurts=hurts(n, c.hurts), mixable=c.mixable, rule_takes=c.rule_takes, press=c.press, crews_job=c.crews_job, theirs=None if c.theirs is None else [n.thing(kind, who) for kind, who in c.theirs], job_order=c.job_order, queue_as=c.queue_as, cuts_in=c.cuts_in, in_next=c.in_next, may_queue=c.may_queue, opens_at=c.opens_at, glows=c.glows, in_sight=c.in_sight, fill=None if c.fill is None else n.motion(c.fill),
        times=c.times, progress=n.progress(c.progress), work_a_day=c.work_a_day, gives=n.things(Named.STORE, c.gives), makes=n.amounts(c.makes), makes_whole=list(c.makes_whole),
        hour=_hour(n, c.hour), round_hour=_hour(n, c.round_hour), bars=_bars(n, c.bars),
    )
