"""What a line may say of the town (EN73, EN74): one row for each kind of name in a sum, each asking the rule that charges or moves
the thing itself. A card is read as if it were open, so a price is the same before its `when` holds."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.cards import ByParty, Card, Standing
from ...design.conditions import Fact, Facts
from ...design.effects import Effect
from ...design.evaluate import first, reads
from ...design.facts import KeptFacts
from ...design.ids import PLAYER, EffectId, OutcomeId
from ...design.saying.sums import Answer, NeverOut, NoNumber
from ...design.sum_index import item_key
from ...design.sum_language import Ref
from ...engine.core.ids import AnswerId, OfferId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..cardlife.odds import odds_of, percents
from ..cards import base, goes_now, state_of
from ..changes import price as price_of
from ..hands.gives import an_hour
from ..plan import plan_of
from ..settling.by_facts import people_in
from ..skills.tops import faster, paced
from ..stages import OWN_DAYS, own_days, price
from ..stores import acts_now, amount_in, cap, cut, mouths, used_with
from ..walkers.crossing import hours_of, with_rates
from .asked import HOUR, TownAsked, amount, of, there
from .named import NAMED
from .share_days import full_days, share_days


class TownNumbers(TownAsked):
    def __call__(self, ref: Ref) -> Answer:
        """Raises NoNumber."""
        found = KINDS.get(ref.kind)
        if found is None:
            raise NoNumber(ref.text)
        return found(self, ref)


def _rate(town: TownNumbers, ref: Ref) -> Answer:
    effect = town.catalogue.effects[EffectId("/".join(ref.parts))]
    named = any(effect.id in other.cuts for other in plan_of(town.catalogue).scaling)
    return amount(effect) * (cut(town.at.town, effect) if named else 1)  # The town as it stands costs much to work out.


def _input(town: TownNumbers, ref: Ref) -> Answer:
    """`*all` adds up what each stage takes, as things stand but for the stage: a price can go by it."""
    card, item, facts = town.card(ref), ref.parts[1], town.facts

    def one(facts: Facts) -> Fraction:
        return own_days(card, facts) if item == OWN_DAYS else price(card, facts).get(StoreId(item), Fraction(0))
    if not ref.whole:
        return one(facts)
    assert isinstance(facts, KeptFacts)
    return sum((one(facts.supposing({(Fact.STAGE, card.id): n})) for n in range(card.stages or 1)), Fraction(0))


def _cost(town: TownNumbers, ref: Ref) -> Answer:
    """What `pay` would charge. A cost in hours takes nothing from a store, so its own amount is said."""
    question, item = town.catalogue.questions[OfferId(ref.parts[0])], ref.parts[2]
    for answer in (*question.answers, *question.changes):
        if answer.id == AnswerId(ref.parts[1]):
            cost = tuple(e for e in first(answer.cost, town.facts.holds) or () if of(e, item))
            if cost:
                charged = price_of(town.at.town, cost).get(StoreId(item))
                return Fraction(charged, QUANTITY_SCALE) if charged else sum((amount(e) for e in cost), Fraction(0))
    raise NoNumber(ref.text)


def _pays(town: TownNumbers, ref: Ref) -> Answer:
    card = town.card(ref)
    found = [e for e, _ in card.pays if of(e, ref.parts[1])]
    held = [e for e in found if town.facts.holds(e.when)] or found
    if not held:
        if (told := card.said.get(StoreId(ref.parts[1]))) is not None:
            return told
        raise NoNumber(ref.text)
    return amount(held[0])


def _leaves(town: TownNumbers, ref: Ref) -> Answer:
    return there(next((e.leaves for e, _ in town.card(ref).pays if of(e, ref.parts[1])), None), ref)


def _standing(town: TownNumbers, ref: Ref) -> Standing:
    return there(town.card(ref).standing, ref)


def _figure(figures: Mapping[StoreId, Fraction], ref: Ref) -> Answer:
    return there(figures.get(StoreId(ref.parts[1])), ref)


def _on_card(town: TownNumbers, card: Card) -> tuple[Effect, ...]:
    at = town.at.town
    return tuple(e for e in at.plan.on_card.get(card.id, ()) if acts_now(at, e))


def _now(town: TownNumbers, ref: Ref) -> Answer:
    """What a pair of hands makes of it in an hour, at the pace the working gives them."""
    card, at = town.card(ref), town.at.town
    made = _figure(an_hour(_standing(town, ref), _on_card(town, card))[1], ref)
    assert isinstance(made, Fraction)
    return made * faster(card, town.facts, at.economy.skills, town.catalogue.effects, at.plan.paced)


def _uses(town: TownNumbers, ref: Ref) -> Answer:
    """For one of the first thing it makes, less what comes back with it."""
    card, work, store = town.card(ref), _standing(town, ref), StoreId(ref.parts[1])
    takes = dict(work.takes)
    taken = there(takes.get(store), ref)
    moves = {**takes, **{made: Fraction(1) for made, _ in work.makes[:1]}}
    return taken + sum((-n if gained else n for gained, moved, n in used_with(town.at.town, card.id, moves, _on_card(town, card)) if moved == store), Fraction(0))


def _makes(town: TownNumbers, ref: Ref) -> Answer:
    """An hour, at the card's own pace."""
    hourly = there(dict(_standing(town, ref).makes).get(StoreId(ref.parts[1])), ref)
    return hourly * paced(town.card(ref), town.facts, town.at.town.plan.paced)


def _out(town: TownNumbers, ref: Ref) -> Answer:
    card = town.card(ref)
    return with_rates(town.at.town, card, base(card, town.facts), goes_now(town.at.town, card)) / paced(card, town.facts, town.at.town.plan.paced) / HOUR


def _flats(town: TownNumbers, ref: Ref) -> Answer:
    card = town.card(ref)
    return hours_of(town.at.town, card, base(card, town.facts), goes_now(town.at.town, card))[1] / HOUR


def _odds(town: TownNumbers, ref: Ref) -> Answer:
    """In a hundred, as the card shows it: what the roll of a party that is out goes by, else of those who would leave now.
    An outcome's own figure where the sum supposes only how many go, or it can't come to them for who they are."""
    card, facts = town.card(ref), town.facts
    wanted = there(next((o for o in card.outcomes if item_key(o.id) == ref.parts[1]), None), ref)
    if not ref.assume and (state := state_of(town.at.town.economy, card.id)).trip:
        whole = sum(n for _, n in state.chances)
        return _shown(tuple((name, Fraction(n, whole)) for name, n in state.chances), wanted.id, ref)
    # A sum that supposes something has facts of its own, and so a town of its own to settle: only where it is needed.
    named = any(a.name in (None, "sent") for a in ref.assume)
    party = () if named or (trip := goes_now(town.at.town, card)) is None else trip.people
    if party:
        assert isinstance(facts, KeptFacts)
        facts = facts.supposing({(Fact.SENT, card.id): frozenset(str(p) for p in party), (Fact.PARTY, card.id): len(party)})
    if not facts.holds(card.odds_known):
        raise NoNumber(ref.text)
    counted = any(a.name is None for a in ref.assume)
    if counted or (Fact.SENT, card.id) in reads(wanted.when) and not facts.holds(wanted.when):
        return Fraction(round(there(first(wanted.odds, facts.holds), ref) * 100))
    return _shown(odds_of(town.at.town, card, party, facts).chances, wanted.id, ref)


def _shown(chances: tuple[tuple[OutcomeId, Fraction], ...], wanted: OutcomeId, ref: Ref) -> Answer:
    if not chances:
        raise NoNumber(ref.text)
    shown = dict(zip((name for name, _ in chances), percents(tuple(c for _, c in chances)), strict=True))
    return Fraction(shown.get(wanted, 0))


def _party(card: Card, ref: Ref) -> ByParty:
    if not isinstance(card.doer, ByParty):
        raise NoNumber(ref.text)
    return card.doer


def _lasts(town: TownNumbers, ref: Ref) -> Answer:
    store = StoreId(ref.parts[0])
    day = town.at.day(store)
    falls = day.draws - day.comes
    if falls <= 0:
        raise NeverOut(ref.text)
    return Fraction(amount_in(town.at.town.economy, store), QUANTITY_SCALE) / falls


def _stock_lasts(town: TownNumbers, ref: Ref) -> Answer:
    """By what is in the store: nothing coming in is reckoned."""
    store = StoreId(ref.parts[0])
    used = town.at.day(store).draws
    if not used:
        raise NoNumber(ref.text)
    return Fraction(amount_in(town.at.town.economy, store), QUANTITY_SCALE) / used


KINDS: Mapping[str, Callable[[TownNumbers, Ref], Answer]] = {
    "rate": _rate, "input": _input, "cost": _cost, "pays": _pays, "leaves": _leaves, "now": _now, "out": _out, "flats": _flats, "lasts": _lasts,
    "stock_lasts": _stock_lasts, "odds": _odds,
    "work": lambda town, ref: there(town.card(ref).work(town.facts.holds), ref),
    "stages": lambda town, ref: Fraction(there(town.card(ref).stages, ref)),
    "there": lambda town, ref: Fraction(base(town.card(ref), town.facts), HOUR),
    "slots": lambda town, ref: Fraction(there(first(_party(town.card(ref), ref).slots, town.facts.holds), ref)),
    "least": lambda town, ref: Fraction(_party(town.card(ref), ref).least),
    "makes": _makes,
    "uses": _uses,
    "by_itself": lambda town, ref: there(_standing(town, ref).by_itself, ref),
    "store": lambda town, ref: Fraction(amount_in(town.at.town.economy, StoreId(ref.parts[0])), QUANTITY_SCALE),
    "cap": lambda town, ref: Fraction(cap(town.at.town, StoreId(ref.parts[0])), QUANTITY_SCALE),
    "people": lambda town, ref: there(HEADS.get(ref.parts[0]), ref)(town),
    "game": lambda town, ref: there(NAMED.get(ref.parts[0]), ref)(town),
    "share_days": lambda town, ref: share_days(town, town.card(ref)),
    "full_days": lambda town, ref: full_days(town, town.card(ref)),
}
HEADS: Mapping[str, Callable[[TownNumbers], Answer]] = {
    "eating": lambda town: Fraction(mouths(town.at.town)),
    "town": lambda town: Fraction(len({PLAYER, *people_in(town.catalogue, town.at.town.facts, town.at.town.economy.hurts)} & town.catalogue.people.keys())),
}
