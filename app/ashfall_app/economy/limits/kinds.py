"""Which kind of rate an effect is, by its own words alone. plan.py sorts a catalogue's by these."""
from collections.abc import Callable, Iterable, Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Card
from ...design.catalogue import Catalogue
from ...design.conditions import Atom, Fact, Join, Op
from ...design.compile.checks_names import atoms
from ...design.effects import CardTarget, CrewTarget, Do, Effect, Meant, Measured, On, Per, PlaceTarget, SkillTarget, StateTarget, StoreTarget
from ...design.facts import KeptFacts
from ...design.ids import WALK_ALONE, EffectId, PlaceId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId, StoreId
from ..hands.hours import HAND_HOURS
from ..nights.jars import in_jars as in_jars
from .later import town_stores

IN_HOURS: Mapping[str, int] = {"hand_hours": 1, "people_days": 24}
"""What a line of the bill takes in hours, each by its hand-hours: a person's day is 24. `crew_days` go with the counts of iv-6, which nothing works out yet."""

CART_DAYS = StoreId("cart_days")
NO_STORE = {HAND_HOURS, StoreId("loads"), StoreId("carry_loads"), CART_DAYS}
"""What a rate names like a store and is hours owed, or room on a cart. Claims (hands/claims.py) and item S1 bring those."""

_GIFTS: Same[tuple[Effect, ...]] = Same()
_OFF: Same[Mapping[EffectId, tuple[Effect, ...]]] = Same()
_LOADED: Same[frozenset[EffectId]] = Same()


NIGHTS_OF_WOOD = StoreId("nights_of_wood")
"""A count of nights, not a store: limits/wood.py takes it out of the dry wood."""
NIGHTS_OF_MEALS = "nights_of_meals"
"""A rate's unit once `of_the_post` has read it: nights of what the post eats, out of its own store (nights/post.py)."""


def of_other_hands(catalogue: Catalogue) -> tuple[Effect, ...]:
    """The rates by which hands that aren't the town's put a card up, so many stages a day."""
    return tuple(e for e in catalogue.effects.values() if e.on is On.SPEED and e.per is Per.DAY and e.unit == "stages")


def of_the_post(effect: Effect) -> Effect:
    """A rate on how many nights the post's meals last, once, as the take of its store that it is."""
    if not (effect.on is On.TIME and effect.per is Per.ONCE and effect.unit == "nights" and effect.scope == "post"):
        return effect
    return replace(effect, on=On.STORE, unit=NIGHTS_OF_MEALS)


TURNS: Mapping[EffectId, int | None] = {EffectId("ii-5/r_jump_5"): 2, EffectId("ii-5/r_jump_7"): 3, EffectId("ii-5/r_jump_9"): 1,
                                        EffectId("ii-5/r_far_packs"): None}
"""The rates that come at a season's turn (pelts.py), and at how many turns, None for every one. Their sheet says the
number in words alone."""
COMB = EffectId("ii-5/r_hair_pelt")
"""The rate that combs each pelt (pelts.py)."""


AMOUNTS = {On.STORE, On.NEED, On.YIELD}
"""The kinds that put something in a store or take it out."""
CAPS = {Per.STANDING, Per.ONCE}
"""A cap that is raised `once` stays up for as long as its `when` holds, as a standing one does."""


def of_the_skill(effect: Effect, cards: Iterable[Card]) -> Effect:
    """A rate on pace that names a skill and no card, as the pace of every job that goes by that skill, but a lesson (EN116), which
    takes as long at any pace. A scope other than a crew says it is of something else, and `meant` that it is a speed of another kind."""
    skills = {t.skill for t in effect.reaches if isinstance(t, SkillTarget)}
    crews = bool(effect.within) and all(isinstance(t, CrewTarget) for t in effect.within)
    if not skills or paced_cards(effect) or effect.meant or effect.scope is not None and not crews:
        return effect
    jobs = tuple(CardTarget(c.id) for c in cards if not c.lesson and any(case.value in skills for case in c.skill))
    return replace(effect, reaches=jobs, within=())


def of_the_work(effect: Effect) -> Effect:
    """So many times the work that jobs want is, with the same hands, that much less of their pace."""
    if effect.meant is not Meant.WORK or effect.op is not Do.TIMES or not isinstance(effect.amount, Fraction):
        return effect
    return replace(effect, on=On.SPEED, amount=1 / effect.amount, meant=None)


def paced_cards(effect: Effect) -> tuple[CardId, ...]:
    """The cards that a rate on pace names: those it reaches, else those it is within, when it reaches the skill or the store."""
    return tuple(t.card for t in effect.reaches if isinstance(t, CardTarget)) or tuple(t.card for t in effect.within if isinstance(t, CardTarget))


def an_hour_set(effect: Effect, catalogue: Catalogue) -> Effect:
    """So many of a store an hour of work, set: a figure of the card that it names, which hands/gives.py works like any other. The
    store is the one it reaches, else, where it reaches a skill, the first thing the card makes."""
    if effect.on is not On.SPEED or effect.op is not Do.SET or not (effect.unit or "").endswith("per_hand_hour"):
        return effect
    named = (catalogue.cards.get(card) for card in paced_cards(effect))
    stores = tuple(t for t in effect.reaches if isinstance(t, StoreTarget)) or tuple(
        StoreTarget(card.standing.makes[0][0]) for card in named if card and card.standing)
    return replace(effect, on=On.YIELD, per=Per.STANDING, unit=None, reaches=stores) if paced_cards(effect) else effect


def paces(effect: Effect) -> bool:
    """So many times the pace of the work of the cards it names, by hand or with a party that is out. One that goes by how many
    there are of something is not this."""
    return (effect.on is On.SPEED and effect.op is Do.TIMES and isinstance(effect.amount, Fraction)
            and not effect.each and bool(paced_cards(effect)))


def by_pace(rates: Iterable[Effect]) -> dict[CardId, tuple[Effect, ...]]:
    """Those of them that pace a card's work, by card."""
    out: dict[CardId, tuple[Effect, ...]] = {}
    for rate in filter(paces, rates):
        for card in paced_cards(rate):
            out[card] = (*out.get(card, ()), rate)
    return out


def fires(effect: Effect) -> bool:
    """It is `once`, or `each` time a card finishes, or for each thing a standing card uses or makes. Any other waits for something
    that no card does, such as a raid or a state's count going up."""
    if set(town_stores(effect)) & NO_STORE or effect.out_of is not None and effect.per is not Per.ONCE or effect.after is not None:
        return False
    if effect.per is Per.EACH:
        return bool(effect.each) and all(isinstance(t, CardTarget) for t in effect.each)
    return effect.per is Per.ONCE or effect.per is Per.USED and bool(effect.each) and all(isinstance(t, StoreTarget) for t in effect.each)


def by_lots(effect: Effect) -> bool:
    """What comes in whole lots once in seven dawns (nights/weekly.py): a rate by the week `for` a state, which says how many."""
    return effect.per is Per.WEEK and effect.on is On.STORE and any(isinstance(t, StateTarget) for t in effect.each)


def by_store(rates: Iterable[Effect]) -> dict[StoreId, tuple[Effect, ...]]:
    """By each store that they reach, in their order."""
    out: dict[StoreId, tuple[Effect, ...]] = {}
    for rate in rates:
        for store in town_stores(rate):
            out[store] = (*out.get(store, ()), rate)
    return out


def starts(effect: Effect) -> bool:
    """What the town's store holds as its count begins. One with a scope is of some other place's store."""
    return effect.on is On.STORE and effect.op is Do.SET and effect.per is Per.ONCE and effect.scope is None and effect.unit is None


def none_comes_back(effect: Effect) -> bool:
    """A scoped store set to none, once: nothing comes back from there, and what a card took stays taken."""
    return effect.on is On.STORE and effect.op is Do.SET and effect.per is Per.ONCE and effect.scope is not None and effect.amount == 0


def shares_in(share: Effect, rate: Effect) -> bool:
    """A yield by the day multiplies what a rate brings into a store that both reach, where both name the same scope."""
    return ((rate.on is On.STORE or share.id in (HER_SHARE, FROSTED) and rate.on is On.YIELD) and rate.op is Do.ADD and bool(set(share.within) & set(rate.within))
            and bool(set(town_stores(share)) & set(town_stores(rate))))


HER_SHARE = EffectId("ii-2/r_site_patch_share")
FROSTED = EffectId("ii-6/r_frost_beds")
"""A season's share of what some beds bear. The beds are those of the cards that its state is worked out from."""


def multiplies(by: Effect, effect: Effect, store: StoreId) -> bool:
    """One without `cuts`: a need is multiplied by every rate that reaches the store, but for one with a scope the need isn't in,
    and one that leaves it alone (EN127). What a rate brings in is multiplied by the yields that share its scope (iii-2/r_cage_unfed)."""
    if by.cuts or StoreTarget(store) not in by.reaches or effect.id in by.skips:
        return False
    if by.on is On.NEED:
        return effect.on is On.NEED and (not by.within or bool(set(by.within) & set(effect.within)))
    return shares_in(by, effect)


SICK = frozenset(map(EffectId, ("ii-4/r_sick_two", "ii-4/r_sick_one", "iii-8/r_sick_none")))
"""How many are sick at a time and do no work: that many days, held out of the town's."""
OPEN_MEALS = EffectId("ii-4/r_open_meals")


def by_the_day(effect: Effect) -> Effect:
    """The sick as the claim on the town's hours that they are, and the meals lost in the open as what multiplies every need of meals."""
    if effect.id in SICK:
        return replace(effect, on=On.NEED, per=Per.DAY)
    if effect.id != OPEN_MEALS:
        return effect
    assert isinstance(effect.amount, Fraction)
    return replace(effect, op=Do.TIMES, unit=None, amount=1 + effect.amount / 100)


def her_share_off(effect: Effect) -> Effect:
    """The sheets give the part of what is burned at the post that is Marian's. What the town has of it is the rest."""
    if effect.id != HER_SHARE:
        return effect
    assert isinstance(effect.amount, Fraction)
    return replace(effect, on=On.YIELD, op=Do.TIMES, per=Per.DAY, unit=None, amount=1 - effect.amount)


def brought_home(effect: Effect, catalogue: Catalogue) -> Effect:
    """What a run of a card priced in points brings home of a store, as the pay it is: into the store each time the card finishes."""
    priced = any(isinstance(t, CardTarget) and t.card in catalogue.priced_in_points for t in effect.reaches)
    if not (priced and effect.on is On.YIELD and effect.op is Do.SET and any(isinstance(w, StoreTarget) for w in effect.within)):
        return effect
    return replace(effect, on=On.STORE, op=Do.ADD, reaches=effect.within, within=())


POST_SAVED = EffectId("iii-4/r_at_post")
SAVED_BY = {EffectId("iii-4/r_at_forge"): "fed_forge", EffectId("iii-4/r_at_gallery"): "fed_gallery", POST_SAVED: "fed_post"}
"""What the working saves where it stands, by the state that says what it reaches there."""


def frost_off(effect: Effect, catalogue: Catalogue) -> Effect:
    """What the frost leaves of the yields by the day of the new beds, while its `when` holds."""
    if effect.id != FROSTED:
        return effect
    assert isinstance(effect.amount, Fraction)
    rules = (catalogue.states[w.state].rule or () for w in effect.within if isinstance(w, StateTarget))
    cards = dict.fromkeys(CardId(a.name) for rule in rules for case in rule for a in atoms(case.when) if a.fact is Fact.DONE)
    return replace(effect, on=On.YIELD, op=Do.TIMES, per=Per.DAY, unit=None, amount=1 - effect.amount, within=tuple(CardTarget(c) for c in cards))


AT_BEDS = frozenset(map(EffectId, ("iii-4/r_at_beds", "iii-4/r_at_beds_tired", "iii-4/r_tired_ash")))


def warms(effect: Effect) -> bool:
    """Multiplies what a warmed bed yields."""
    return effect.on is On.YIELD and effect.op is Do.TIMES and PlaceTarget(PlaceId("game:beds")) in effect.within


def reached(effect: Effect) -> tuple[Effect, ...]:
    """A saving before the lists, as far as the working reaches the place (761, 779): all of it while it gets the whole need, half
    while it gets the lesser. The post's is a share of its fire's need, so there it multiplies what is left of that."""
    if effect.id in AT_BEDS:  # EN115: only the whole need warms a bed; the lesser keeps the frost off.
        return (replace(effect, when=Join(True, (effect.when, Atom(Fact.STATE, "fed_beds", Op.IS, "whole")))),)
    state = SAVED_BY.get(effect.id)
    if state is None:
        return (effect,)
    assert isinstance(effect.amount, Fraction)
    share = effect.on is On.NEED
    return tuple(replace(effect, id=EffectId(f"{effect.id}@{gets}"), when=Join(True, (effect.when, Atom(Fact.STATE, state, Op.IS, gets))),
                         **({"op": Do.TIMES, "unit": None, "amount": 1 - effect.amount * part} if share else {"amount": effect.amount * part}))
                 for gets, part in (("whole", 1), ("lesser", Fraction(1, 2))))


def counted(effect: Effect) -> bool:
    """False: it goes by a count, or by a part of what each section holds, that nothing works out yet."""
    return effect.unit in (None, *IN_HOURS) and not any(isinstance(t, Measured) for t in effect.each)


def spoils(effect: Effect) -> bool:
    """A part of what is there, lost by the day or night, or once a season. A season's part of anything but a place's stores, such as
    what some beds bear, is something else."""
    by_season = effect.per is Per.SEASON and bool(town_stores(effect)) and all(isinstance(w, PlaceTarget) for w in effect.within)
    return effect.unit == "fraction" and effect.on in (On.STORE, On.NEED) and (effect.per in (Per.DAY, Per.NIGHT) or by_season)


def fewer_fed(effect: Effect) -> bool:
    """A walk made alone takes the food of so many walkers fewer (ii-7/r_way_alone_save)."""
    return effect.on is On.NEED and effect.op is Do.TAKE and effect.unit == "people" and effect.scope == WALK_ALONE


def is_gift(e: Effect) -> bool:
    """What somebody gives a place of what it needs, for nothing, so that the town doesn't (655 D)."""
    return (e.on is On.NEED and e.op is Do.TAKE and e.per is Per.DAY and e.unit is None and isinstance(e.amount, Fraction)
            and any(isinstance(w, PlaceTarget) for w in e.within))


def loaded(catalogue: Catalogue) -> frozenset[EffectId]:
    """The rates that are a cart's load: each acts only through its cart (657 B)."""
    return _LOADED.of(catalogue, lambda: frozenset(e.load.rate for e in catalogue.effects.values() if e.load))


def off_loads(catalogue: Catalogue) -> Mapping[EffectId, tuple[Effect, ...]]:
    """By each of a card's pays, the needs that take from every load of it what that pay brings (841). They act inside the pay, so
    that they never take what the town had."""
    def made() -> Mapping[EffectId, tuple[Effect, ...]]:
        needs = [e for e in catalogue.effects.values() if e.on is On.NEED and e.per is Per.EACH and not e.at_end]
        found = {pay.id: tuple(e for e in needs if CardTarget(card.id) in e.each and set(town_stores(e)) & set(town_stores(pay)))
                 for card in catalogue.cards.values() for pay, _ in card.pays}
        return {pay: takes for pay, takes in found.items() if takes}
    return _OFF.of(catalogue, made)


def less_given(catalogue: Catalogue, need: Effect, moves: Iterable[tuple[StoreId, Fraction]],
               acting: Callable[[Effect], bool]) -> tuple[tuple[StoreId, Fraction], ...]:
    """What goes to a place, less what is given of it that day: never below none (655 D)."""
    if need.on is not On.NEED or not need.within:
        return tuple(moves)
    gifts = _GIFTS.of(catalogue, lambda: tuple(e for e in catalogue.effects.values() if is_gift(e)))
    given = [(g, g.amount) for g in gifts if isinstance(g.amount, Fraction) and g.within == need.within and acting(g)]
    return tuple((store, min(Fraction(0), n + sum((a for g, a in given if StoreTarget(store) in g.reaches), Fraction(0))) if n < 0 else n)
                 for store, n in moves)


STEP_LAMP, STEP_HOURS = EffectId("iii-9/r_green_lamp"), 3
"""The lamp over the step, and what it burns of an evening (EN123)."""
SOMEBODY_OUT = "somebody_out"
"""A tally: the last dusk that found somebody out on a job or on the road."""
WEDDING_EVENING = Atom(Fact.DAYS, "wedding", Op.UNDER, 1)


def a_night(effect: Effect) -> Effect:
    """The step lamp's rate is by the hour in the sheets, and a night takes its three hours as it takes any other lamp's."""
    if effect.id != STEP_LAMP:
        return effect
    assert isinstance(effect.amount, Fraction)
    return replace(effect, per=Per.NIGHT, amount=effect.amount * STEP_HOURS)


def stays_dark(effect: Effect, facts: KeptFacts, tallies: Mapping[str, int], dusk: int) -> bool:
    """Tonight isn't one of the step lamp's."""
    return effect.id == STEP_LAMP and tallies.get(SOMEBODY_OUT) != dusk and not facts.holds(WEDDING_EVENING)
