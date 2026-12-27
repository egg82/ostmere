"""Who is on a crew (882 to 884, 959, 962): whoever the player has put elsewhere does none of its work and owes none of its claims."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByCrew, Crew, Member
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import CrewTarget, Do, Effect, On, Per, PersonTarget
from ashfall_app.design.ids import PLAYER, CrewId, EffectId, PersonId, StretchId
from ashfall_app.economy.hands.people import Folk, hands_now
from ashfall_app.economy.loop import Asks
from ashfall_app.economy.placing.town_mixes import FIRST
from ashfall_app.economy.state import CardShare, CardState, Claim, Day, Mix, Segment
from ashfall_app.engine.core.ids import CardId, MixId
from tests.economy.small import HOUR, OPEN, Played, card, line, small, there, went
from tests.economy.towns import holding

ANN, BOB, STONE, WOOD, OWN = PersonId("nest"), PersonId("piers"), CrewId("stone"), CrewId("wood"), MixId("own")
CARVE, QUARRY = line("carve", {"spoons": 1}), replace(line("ore", {"nails": 1}), doer=ByCrew(CrewTarget(STONE)))
WALLS = replace(card("walls"), doer=ByCrew(CrewTarget(STONE)), work_hh=(Case(ALWAYS, Fraction(800)),))
OWED = Claim(EffectId("owed"), STONE, Segment(0, 0, 0), 24 * HOUR)
MEMBERS = tuple(Member(PersonTarget(who), ALWAYS) for who in (ANN, BOB))
STONES = Crew(STONE, ALWAYS, None, MEMBERS, 2, (), StretchId("i-0"), open=True)
MIND = Effect(EffectId("mind"), On.SHARE, "stone", Do.TAKE, Fraction(6), Per.DAY, None, (CrewTarget(STONE),), unit="hand_hours")
type Put = tuple[Mapping[PersonId, CrewId], Mapping[PersonId | CrewId, Day]]
TOWN: Put = ({ANN: FIRST, BOB: FIRST}, {})
SECOND: Put = ({ANN: WOOD, BOB: WOOD}, {})
THEIR_OWN: Put = ({}, {ANN: Day(OWN), BOB: Day(OWN)})


def played(put: Put = ({}, {}), claims: tuple[Claim, ...] = (), stone: Crew = STONES, others: tuple[PersonId, ...] = ()) -> Played:
    """A crew of two with a standing job and a build under way."""
    made = replace(small(MIND, cards=(CARVE, QUARRY, WALLS), stores=("spoons", "nails")),
                   people={p: (Case(ALWAYS, True),) for p in (ANN, BOB, *others)},
                   crews=(stone, replace(STONES, crew=WOOD)))
    mix = Mix(OWN, "own", (CardShare(CARVE.id, 10_000),))
    return Played(replace(holding(), mixes=(mix,), placed=put[0], days=put[1], claims=claims, cards={WALLS.id: CardState(work=Segment(0, 0, 0))}),
                  made, OPEN, Asks(hands_now))


def day_of(put: Put, claims: tuple[Claim, ...] = (), stone: Crew = STONES) -> tuple[Fraction, int, int]:
    """After a day: what the standing job made, the build's work and what is left on the claim's row."""
    after = went(played(put, claims, stone), 24).economy
    work = after.cards[CardId("walls")].work
    return there(after, "nails") if "nails" in after.stores else Fraction(0), work.start_value if work else 0, sum(c.work.start_value for c in after.claims)


def test_a_crew_nobody_left_is_as_one_never_touched() -> None:
    never = day_of(({}, {}))
    assert never[0] > 0 and never[1] > 0
    story_gave = replace(Day(OWN), given=True)
    held: tuple[tuple[Put, Crew], ...] = ((({ANN: STONE, BOB: STONE}, {}), STONES), (TOWN, replace(STONES, open=False)),
                                          (TOWN, replace(STONES, hold=(ANN, BOB))), (({}, {ANN: story_gave}), STONES))
    for put, stone in held:
        assert day_of(put, stone=stone) == never, (put, stone)


@pytest.mark.parametrize("put", [TOWN, SECOND, THEIR_OWN])
def test_whoever_left_does_and_owes_nothing(put: Put) -> None:
    owes = (OWED,)
    placed, days = put
    one = {who: at for who, at in placed.items() if who == ANN}, {who: day for who, day in days.items() if who == ANN}
    folk = Folk(played(one, owes).now().town)
    assert folk.on[STONE] == (BOB,) and folk.heads(STONE) == 1 and not folk.claims_of(ANN) and folk.claims_of(BOB)
    folk = Folk(played(put, owes).now().town)
    assert folk.named[STONE] == (ANN, BOB) and folk.heads(STONE) == 0 and QUARRY.id not in folk.for_all and WALLS.id in folk.for_all
    made, _, worked = day_of(put, owes)
    assert (made, worked) == (0, 0)
    assert [c.done_at for c in went(played(put, owes), 24).economy.claims] == [None]


def test_a_daily_claim_on_a_crew_nobody_is_on_falls_on_somebody_else() -> None:
    cat, dan = PersonId("cat"), PersonId("dan")

    def minding(put: Put, *others: PersonId) -> dict[PersonId, Fraction]:
        folk = Folk(played(put, others=others).now().town)
        return {who: parts[0].of_day * 24 for who in folk.here if (parts := folk.claims_of(who))}

    assert minding(({ANN: FIRST}, {}), cat, dan) == {BOB: 6}
    assert minding(TOWN, cat, dan) == {cat: 3, dan: 3}
    assert minding((TOWN[0], {cat: Day(OWN)}), cat, dan) == {cat: 3, dan: 3}
    assert minding((TOWN[0], {cat: Day(OWN)}), cat, dan, PersonId("eve")) == {dan: 3, PersonId("eve"): 3}
    assert minding(({ANN: FIRST}, {}), cat) == {BOB: 6}
    assert minding(TOWN, cat) == {cat: 3, PLAYER: 3}
    assert minding(TOWN) == {PLAYER: 6}
