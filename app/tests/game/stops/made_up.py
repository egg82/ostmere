"""Made-up towns from a seed: a player who cooks by turns, and a few of the things that read an amount, each at a mark that the rounds pass."""
from collections.abc import Callable
from dataclasses import replace
from fractions import Fraction
from random import Random

from ashfall_app.design.cards import Card
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Op
from ashfall_app.design.effects import Do, Effect, On, Per, SkillTarget
from ashfall_app.design.ids import EffectId, PersonId, PlaceId, StateId
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.design.parts.kept import Holder
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy.measures import FULL, WEEK
from ashfall_app.economy.state import AmountMark, CardState, Day, Economy, Hurt, Ill, Load, MixRule, OnStore, QueuedTap, Rule, ShareMark, Trip
from ashfall_app.economy.state import Case as Sick
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import units
from tests.economy.small import line, rate, small
from tests.game.stops.cooking import CHOP, FORAGING, POT, Made, begun, each_pot, mix, pot

type After = Callable[[Economy], Economy]
LATE = 8 * 24 * 3600
"""A save has gone on for so long, so that a store can have been full for a week."""


class Town:
    def __init__(self, seed: int) -> None:
        self.roll = Random(seed)
        self.effects: list[Effect] = []
        self.levels: dict[StateId, StateDef] = {}
        self.stores = {"broth": self.roll.randint(0, 60), "wood": self.roll.randint(0, 20)}
        self.inputs = {"roots": self.roll.choice((1, 3, 5))}
        self.cards: list[Card] = [CHOP]
        self.rules: list[Rule] = []
        self.after: list[After] = []
        self.pot: Callable[[Card], Card] = lambda card: card
        self.dig = line("dig", {"roots": 720})

    def reads(self, when: Condition) -> None:
        """Something burns by it, so that it shows."""
        self.effects.append(rate(f"burn{len(self.effects)}", On.STORE, "ash", self.roll.choice((30, 60)), when=when))

    def level(self, measures: Measures, of: str, at: Fraction) -> None:
        state, less = StateId(f"level{len(self.levels)}"), self.roll.random() < 0.5
        self.levels[state] = StateDef(state, StateKind.FLAG, (), None, None, measured=True, level=Level(measures, of, less, at, None))
        self.reads(Atom(Fact.STATE, state))


def of_store(town: Town) -> None:
    town.level(Measures.STORE, town.roll.choice(("broth", "roots", "wood")), Fraction(town.roll.randint(1, 80)))


def of_skill(town: Town) -> None:
    size = town.roll.choice((Fraction(1, 4), Fraction(1, 2)))
    town.effects.append(Effect(EffectId("top"), On.TOP, "foraging", Do.ADD, Fraction(3), Per.ONCE, None, (SkillTarget(FORAGING),), (), ALWAYS, sized_hh=size))
    town.dig = replace(town.dig, skill=(Case(ALWAYS, FORAGING),))
    if town.roll.random() < 0.7:
        town.level(Measures.PRACTICE, "foraging", Fraction(town.roll.randint(1, 9), 60))


def of_rule(town: Town) -> None:
    store, over = StoreId(town.roll.choice(("broth", "roots"))), town.roll.random() < 0.5
    at, until = sorted(town.roll.sample(range(1, 70), 2), reverse=over)
    marks = (ShareMark(at * 100), ShareMark(until * 100)) if town.roll.random() < 0.3 else (AmountMark(units(at)), AmountMark(units(until)))
    beside = OnStore(StoreId("wood"), not over, AmountMark(units(until)), AmountMark(units(at)))
    town.rules.append(MixRule(OnStore(store, over, *marks), MixId("chop"), beside if (at + until) % 2 else None))


def of_cap(town: Town) -> None:
    store = town.roll.choice(("broth", "roots", "wood", "ash"))
    town.effects.append(rate(f"cap_{store}", On.CAP, store, town.roll.randint(2, 60), Per.STANDING, Do.SET))


def of_need(town: Town) -> None:
    """More is asked of a store than comes in, or as much."""
    town.effects.append(rate(f"ask{len(town.effects)}", town.roll.choice((On.NEED, On.STORE)), town.roll.choice(("broth", "wood")), 0, unit=None))
    asked = town.effects.pop()
    amount = town.roll.choice((60, 600, 1326, 3000))
    town.effects.append(replace(asked, amount=Fraction(amount if asked.on is On.NEED else -amount)))


def of_floor(town: Town) -> None:
    town.effects.append(rate("least", On.FLOOR, town.roll.choice(("roots", "broth", "salt")), town.roll.randint(1, 12), Per.STANDING, Do.SET))


def of_input(town: Town) -> None:
    store = town.roll.choice(("salt", "broth", "wood"))
    town.inputs[store] = town.roll.choice((1, 2))
    town.stores[store] = town.roll.randint(5, 60)


def of_worker(town: Town) -> None:
    town.cards.append(line("saw", {town.roll.choice(("ash", "wood")): town.roll.choice((1, 60))}, {town.roll.choice(("broth", "roots")): town.roll.choice((1, 3))}))


def of_cellar(town: Town) -> None:
    town.effects.append(replace(rate("cellar", On.CAP, "meat", 48, Per.STANDING, Do.SET), held_in=Holder.CELLAR))
    town.effects += [each_pot(town.roll.choice(("meat", "smoked_strips")), town.roll.randint(1, 5))]
    town.stores |= {"meat": town.roll.randint(30, 50), "smoked_strips": town.roll.randint(30, 50)}


def of_heap(town: Town) -> None:
    store = town.roll.choice(("meals", "heap", "near_roots"))
    town.effects.append(rate(f"gives_{store}", On.STORE, store, town.roll.choice((1, 60))))


def of_stage(town: Town) -> None:
    """How many pots there have been is read."""
    many, roll = town.roll.randint(3, 30), town.roll.random()
    if roll < 0.3:
        town.reads(Atom(Fact.STAGE, "pot", Op.AT_LEAST, many))
    elif roll < 0.5:
        town.pot = lambda card: replace(card, stages=many)
    elif roll < 0.7:
        town.pot = lambda card: replace(card, needs={many: Atom(Fact.SEEN, "never")})
    else:
        town.after.append(lambda economy: replace(economy, orders=replace(economy.orders, queue=(QueuedTap(POT, times=many),))))


def of_time(town: Town) -> None:
    """Something is up at a second of its own."""
    at, roll = LATE + town.roll.randint(100, 700), town.roll.randint(0, 5)
    hurt = Hurt(PersonId("m0"), EffectId("fall"), 0, at if roll == 0 else 1, at + (99_999 if roll == 0 else 0), up=roll == 1)
    away = {CardId("walk"): CardState(ends=at, trip=Trip((PersonId("m0"),), (), 0, at, {}))}
    match roll:
        case 0 | 1:
            town.after.append(lambda economy: replace(economy, hurts=(hurt,)))
        case 2:
            town.after.append(lambda economy: replace(economy, cases=(Sick(Ill.FEVER, PersonId("m0"), at),)))
        case 3:
            town.after.append(lambda economy: replace(economy, loads=(Load(PlaceId("town"), StoreId("wood"), units(9), 0, at),)))
        case 4:
            town.cards.append(replace(line("walk", {}), standing=None, stages=2))
            town.after.append(lambda economy: replace(economy, cards={**economy.cards, **away}))
        case _:
            town.stores["ash"] = 36
            town.after.append(lambda economy: replace(economy, tallies={**economy.tallies, FULL + "ash": at - WEEK}))
            town.reads(Atom(Fact.STATE, "store_week"))


KINDS = (of_store, of_skill, of_rule, of_cap, of_need, of_floor, of_input, of_worker, of_cellar, of_heap, of_stage, of_time)


def made_up(seed: int) -> Made:
    town = Town(seed)
    for add in town.roll.sample(KINDS, town.roll.randint(1, 4)):
        add(town)
    stores = tuple(sorted({"roots", "ash", *town.stores, *town.inputs}))
    made = small(each_pot("broth", town.roll.choice((1, 7))), *town.effects, cards=(town.pot(pot(town.inputs)), town.dig, *town.cards), stores=stores,
                 counts=("store_week",), mouths=1)
    made = replace(made, states={**made.states, **town.levels})
    save = begun(made, *town.rules, first_dawn=LATE + 43_200 + town.roll.choice((401, 9_999)), **town.stores)
    economy = save.economy
    economy = replace(economy, time=LATE, stores={s: Segment(LATE, x.start_value, 0) for s, x in economy.stores.items()},
                      mixes=(*economy.mixes, mix("saw", saw=10_000)),
                      days={**economy.days, PersonId("m0"): Day(MixId("saw" if any(c.id == "saw" for c in town.cards) else "chop"))})
    for change in town.after:
        economy = change(economy)
    return made, replace(save, economy=economy)
