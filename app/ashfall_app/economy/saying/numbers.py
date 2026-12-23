"""What a line may say of the town (EN73, EN74): one row for each kind of name in a sum, each asking the rule that charges or moves
the thing itself. A card is read as if it were open, so a price is the same before its `when` holds."""
import math
from collections.abc import Callable, Mapping, Sized
from fractions import Fraction
from functools import cached_property

from ...design.cards import ByParty, Card, Standing
from ...design.catalogue import Catalogue
from ...design.conditions import Atom, Fact, Facts
from ...design.effects import Effect, On, Per, StoreTarget
from ...design.evaluate import first
from ...design.ids import PLAYER, EffectId, StateId
from ...design.scenes.moves import Held, comes_to
from ...design.saying.sums import Answer, NeverOut, NoNumber
from ...design.saying.words import words
from ...design.sum_index import item_key
from ...design.sum_language import Ref
from ...engine.core.ids import AnswerId, CardId, OfferId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..cardlife.parties import hours_of, with_rates
from ..cards import base
from ..changes import price as price_of
from ..hands.gives import an_hour
from ..limits.inside import LARDER_MEALS, inside
from ..limits.pools import left_standing
from ..loop import Instant, Loop
from ..stages import OWN_DAYS, own_days, price
from ..plan import HOURS
from ..state import CardState, Economy
from ..stores import DRY_WOOD, EATS, MEALS, acts, acts_now, amount_in, amounts, cap, mouths

HOUR, DAY = 3600, 24


class TownNumbers:
    """Of one save as it stands. Nothing is worked out before a line asks."""

    def __init__(self, economy: Economy, catalogue: Catalogue, facts: Facts) -> None:
        self._economy, self.catalogue, self.facts = economy, catalogue, facts

    @cached_property
    def at(self) -> Instant:
        return Loop(self._economy, self.catalogue, self.facts).now()

    def __call__(self, ref: Ref) -> Answer:
        """Raises NoNumber."""
        found = KINDS.get(ref.kind)
        if found is None:
            raise NoNumber(ref.text)
        return found(self, ref)

    def card(self, ref: Ref) -> Card:
        return self.catalogue.cards[CardId(ref.parts[0])]


def _amount(effect: Effect) -> Fraction:
    if not isinstance(effect.amount, Fraction):
        raise NoNumber(effect.id)
    return effect.amount


def _of(effect: Effect, item: str) -> bool:
    return any(isinstance(t, StoreTarget) and t.store == item for t in effect.reaches) or item_key(effect.of) == item


def _there[T](value: T | None, ref: Ref) -> T:
    if value is None:
        raise NoNumber(ref.text)
    return value


def _rate(town: TownNumbers, ref: Ref) -> Answer:
    return _amount(town.catalogue.effects[EffectId("/".join(ref.parts))])


def _input(town: TownNumbers, ref: Ref) -> Answer:
    card, item = town.card(ref), ref.parts[1]
    one = own_days(card, town.facts) if item == OWN_DAYS else price(card, town.facts).get(StoreId(item), Fraction(0))
    return one * (card.stages or 1) if ref.whole else one


def _cost(town: TownNumbers, ref: Ref) -> Answer:
    """What `pay` would charge. A cost in hours takes nothing from a store, so its own amount is said."""
    question, item = town.catalogue.questions[OfferId(ref.parts[0])], ref.parts[2]
    for answer in (*question.answers, *question.changes):
        if answer.id == AnswerId(ref.parts[1]):
            cost = tuple(e for e in first(answer.cost, town.facts.holds) or () if _of(e, item))
            if cost:
                charged = price_of(town.at.town, cost).get(StoreId(item))
                return Fraction(charged, QUANTITY_SCALE) if charged else sum((_amount(e) for e in cost), Fraction(0))
    raise NoNumber(ref.text)


def _pays(town: TownNumbers, ref: Ref) -> Answer:
    card = town.card(ref)
    found = [e for e, _ in card.pays if _of(e, ref.parts[1])]
    held = [e for e in found if town.facts.holds(e.when)] or found
    if not held:
        if (told := card.said.get(StoreId(ref.parts[1]))) is not None:
            return told
        raise NoNumber(ref.text)
    return _amount(held[0])


def _standing(town: TownNumbers, ref: Ref) -> Standing:
    return _there(town.card(ref).standing, ref)


def _figure(figures: Mapping[StoreId, Fraction], ref: Ref) -> Answer:
    return _there(figures.get(StoreId(ref.parts[1])), ref)


def _now(town: TownNumbers, ref: Ref) -> Answer:
    card, at = town.card(ref), town.at.town
    return _figure(an_hour(_standing(town, ref), tuple(e for e in at.plan.on_card.get(card.id, ()) if acts_now(at, e)))[1], ref)


def _out(town: TownNumbers, ref: Ref) -> Answer:
    card = town.card(ref)
    return Fraction(with_rates(town.at.town, card, base(card, town.facts)), HOUR)


def _flats(town: TownNumbers, ref: Ref) -> Answer:
    card = town.card(ref)
    return hours_of(town.at.town, card, base(card, town.facts))[1] / HOUR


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
    "rate": _rate, "input": _input, "cost": _cost, "pays": _pays, "now": _now, "out": _out, "flats": _flats, "lasts": _lasts,
    "stock_lasts": _stock_lasts,
    "work": lambda town, ref: _there(first(town.card(ref).work_hh, town.facts.holds), ref),
    "stages": lambda town, ref: Fraction(_there(town.card(ref).stages, ref)),
    "there": lambda town, ref: Fraction(base(town.card(ref), town.facts), HOUR),
    "slots": lambda town, ref: Fraction(_there(first(_party(town.card(ref), ref).slots, town.facts.holds), ref)),
    "least": lambda town, ref: Fraction(_party(town.card(ref), ref).least),
    "makes": lambda town, ref: _figure(dict(_standing(town, ref).makes), ref),
    "uses": lambda town, ref: _figure(dict(_standing(town, ref).takes), ref),
    "by_itself": lambda town, ref: _there(_standing(town, ref).by_itself, ref),
    "store": lambda town, ref: Fraction(amount_in(town.at.town.economy, StoreId(ref.parts[0])), QUANTITY_SCALE),
    "cap": lambda town, ref: Fraction(cap(town.at.town, StoreId(ref.parts[0])), QUANTITY_SCALE),
    "people": lambda town, ref: _there(HEADS.get(ref.parts[0]), ref)(town),
    "game": lambda town, ref: _there(NAMED.get(ref.parts[0]), ref)(town),
}
def _fire_burn_night(town: TownNumbers) -> Answer:
    """What the needs for dry wood that hold now come to over a day and its night."""
    at = town.at.town
    return sum((-n * (1 if e.per is Per.NIGHT else Fraction(DAY, HOURS[e.per]))
                for e in (*at.plan.even, *at.plan.nightly) if e.on is On.NEED and acts(at, e)
                for store, n in amounts(at, e) if store == DRY_WOOD), Fraction(0))


def _bed_beds(town: TownNumbers) -> Answer:
    """One stage's share of the beds a begun card pays. Of two pays that both hold, the later is the one kept."""
    begun = [(card, [e for e, _ in card.pays if _of(e, BEDS) and town.facts.holds(e.when)])
             for card in town.catalogue.cards.values() if card.stages and town.at.town.economy.cards.get(card.id, CardState()).stage]
    found = [_amount(pays[-1]) / card.stages for card, pays in begun if pays and card.stages]
    if not found:
        raise NoNumber("no beds dug")
    return found[-1]


def _pages_gone(town: TownNumbers) -> Answer:
    gone = sum(town.facts.holds(Atom(Fact.STATE, flag)) for flag in PAGES)
    if not gone:
        raise NoNumber("no page gone")
    return f"{words(Fraction(gone))} {'page' if gone == 1 else 'pages'}"


def _great_workings(town: TownNumbers) -> Answer:
    rows = (s for s in town.catalogue.screens if s.kind == "ui-words" and s.id.startswith(WORK_PAID))
    found = [str(s.fields["text"]) for s in rows if town.facts.value((Fact.STATE, s.id.removeprefix(WORK_PAID))) in PRICES]
    if not found:
        raise NoNumber("no working paid for")
    return " and to ".join(found)


def _off_work(person: str) -> Callable[[TownNumbers], Answer]:
    """Dawns until a hurt no longer keeps them off any work. Its days end at a dawn."""
    def days(town: TownNumbers) -> Answer:
        economy = town.at.town.economy
        ends = next((h.work_until for h in economy.hurts if h.person == person), None)
        if ends is None:
            raise NoNumber(f"{person} has no hurt")
        return Fraction(max(0, math.ceil(Fraction(ends - economy.time, DAY * HOUR))))
    return days


def _post_stage(town: TownNumbers) -> Answer:
    """Days since the first stage was done at the site in use."""
    card = POSTS.get(town.facts.value((Fact.STATE, "site")))
    days = town.facts.value((Fact.DAYS, card)) if card else None
    if not isinstance(days, int):
        raise NoNumber("no stage of a post stands")
    return Fraction(days)


def _pack(town: TownNumbers) -> Answer:
    size = town.facts.value((Fact.STATE, "pack_size"))
    if not isinstance(size, str):
        raise NoNumber("no pack has come")
    return Fraction(size)


def _map_sheets(town: TownNumbers) -> Answer:
    """Those of the first night, and one for each line the map's page has."""
    first_night = _amount(town.catalogue.effects[EffectId("ii-6/r_one_sheet")])
    lines = next((s.fields["lines"] for s in town.catalogue.screens if s.id == "map_sheets"), None)
    if not isinstance(lines, Sized):
        raise NoNumber("no page of the map")
    return first_night + len(lines)


def _state_of(town: TownNumbers, card: str) -> CardState:
    return town.at.town.economy.cards.get(CardId(card), CardState())


def _deer_left(town: TownNumbers) -> Fraction:
    """One for each stage of the hunt not done."""
    return Fraction((town.catalogue.cards[CardId(HUNT)].stages or 0) - _state_of(town, HUNT).stage)


def _deer_back(town: TownNumbers) -> Fraction:
    """As the next Clear's first scene puts them on the grass."""
    return _deer_left(town) * _amount(town.catalogue.effects[EffectId("i-5/r_herd")])


def _pool(town: TownNumbers) -> Answer:
    """What the pool holds, less what each stage of fishing took. It is full again as the smaller fishing starts afresh, and stages
    of the other from before that can't be told from later ones."""
    if _state_of(town, FISHING[1]).turns and _state_of(town, FISHING[0]).stage:
        raise NoNumber("nothing says when the fish were taken")
    taken = sum((_state_of(town, name).stage * _amount(pay) for name in FISHING
                 for pay, _ in town.catalogue.cards[CardId(name)].pays if _of(pay, "fish")), Fraction(0))
    return max(Fraction(0), _amount(town.catalogue.effects[EffectId("ii-1/r_pool_holds")]) - taken)


def _trees(town: TownNumbers) -> Answer:
    left = left_standing(town.at.town.plan, town.at.town.economy.tallies, NEAR_TREES)
    if left is None:
        raise NoNumber("nothing says how many there were")
    return Fraction(left)


def _saved(town: TownNumbers) -> Answer:
    """What the scene that takes from inside the larder leaves of what is there."""
    there = inside(town.at.town, LARDER_MEALS)
    take = next((m for beat in town.catalogue.beats.values() for m in beat.moves if m.takes and m.store == LARDER_MEALS), None)
    if there is None or take is None:
        raise NoNumber("nothing says what is inside")
    return Fraction(there + comes_to(take, Held(there, None)), QUANTITY_SCALE)


NEAR_TREES = StateId("near_trees")
HUNT, FISHING = "hunt_deer", ("fish_all", "fish_some")
POSTS: Mapping[object, str] = {"road": "post_road", "elk": "post_elk", "patch": "post_patch"}
"""The card of the post's first stage, by site."""
BEDS, WORK_PAID = "beds", "value:work_paid="
PAGES, PRICES = ("lost_supper", "lost_mark", "lost_bowl"), ("supper", "mark", "bowl")
NAMED: Mapping[str, Callable[[TownNumbers], Answer]] = {
    "fire_burn_night": _fire_burn_night, "bed_beds": _bed_beds, "pages_gone": _pages_gone, "great_workings": _great_workings,
    "beds_planted": lambda town: Fraction(amount_in(town.at.town.economy, StoreId(BEDS)), QUANTITY_SCALE),
    "meals_eaten_day": lambda town: mouths(town.at.town) * EATS * DAY,
    "meals_made_day": lambda town: town.at.day(MEALS).comes,
    "rest_days_edith": _off_work("edith"), "rest_days_martin": _off_work("martin"), "days_since_post_stage": _post_stage,
    "pack_size": _pack, "map_sheets": _map_sheets,
    "herd_deer": lambda town: (_deer_back if town.facts.holds(Atom(Fact.SEEN, "X1")) else _deer_left)(town), "deer_now": _deer_back, "beds_dead_pool": _pool,
    "near_trees_left": _trees, "fire_meals_saved": _saved,
}
"""One row for each `game:` name that the town works out."""
HEADS: Mapping[str, Callable[[TownNumbers], Answer]] = {
    "eating": lambda town: Fraction(mouths(town.at.town)),
    "town": lambda town: Fraction(sum(who == PLAYER or bool(first(cases, town.facts.holds)) for who, cases in town.catalogue.people.items())),
}
