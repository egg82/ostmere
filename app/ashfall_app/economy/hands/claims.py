"""What goes before the shares of a day (EN110, EN139, answer 324): the standing claims, oldest first, and then the hours owed. A
standing claim is held evenly all day. Hours owed take all that is left of the day of those who owe them until they are worked off, so what
doesn't fit runs on into the next day by itself."""
from collections.abc import Callable, Container, Mapping, Set
from dataclasses import replace
from fractions import Fraction

from ...design.cards import ByCrew
from ...design.conditions import Fact
from ...design.effects import CardTarget, CrewTarget, Do, Effect, On, PersonTarget, StateTarget, Target
from ...design.ids import PLAYER, CrewId, EffectId, PersonId
from ...design.parts.after_load import filled, load_card
from ...design.scenes.landing import stage_name
from ...engine.core.ids import CardId
from ...engine.core.segments import Segment
from ...engine.core.units import RATE_SCALE
from ..cardlife.stage_steps import notch, steps
from ..nights.lamps import waits_for_oil
from ..settling.counts import counted_for
from ..shares import NONE, WHOLE, Part, Worker
from ..stages import goes_on
from ..state import Claim, Economy, QueuedHours
from ..stores import Town, acts, number_of
from .hours import A_DAY, hours, hours_a_day

HOUR = 3_600
type Crews = Mapping[CrewId, tuple[PersonId, ...]]


def parts_of(town: Town, here: tuple[PersonId, ...], crews: Crews, open_: Set[CardId],
             left: Callable[[CrewId, PersonId], bool], moved: Crews,
             others: tuple[PersonId, ...]) -> Mapping[PersonId, tuple[Part, ...]]:
    """Everybody's own, in the order they are filled. A claim on several people takes the same of each, and the player is none of the
    town's. One that has no room left is short, and nothing is owed for it. `crews`: who is on each. Whoever has `left` one has no part in its
    claims. `moved`: the crews the player has moved everybody off, each with those people. A daily claim on one falls on as many of
    `others` as it was on, as they come there and none of them its own, and an owed one waits (978)."""
    out: dict[PersonId, tuple[Part, ...]] = {}
    for effect, n in _daily(town):
        of = [t.crew for t in effect.within if isinstance(t, CrewTarget) and t.crew in crews]
        who = tuple(p for t in effect.reaches for p in _people(town, t, here, crews) if not any(left(crew, p) for crew in of))
        gone = [t.crew for t in (*effect.reaches, *effect.within) if isinstance(t, CrewTarget) and t.crew in moved]
        if not who and gone:
            was = sum(len(_people(town, t, here, {**crews, **moved})) for t in effect.reaches)
            who = tuple(p for p in others if not any(p in moved[crew] for crew in gone))[:was]
        card = next((t.card for t in effect.within if isinstance(t, CardTarget) and t.card in open_
                     and goes_on(town.plan.catalogue.cards[t.card])), None)
        for person in who:
            share = n * filled(effect, town.plan.catalogue.cards, len(who)) / len(who)
            _take(out, person, Part(effect.id, share / A_DAY, card))
    on = going(town.economy)
    for at, claim in enumerate(town.economy.claims):
        if claim.done_at is None and not waits_for_oil(town.economy, claim) and (not answers_hours(claim) or on and of_entry(claim, on)):
            for person in _owing(claim, here, crews):
                _take(out, person, Part(claim.source, WHOLE, None, at), waits=True)
    return out


def _take(out: dict[PersonId, tuple[Part, ...]], who: PersonId, part: Part, waits: bool = False) -> None:
    had = out.get(who, ())
    n = min(part.of_day, WHOLE - sum((p.of_day for p in had), NONE))
    out[who] = (*had, replace(part, of_day=n, short=NONE if waits else part.of_day - n))


def _daily(town: Town) -> list[tuple[Effect, Fraction]]:
    """Each claim and its hand-hours a day. Rates that are a need of one thing are one claim: the last that sets it, and what others add."""
    out = list[tuple[Effect, Fraction]]()
    needs: dict[tuple[tuple[Target, ...], tuple[Target, ...]], tuple[Effect, Fraction, Fraction]] = {}
    for effect in town.plan.daily:
        if not acts(town, effect):
            continue
        load = load_card(effect)
        n = hours_a_day(effect) * (came_home(town, load) if load else number_for(town, effect))
        if effect.on is not On.NEED:
            out.append((effect, n))
            continue
        key = (effect.reaches, effect.within)
        first, base, more = needs.get(key, (effect, NONE, NONE))
        needs[key] = (first, n, more) if effect.op is Do.SET else (first, base, more + n)
    return [(e, n) for e, n in (*out, *((e, base + more) for e, base, more in needs.values())) if n > 0]


def came_home(town: Town, card: CardId) -> bool:
    """A load of it landed on the day before this one. Two that did make one day."""
    stages = town.plan.catalogue.cards[card].stages or 0
    return any(town.facts.value((Fact.DAYS, stage_name(card, stage))) == 1 for stage in range(1, stages + 1))


def _people(town: Town, target: Target, here: tuple[PersonId, ...], crews: Crews) -> tuple[PersonId, ...]:
    match target:
        case PersonTarget(person):
            return tuple(p for p in here if p == person)
        case CrewTarget(crew):
            return crews.get(crew, ())
        case StateTarget(state):
            return tuple(p for p in here if p == town.facts.value((Fact.STATE, state)))
        case CardTarget(card) if isinstance(doer := town.plan.catalogue.cards[card].doer, ByCrew) and isinstance(doer.crew, CrewTarget):
            return crews.get(doer.crew.crew, ())
        case _:
            return tuple(p for p in here if p != PLAYER)


def _owing(claim: Claim, here: tuple[PersonId, ...], crews: Crews) -> tuple[PersonId, ...]:
    if claim.who is None:
        return tuple(p for p in here if p != PLAYER)
    return crews[CrewId(claim.who)] if claim.who in crews else tuple(p for p in here if p == claim.who)


def after_claims(plans: tuple[Mapping[CardId, Fraction], ...], parts: tuple[Part, ...], in_order: bool) -> tuple[Mapping[CardId, Fraction], ...]:
    """What the claims leave of what somebody does. A claim that is a card's is the least of that card's share, counted once. Of a mix
    that somebody has set, the last goes short first, and equal parts all go short alike."""
    if not parts:
        return plans
    least: dict[CardId, Fraction] = {}
    for part in parts:
        if part.card is not None:
            least[part.card] = least.get(part.card, NONE) + part.of_day
    first: Mapping[CardId, Fraction] = plans[0] if plans else {}
    more = {card: max(NONE, n - least.get(card, NONE)) for card, n in first.items()}
    left, asked = WHOLE - sum((p.of_day for p in parts), NONE), sum(more.values(), NONE)
    for card, n in more.items():
        more[card] = min(n, left) if in_order else n * min(WHOLE, left / asked) if asked else NONE
        left -= more[card] if in_order else NONE
    first = {card: n for card in {**least, **more} if (n := least.get(card, NONE) + more.get(card, NONE))}
    return (first, *plans[1:]) if plans or first else ()


def number_for(town: Town, effect: Effect) -> Fraction:
    """`number_of` what one rate counts, by the facts as that rate has them."""
    facts = counted_for(effect, town.facts)
    return number_of(town if facts is town.facts else replace(town, facts=facts), effect.each)


def owe(town: Town, effect: Effect) -> Economy:
    """The last to be owed is the last to be worked off."""
    target = effect.reaches[0]
    who = target.person if isinstance(target, PersonTarget) else target.crew if isinstance(target, CrewTarget) else None
    whole, economy = owed_for(town, effect), town.economy
    return replace(economy, claims=(*economy.claims, Claim(effect.id, who, Segment(economy.time, 0, 0), whole))) if whole > 0 else economy


def owed_for(town: Town, effect: Effect) -> int:
    """Hand-seconds."""
    return int(hours(effect) * number_for(town, effect) * HOUR)


def on_owed(workers: tuple[Worker, ...]) -> Mapping[int, Fraction]:
    """Hands on each claim, by its place in Economy.claims."""
    out: dict[int, Fraction] = {}
    for worker in workers:
        for part in worker.claims:
            if part.owed is not None:
                out[part.owed] = out.get(part.owed, NONE) + part.of_day * worker.whole
    return out


def left_of(claim: Claim) -> int:
    """Thousandths of a hand-second, which is what spans.moved makes of hands."""
    return claim.whole * RATE_SCALE - claim.work.start_value


def answers_hours(claim: Claim) -> bool:
    """Hours that an answer costs. They are worked only as an entry of Next has a step under way (SC81)."""
    return claim.who == PLAYER and bool(claim.words)


def of_entry(claim: Claim, entry: QueuedHours) -> bool:
    return (claim.source, claim.work.start) == (entry.source, entry.since)


def claim_of(economy: Economy, entry: QueuedHours) -> Claim | None:
    """The claim that the entry works, while some of it is owed."""
    return next((c for c in economy.claims if c.done_at is None and of_entry(c, entry)), None)


def going(economy: Economy) -> QueuedHours | None:
    """The entry of an answer's hours whose step is under way."""
    return next((e for e in economy.orders.queue if isinstance(e, QueuedHours) and e.to is not None), None)


def unlisted_hours(economy: Economy) -> tuple[QueuedHours, ...]:
    """An entry for each claim of an answer's hours that Next doesn't have."""
    there = [e for e in economy.orders.queue if isinstance(e, QueuedHours)]
    return tuple(QueuedHours(c.source, c.work.start) for c in economy.claims
                 if answers_hours(c) and c.done_at is None and not any(of_entry(c, e) for e in there))


def step_to(claim: Claim) -> int:
    """Where the step ends that is begun now. The hours have the steps of a stage of that many (SC23)."""
    return notch(claim.whole * RATE_SCALE, steps(Fraction(claim.whole, HOUR)), claim.work.start_value)


def left_now(economy: Economy, claim: Claim) -> int:
    """What the hands on it do before something changes: all that is left, or the rest of its step."""
    on = going(economy)
    return min(left_of(claim), on.to - claim.work.start_value) if on and on.to is not None and of_entry(claim, on) else left_of(claim)


def worked(claim: Claim, hands: int, awaiting: Container[EffectId], to: int) -> Claim | None:
    """The claim at `to`, with this much more worked off it. None once it is worked off and nothing waits on it."""
    if claim.done_at is not None:
        return claim
    after = replace(claim, work=replace(claim.work, start_value=claim.work.start_value + min(left_of(claim), hands)))
    if left_of(after):
        return after
    return replace(after, done_at=to) if claim.source in awaiting else None
