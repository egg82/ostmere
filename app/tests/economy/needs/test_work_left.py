"""The hours of work that the town has left in it (needs.jsonl, `worked`): being away is the same as staying while they run out and come back,
with somebody hurt or new in between, and a save that says nothing of them is of a town at rest."""
from collections.abc import Iterator
from dataclasses import replace
from fractions import Fraction
from itertools import pairwise

from ashfall_app.design.cards import Standing
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Op
from ashfall_app.design.effects import On
from ashfall_app.design.ids import PLAYER, EffectId, PersonId
from ashfall_app.design.parts.town_needs import Gives, Meets, NeedOn, TownNeed, WorkedOut
from ashfall_app.economy.needs.pool import rested_at
from ashfall_app.economy.needs.town import LEFT, RESTED, has_left, slower, worked_out
from ashfall_app.economy.state import Hurt
from tests.economy.hands.test_hands import mix, town
from tests.economy.small import OPEN, Played, card, line, rate, small, through
from tests.economy.test_empty_stores import HOUR

TIRED = TownNeed("tired", (NeedOn(WorkedOut(Fraction(12)), Fraction(20), ALWAYS),), ())
RESTS = Standing((), (), None, None, None, meets=Meets("tired", (Gives(Fraction(24), ALWAYS, (EffectId("camp"),)), Gives(Fraction(12), ALWAYS))))
HURT_AT, UP_AT, CAME_AT, END = 5 * HOUR + 7, 17 * HOUR + 11, 23 * HOUR + 13, 60 * HOUR


def made() -> Catalogue:
    found = small(rate("camp", On.NEED, "dry_wood", 1), cards=(line("dig", {"stone": 1}), card("rest", standing=RESTS)), mouths=2)
    comes = (Case(Atom(Fact.STATE, "came", Op.TRUE), True),)
    return replace(found, town_needs=(TIRED,), people={**found.people, PersonId("m2"): comes})


def begun() -> Played:
    return town(made(), mix("digging", dig=10_000), mix("resting", rest=10_000),
                days={"m0": "digging", "m1": "digging", "m2": "digging", PLAYER: "resting"}, dry_wood=30)


def stays(every: int) -> Iterator[Played]:
    """What happens at the three times is the same however often somebody looks."""
    now, facts = begun(), {**OPEN}
    for since, to in pairwise((0, HURT_AT, UP_AT, CAME_AT, END)):
        for stop in (*range(since + every, to, every), to):
            yield through(now, stop)
            now = Played(now.economy, made(), facts)
        hurts = (Hurt(PersonId("m1"), EffectId("fell"), to, END, END),) if to == HURT_AT else ()
        if to == CAME_AT:
            facts = {**facts, (Fact.STATE, "came"): True}
        now = Played(replace(now.economy, hurts=hurts), made(), facts)
    now.now()
    yield now


def test_away_is_the_same_as_staying() -> None:
    *_, whole = stays(END)
    seen = list(stays(977))
    assert seen[-1].economy == whole.economy
    felt = [slower(there.now().town) for there in seen]
    assert sum(a != b for a, b in pairwise(felt)) >= 3 and set(felt) == {0, 20}, "it runs out, fills and runs out again"


def test_a_save_that_says_nothing_of_it_is_of_a_town_at_rest() -> None:
    now = begun().now().town
    assert not now.economy.tallies.keys() & {"left_in:tired", "need:tired:0"}
    assert has_left(now, TIRED) == RESTED and slower(now) == 0


def test_the_instant_said_is_the_one_it_ends_at() -> None:
    at_rest = begun()
    spent = Played(replace(at_rest.economy, tallies={LEFT + "tired": 0}), made(), {**OPEN})
    at = spent.now()
    said = rested_at(at, *worked_out(at.town)[0])
    assert said is not None
    on = Played(at.town.economy, made(), {**OPEN})
    assert slower(through(on, said - 1).now().town) == 20 and slower(through(on, said).now().town) == 0
