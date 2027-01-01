"""Who works on what (EN52, EN53, EN81, EN97), each on one small town read at one instant."""
from collections.abc import Iterator, Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Bent, ByCrew, ByParty, Card, Crew, Member
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Name, Op, Value
from ashfall_app.design.effects import CrewTarget, Do, Effect, On as Acts, Per, PersonTarget
from ashfall_app.design.ids import PLAYER, CrewId, EffectId, PersonId, StretchId
from ashfall_app.economy.hands.bar import bar_of
from ashfall_app.economy.hands.mixes import runs
from ashfall_app.economy.state import AmountMark, CardShare, CardState, Day, Economy, Mix, MixRule, MixShare, OnStore, Otherwise, Trip
from ashfall_app.engine.core.ids import CardId, MixId, SkillId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import units
from tests.economy.small import OPEN, Played, card, line, small, there, through, went
from tests.economy.towns import holding

ANN, BO = PersonId("m0"), PersonId("m1")
WOOD, WALLS = CrewId("wood"), CrewId("walls")
HOUR = 3600
type On = dict[PersonId, dict[CardId, Fraction]]


def gone(name: str, fact: str) -> Card:
    made = line(name, {"stone": 1})
    assert made.standing
    return replace(made, standing=replace(made.standing, retired_by=Atom(Fact.SEEN, fact, Op.TRUE)))


def placed(name: str, state: str) -> Card:
    """Another job takes its place once the player has set that."""
    made = gone(name, state)
    assert made.standing
    return replace(made, standing=replace(made.standing, retired_by=Atom(Fact.STATE, state, Op.TRUE), share_to=(Case(ALWAYS, CardId("dig")),)))


def of_crew(made: Card, crew: CrewId, slots: int | None = None) -> Card:
    return replace(made, doer=ByCrew(CrewTarget(crew), slots))


def job(name: str, hours: int = 100) -> Card:
    return replace(card(name), work_hh=(Case(ALWAYS, Fraction(hours)),))


DIG, CUT, POT = line("dig", {"stone": 1}), line("cut", {"wood": 1}), line("pot", {"meals": 1}, {"roots": 2})


def crewed(made: Catalogue, *crews: tuple[CrewId, tuple[PersonId, ...]]) -> Catalogue:
    return replace(made, crews=tuple(
        Crew(c, ALWAYS, None, tuple(Member(PersonTarget(who), ALWAYS) for who in people), None, (), StretchId("one")) for c, people in crews))


def mix(name: str, **parts: int) -> Mix:
    return Mix(MixId(name), name, tuple(CardShare(CardId(c), bp) for c, bp in parts.items()))


def town(made: Catalogue, *mixes: Mix, days: Mapping[str, Day | str] | None = None, facts: Mapping[Name, Value] = OPEN,
         under_way: tuple[str, ...] = (), **stores: int) -> Played:
    """Nobody is put to work by the test: who works is what the save says."""
    given = {PersonId(who): day if isinstance(day, Day) else Day(MixId(day)) for who, day in (days or {}).items()}
    cards = {CardId(c): CardState(work=Segment(0, 0, 0)) for c in under_way}
    return Played(replace(holding(**stores), mixes=mixes, days=given, cards=cards), made, facts)


def on(loop: Played) -> On:
    return {who: dict(cards) for who, cards in loop.now().table.each.items()}


def test_the_hands_are_the_people_in_town() -> None:
    """EN52. One of two has gone out on a job that takes time, and nobody has asked the player for anything."""
    loop = town(small(cards=(DIG, card("walk")), mouths=2))
    assert on(loop) == {"m0": {"dig": 1}, "m1": {"dig": 1}}
    trip = Trip((BO,), (), 0, 0, {})
    loop.economy = replace(loop.economy, cards={CardId("walk"): CardState(work=Segment(0, 0, 0), ends=9 * HOUR, trip=trip)})
    assert on(loop) == {"m0": {"dig": 1}}


def test_a_share_that_adds_up_to_less_than_the_whole_leaves_the_rest_idle() -> None:
    """EN53, with a mix inside a mix. Half of `inner`'s time is idle."""
    outer = Mix(MixId("outer"), "outer", (CardShare(CardId("dig"), 4000), MixShare(MixId("inner"), 5000)))
    loop = town(small(cards=(DIG, CUT), mouths=1), outer, mix("inner", cut=5000), days={"m0": "outer", PLAYER: "inner"})
    assert on(loop) == {"m0": {"dig": Fraction(2, 5), "cut": Fraction(1, 4)}, PLAYER: {"cut": Fraction(1, 2)}}


def test_a_mix_inside_itself_ends() -> None:
    looped = Mix(MixId("a"), "a", (CardShare(CardId("dig"), 5000), MixShare(MixId("a"), 5000)))
    assert on(town(small(cards=(DIG,), mouths=1), looped, days={PLAYER: "a"}))[PLAYER] == {"dig": Fraction(1, 2)}


def test_a_mix_that_several_hold_is_gone_through_once() -> None:
    """Two mixes a layer that each hold both of the layer below: the ways to the lowest double with every layer."""
    gone_through = list[int]()

    class Parts(tuple[CardShare | MixShare, ...]):
        def __iter__(self) -> Iterator[CardShare | MixShare]:
            gone_through.append(1)
            return super().__iter__()

    lowest = [Mix(MixId(f"{side}0"), "", Parts((CardShare(CardId("dig"), 10_000),))) for side in "ab"]
    held = [Mix(MixId(f"{side}{n}"), "", Parts(MixShare(MixId(f"{low}{n - 1}"), 4000) for low in "ab")) for n in range(1, 13) for side in "ab"]
    assert on(town(small(cards=(DIG,), mouths=1), *lowest, *held, days={PLAYER: "a12"}))[PLAYER] == {"dig": Fraction(4, 5) ** 12}
    assert 0 < len(gone_through) < 20 * len([*lowest, *held])


def test_with_nothing_of_their_own_that_can_run_they_work_the_towns_cards() -> None:
    """EN81. The card is shut, and opens again."""
    shut: Condition = Atom(Fact.SEEN, "gate", Op.TRUE)
    made = small(cards=(replace(DIG, when=shut), CUT, POT), mouths=1)
    days = {"m0": Day(MixId("own"), given=True), PLAYER: "own"}
    assert on(town(made, mix("own", dig=10_000), days=days, roots=50)) == {"m0": {"cut": Fraction(1, 2), "pot": Fraction(1, 2)}}
    opened = town(made, mix("own", dig=10_000), days=days, facts={**OPEN, (Fact.SEEN, "gate"): True}, roots=50)
    assert on(opened) == {"m0": {"dig": 1}, PLAYER: {"dig": 1}}


def test_a_dry_card_in_the_storys_mix_gives_its_hands_to_the_town_but_the_players_stand_idle() -> None:
    days = {"m0": Day(MixId("own"), given=True), PLAYER: "own"}
    assert on(town(small(cards=(DIG, POT), mouths=1), mix("own", pot=10_000), days=days, roots=0)) == {"m0": {"dig": 1}, PLAYER: {}}


def test_the_share_of_a_card_that_waits_goes_to_the_others() -> None:
    loop = town(small(cards=(DIG, CUT, job("hut"))), mix("own", dig=3000, cut=1000, hut=4000), days={PLAYER: "own"})
    assert on(loop) == {PLAYER: {"dig": Fraction(3, 5), "cut": Fraction(1, 5)}}


def test_a_crew_works_alike_on_its_cards_and_a_job_away_has_it_whole() -> None:
    made = crewed(small(cards=(of_crew(CUT, WOOD), of_crew(job("beams"), WOOD), DIG), mouths=2), (WOOD, (ANN,)))
    assert on(town(made, under_way=("beams",))) == {"m0": {"cut": Fraction(1, 2), "beams": Fraction(1, 2)}, "m1": {"dig": 1}}
    far = replace(of_crew(job("far"), WOOD), hours_out=(Case(ALWAYS, 9),))
    made = replace(made, cards={**made.cards, far.id: far})
    assert on(town(made, under_way=("beams", "far")))[ANN] == {"far": 1}


def test_a_rate_on_a_crews_speed_quickens_its_people_and_nobody_else() -> None:
    """Twelve tenths of an hour's work in an hour, of the one day that they have."""
    told = Atom(Fact.SEEN, "roof", Op.TRUE)
    quick = Effect(EffectId("quick"), Acts.SPEED, "wood", Do.TIMES, Fraction(6, 5), Per.STANDING, None, (CrewTarget(WOOD),), when=told)
    made = crewed(small(quick, cards=(of_crew(CUT, WOOD), DIG), mouths=2), (WOOD, (ANN,)))
    assert on(town(made)) == {"m0": {"cut": 1}, "m1": {"dig": 1}}
    loop = town(made, facts={**OPEN, (Fact.SEEN, "roof"): True})
    assert on(loop) == {"m0": {"cut": Fraction(6, 5)}, "m1": {"dig": 1}}
    now = loop.now()
    bar = bar_of(now.town, now.workers, now.table, ANN)
    assert bar and (dict(bar.lines), bar.idle) == ({"cut": 1, "dig": 0}, 0)


def test_somebody_in_two_crews_is_where_they_were_put_or_where_there_is_work() -> None:
    made = crewed(small(cards=(of_crew(CUT, WOOD), of_crew(DIG, WALLS)), mouths=1), (CrewId("none"), (ANN,)), (WOOD, (ANN,)), (WALLS, (ANN,)))
    made = replace(made, crews=tuple(replace(crew, open=True) for crew in made.crews))
    assert on(town(made)) == {"m0": {"cut": 1}}
    loop = town(made)
    loop.economy = replace(loop.economy, placed={ANN: WALLS})
    assert on(loop)[ANN] == {"dig": 1}


def test_a_crew_card_has_so_many_places_and_the_other_hands_go_on_with_the_mix() -> None:
    made = crewed(small(cards=(of_crew(CUT, WOOD, 1), of_crew(DIG, WOOD)), mouths=4), (WOOD, tuple(PersonId(f"m{n}") for n in range(4))))
    assert town(made).now().table.hands == {"cut": 1, "dig": 3}


LOW = OnStore(StoreId("wood"), False, AmountMark(units(3)), AmountMark(units(6)))


def test_the_first_rule_that_holds_runs_and_one_with_a_retired_card_or_nothing_to_do_is_passed() -> None:
    """1158: a mix whose one job has run out of what it takes has nothing to do."""
    made = small(cards=(DIG, CUT, POT, placed("old", "forge")))
    rules = tuple(MixRule(Otherwise(), MixId(name)) for name in ("old", "dry"))
    mixes = (mix("old", old=5000, dig=5000), mix("dry", pot=10_000), mix("mine", cut=10_000))
    for roots, now in ((9, ("dry", (0,), 1)), (0, ("mine", (0, 1), None))):
        late = town(made, *mixes, days={PLAYER: Day(MixId("mine"), rules)}, facts={**OPEN, (Fact.STATE, "forge"): True}, roots=roots)
        ran = runs(late.now().town, PLAYER)
        assert (ran.mix, ran.passed, ran.by) == now
    assert runs(town(made, *mixes, days={PLAYER: Day(MixId("mine"), rules)}).now().town, PLAYER).passed == ()
    active = town(made, *mixes, days={PLAYER: "old"}, facts={**OPEN, (Fact.STATE, "forge"): True})
    assert on(active) == {}


def test_a_rule_holds_from_its_level_until_the_store_is_back() -> None:
    """One pair of hands cuts one an hour while the rule is on, and the town burns nothing."""
    made = small(cards=(DIG, CUT))
    loop = town(made, mix("cut", cut=10_000), mix("dig", dig=10_000), days={PLAYER: Day(MixId("dig"), (MixRule(LOW, MixId("cut")),))}, wood=2)
    went(loop, 10)
    assert (there(loop.economy, "wood"), there(loop.economy, "stone")) == (6, 6)
    assert loop.economy.days[PLAYER].on == ()


ALONE = replace(job("lift", 6), doer=ByParty((Case(ALWAYS, 1),), 1, (PLAYER,), (PLAYER,), ALWAYS, ()), at_share=True)


def test_a_card_the_player_does_alone_runs_at_its_share() -> None:
    """EN97. Half a day on it, a quarter on another thing, and the player is in town all the while."""
    loop = town(small(cards=(ALONE, DIG), mouths=1), mix("own", lift=5000, dig=2500), days={PLAYER: "own"})
    through(loop, 11 * HOUR)
    assert on(loop)[PLAYER] == {"lift": Fraction(1, 2), "dig": Fraction(1, 4)}
    through(loop, 12 * HOUR)
    state = loop.economy.cards[CardId("lift")]
    assert state.stage == 1 and state.last_trip and state.last_trip.people == (PLAYER,)


def test_it_waits_for_a_share() -> None:
    loop = town(small(cards=(ALONE, DIG)), mix("own", dig=10_000), days={PLAYER: "own"})
    assert CardId("lift") not in through(loop, HOUR).economy.cards


@pytest.mark.parametrize("cut", range(3))
def test_a_rule_and_a_dry_store_on_the_way_split_anywhere(cut: int) -> None:
    import random

    made = small(cards=(DIG, CUT, POT, line("roots", {"roots": Fraction(1, 2)})), mouths=2)
    mixes = (mix("cut", cut=10_000), mix("burn", pot=7000, dig=3000))

    def played(stops: list[int]) -> Economy:
        loop = town(made, *mixes, days={"m0": Day(MixId("burn"), (MixRule(LOW, MixId("cut")),)), PLAYER: "burn"}, wood=2, roots=5)
        for stop in stops:
            loop = Played(through(loop, stop).economy, made, OPEN)
        return loop.economy

    end = 12 * HOUR
    whole = played([end])
    assert whole.pauses and there(whole, "wood") >= 6
    assert played([*sorted(random.Random(cut).sample(range(1, end), 10)), end]) == whole


def test_the_share_of_a_card_gone_for_good_goes_to_the_one_the_sheets_name() -> None:
    old = gone("cut", "saw")
    assert old.standing
    old = replace(old, standing=replace(old.standing, share_to=(Case(ALWAYS, CardId("mill")),)))
    made = small(cards=(DIG, old, line("mill", {"wood": 4})))
    before, now = (town(made, mix("m", dig=5000, cut=5000), days={"player": "m"}, facts=facts).now().table.each[PLAYER]
                   for facts in (OPEN, {**OPEN, (Fact.SEEN, "saw"): True}))
    assert before == {"dig": Fraction(1, 2), "cut": Fraction(1, 2)} and now == {"dig": Fraction(1, 2), "mill": Fraction(1, 2)}


def test_the_share_of_a_finished_job_goes_to_the_others() -> None:
    """Ruling 601. Nothing goes to a card that isn't in the mix."""
    loop = town(small(cards=(DIG, CUT, job("hut"), POT)), mix("own", dig=3000, cut=1000, hut=4000), days={PLAYER: "own"}, roots=50)
    loop.economy = replace(loop.economy, cards={CardId("hut"): CardState(stage=1)})
    assert on(loop) == {PLAYER: {"dig": Fraction(3, 5), "cut": Fraction(1, 5)}}


def test_a_skill_quickens_slows_or_bars_a_person_and_away_is_the_same_as_staying() -> None:
    """format.md, `abilities.jsonl`."""
    cards = tuple(replace(c, skill=(Case(ALWAYS, SkillId(c.id)),)) for c in (DIG, CUT, POT))
    bent = Bent(cant=(SkillId("pot"),), slow=(SkillId("cut"),), good=(SkillId("dig"),))
    made = replace(small(cards=cards, mouths=1), abilities={ANN: (Case(ALWAYS, bent),)})
    whole, seen = (town(made, mix("own", dig=4000, cut=4000, pot=2000), days={"m0": "own"}, roots=50) for _ in range(2))
    assert on(whole) == {"m0": {"dig": Fraction(5, 8), "cut": Fraction(3, 8)}}
    end = 40 * HOUR + 17
    for stop in (*range(977, end, 977), end):
        through(seen, stop)
    through(whole, end)
    assert seen.economy == whole.economy
