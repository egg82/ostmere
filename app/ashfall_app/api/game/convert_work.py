"""Questions, cards and parties, from the view to the wire."""
from collections.abc import Iterable, Mapping
from fractions import Fraction
from types import MappingProxyType

from ...engine.core.ids import StoreId
from ...game.actions import Refusal, Why
from ...economy.steps import Odds
from ...game.views.choices import AnswerView, Asked, CardView, Hour, Party, QuestionView
from ...game.work import WORK, Named, SettingView
from . import work
from .convert_words import hurts, link
from .names import Names

def percents(chances: tuple[Fraction, ...]) -> tuple[int, ...]:
    """Whole percents adding up to 100, for chances that add up to 1. One above nothing gets at least 1 and one short of certain at
    most 99 (SC29); the rest goes by largest remainder. The sheets give a card far fewer than 100 outcomes."""
    shown = [max(1, int(c * 100)) if c else 0 for c in chances]
    while (left := 100 - sum(shown)) and any(chances):
        step = 1 if left > 0 else -1
        can = [i for i, c in enumerate(chances) if c and (step > 0 or shown[i] > 1)]
        shown[max(can, key=lambda i: step * (chances[i] * 100 - shown[i]))] += step
    return tuple(shown)


def block(n: Names, r: Refusal | None) -> work.Block | None:
    """GREYED and SHORT say why in themselves. Any other `why` is one of the page's own words, sent under its name."""
    if r is None:
        return None
    needs = n.listed(Named.NEED, r.card) if r.card else []
    unfelt = n.maybe(Named.FELT, r.unfelt) if r.unfelt else None
    if unfelt is not None:
        reason = None
    elif r.line is not None:
        reason = n.words[r.line] or None
    else:
        reason = None if needs or r.why is Why.SHORT else n.maybe(Named.KEEPS, r.why.value)
    return work.Block(reason=reason, unmet=needs, halves=_apart(n, r), short=n.amounts(r.short), waits_for=list(r.waits), unfelt=unfelt)


def _apart(n: Names, r: Refusal) -> list[work.Need]:
    return [_need(a) for a in n.halves.get(r.card, ())] if r.card else []


def _need(a: Asked) -> work.Need:
    return work.Need(asked=a.asked, have=a.have)


def _kept(n: Names, r: Refusal) -> str:
    return n(Named.KEEPS, r.people[0][1] if r.people else r.why.value)


def answers(n: Names, q: QuestionView) -> list[work.Answer]:
    """All but one that can't be picked, doesn't stand and has no reason to show: that one isn't on screen (SC18)."""
    out = [_answer(n, a) for a in q.answers]
    return [a for a in out if a.blocked is None or a.stands or a.blocked.reason is not None or a.blocked.short]


def _answer(n: Names, a: AnswerView) -> work.Answer:
    return work.Answer(
        answer=a.answer, button=a.lines[0], sections=[work.Section(heading=h, text=t) for h, t in a.sections],
        cost=priced(n, a.cost), cost_work=a.hours,
        work_name=n(Named.STORE, WORK) if a.hours else None, work_one=n.maybe(Named.ONE_OF, WORK) if a.hours else None, blocked=block(n, a.refusal), stands=a.stands,
    )


def priced(n: Names, rows: Iterable[tuple[str, int, int | None]], laid: Mapping[StoreId, int] = MappingProxyType({})) -> list[work.Price]:
    """Rows of a store, what is needed and what there is, and what is laid by of it."""
    return [work.Price(store=s, name=n(Named.STORE, s), need_units=need, have_units=have, laid_units=laid.get(StoreId(s), 0), one=n.maybe(Named.ONE_OF, s)) for s, need, have in rows]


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
        cannot_go=[work.Kept(person=who, name=n(Named.PERSON, who), because=n.maybe(Named.KEEPS, by))
                   for who, by in (p.refusal.people if p.refusal else ())],
        trip=p.out or 0, cold=list(p.cold), coats=list(p.coats), food_units=p.food, fuel=n.amounts(p.fuel), hurts=hurts(n, p.hurts),
    )


def setting(n: Names, s: SettingView) -> work.Setting:
    return work.Setting(
        setting=s.state, name=n(Named.SETTING, s.state), at_place=None if s.place is None else n.thing(Named.PLACE, s.place),
        option=s.now, options=[work.Option(option=o, name=name, effect=does) for o, name, does in s.options], counts_from=s.counts_from,
    )


def _hour(n: Names, h: Hour | None) -> work.Hour | None:
    return None if h is None else work.Hour(price=priced(n, ((s, need, have) for s, have, need in h.takes)), makes=n.amounts(h.makes))


def card(n: Names, c: CardView) -> work.Card:
    return work.Card(
        card=c.card, name=n(Named.CARD, c.card), paragraphs=list(c.lines), upside=c.upside, at_place=n.maybe_thing(Named.PLACE, c.place), group=c.group,
        changes=list(c.changes), matters=c.matters, stage=c.stage,
        stages=[work.Stage(stage=s.stage, done=s.done, takes=n.amounts(s.takes), waits=list(s.waits) if s.stage == c.stage else [])
                for s in c.stage_rows],
        price=priced(n, ((s, need, have) for s, have, need in c.inputs), c.laid),
        price_if_tapped=None if c.if_tapped is None else n.amounts(c.if_tapped), ready_at=c.ready_at, back_at=c.back_at,
        out=n.things(Named.PERSON, c.out), least=c.least, most=c.most, if_empty=party(n, c.card, c.if_empty) if c.if_empty else None,
        usual=list(c.usual),
        settings=[setting(n, s) for s in c.setting_rows], count=c.count, links=[link(k) for k in c.links],
        work=c.work, one_place=c.one_place, every_job=c.every_job, unfilled=c.unfilled, nobody_on=c.nobody_on, no_room=c.no_room, share_ask=c.share_ask, one_tap=c.one_tap, blocked=block(n, c.lacks), unmet_need=c.unmet_need, unmet_halves=None if c.unmet_halves is None else _need(c.unmet_halves), unmet_link=None if c.unmet_link is None else link(c.unmet_link), mixable=c.mixable, crews_job=c.crews_job, theirs=None if c.theirs is None else [n.thing(kind, who) for kind, who in c.theirs], queue_as=c.queue_as, may_queue=c.may_queue, opens_at=c.opens_at, glows=c.glows, in_sight=c.in_sight,
        times=c.times, done_work=c.done_work, work_a_day=c.work_a_day, gives=list(c.gives), makes=n.amounts(c.makes),
        hour=_hour(n, c.hour), round_hour=_hour(n, c.round_hour),
    )
