"""Who set a mix decides what its people do while nothing in it can run (EN81, SC43): on one the player set they stand idle, on one that
the story gave they go over to the town's cards."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.conditions import Atom, Fact, Name, Op, Value
from ashfall_app.design.effects import Do, Effect, On as Acts, Per
from ashfall_app.economy.hands.bar import bar_of, stands_idle
from ashfall_app.economy.loop import Instant
from ashfall_app.economy.orders import MixRun, MixSaved, ordered
from ashfall_app.economy.state import AmountMark, Day, Economy, MixRule, OnStore
from ashfall_app.engine.core.ids import MixId, StoreId
from tests.economy.hands.test_hands import ANN, CUT, DIG, HOUR, POT, WOOD, crewed, gone, mix, on, placed, town
from tests.economy.small import OPEN, Played, line, rate, small, there, through

OWN = MixId("own")
GATE: Name = (Fact.SEEN, "gate")
FLAG: Name = (Fact.STATE, "taken")
SHUT = replace(line("saw", {"stone": 1}), when=Atom(*GATE, Op.TRUE))
FULL = line("fill", {"roots": 1}, {"wood": 1})
JOBS = {"dry": POT, "shut": SHUT, "full": FULL, "over": gone("over", "one"), "stopped": placed("old", "taken")}
FACTS: dict[Name, Value] = {**OPEN, (Fact.SEEN, "one"): True, FLAG: True}


def on_it(job: Card, day: Day, who: str = "m0", *more: str) -> Played:
    """The mix is that job alone, and the town has another that anybody can do."""
    made = small(rate("cellar", Acts.CAP, "roots", 5, Per.STANDING, Do.SET), cards=(DIG, job), mouths=1, stores=("roots", "stone", "meals", "wood"))
    return town(crewed(made, (WOOD, (ANN,))), mix("own", **{job.id: 10_000}), days={who: day}, facts=FACTS, roots=0 if job is POT else 5, wood=9)


@pytest.mark.parametrize("job", JOBS.values(), ids=JOBS)
@pytest.mark.parametrize("who", ["m0", "wood"], ids=["person", "crew"])
def test_on_a_mix_the_player_set_they_stand_idle_and_on_the_storys_they_go_over(job: Card, who: str) -> None:
    assert not any(on(on_it(job, Day(OWN), who)).get(ANN, {}).values())
    assert on(on_it(job, Day(OWN, given=True), who))[ANN] == {"dig": 1}


def test_a_share_that_the_story_gave_is_the_players_once_they_save_it_or_put_somebody_on_it() -> None:
    at = on_it(POT, Day(OWN, given=True)).now().town
    for order in (MixSaved(mix("own", pot=10_000)), MixRun(ANN, OWN)):
        assert not ordered(at, order).days[ANN].given
    assert ordered(at, MixSaved(mix("other", pot=10_000))).days[ANN].given


def test_a_rule_that_holds_comes_first_unless_its_mix_can_do_nothing() -> None:
    made = small(cards=(DIG, CUT, POT), mouths=1)
    ruled = MixRule(OnStore(StoreId("stone"), False, AmountMark(1), AmountMark(1)), MixId("ruled"))
    for part, does in (("cut", {"cut": 1}), ("pot", {"dig": 1})):
        loop = town(made, mix("own", dig=10_000), mix("ruled", **{part: 10_000}), days={"m0": Day(OWN, (ruled,), (0,), given=True)}, roots=0)
        assert {card: n for card, n in on(loop).get(ANN, {}).items() if n} == does


def test_an_absence_with_somebody_idle_in_the_middle_ends_as_thirty_short_ones() -> None:
    """The store fills, and their other job opens hours later."""
    made = small(rate("cellar", Acts.CAP, "roots", 5, Per.STANDING, Do.SET), cards=(DIG, FULL, SHUT), mouths=1, stores=("roots", "stone", "wood"))
    opens, end = 12 * HOUR, 20 * HOUR

    def played(stops: list[int]) -> Economy:
        economy = town(made, mix("own", fill=5000, saw=5000), days={"m0": "own"}, wood=9).economy
        for stop in sorted({*stops, opens}):
            facts = {**OPEN, GATE: economy.time >= opens}
            economy = through(Played(economy, made, facts), stop).economy
        return economy

    whole = played([end])
    assert there(whole, "roots") == 5 and 0 < there(whole, "stone") <= 8
    assert played([n * end // 30 for n in range(1, 31)]) == whole


def idle(at: Instant) -> bool:
    return stands_idle(at.town, at.workers, at.table, ANN)


@pytest.mark.parametrize("job", JOBS.values(), ids=JOBS)
def test_idle_is_said_only_of_a_mix_with_jobs_that_the_player_set(job: Card) -> None:
    assert idle(on_it(job, Day(OWN)).now()) and idle(on_it(job, Day(OWN), "wood").now())
    assert not idle(on_it(job, Day(OWN, given=True)).now())
    assert not idle(on_it(DIG, Day(OWN)).now())
    assert not idle(town(small(cards=(DIG, job), mouths=1), mix("own"), days={"m0": "own"}, facts=FACTS).now())


@pytest.mark.parametrize("clay", ["dry", "shut", "full", "over"])
def test_a_set_share_of_a_town_mix_that_cannot_run_goes_to_the_others_set_and_never_to_the_open_part(clay: str) -> None:
    """Design 966, by its own numbers: 40% on one job and 20% on another, and 40% that isn't set."""
    for wood, does, idles in ((CUT, {"cut": Fraction(4, 5), "dig": Fraction(1, 5)}, 0),
                              (replace(CUT, when=SHUT.when), {"dig": Fraction(2, 5)}, Fraction(3, 5))):
        made = small(rate("cellar", Acts.CAP, "roots", 5, Per.STANDING, Do.SET), cards=(wood, JOBS[clay], DIG), mouths=1, stores=("roots", "stone", "meals", "wood"))
        loop = town(made, mix("own", **{"cut": 4000, JOBS[clay].id: 2000}), days={"town": "own"}, facts=FACTS, roots=0 if clay == "dry" else 5, wood=9)
        at = loop.now()
        of = bar_of(at.town, at.workers, at.table, ANN)
        assert {card: n for card, n in on(loop)[ANN].items() if n} == does
        assert of is not None and of.idle == idles and not idle(at)


@pytest.mark.parametrize(("shares", "unset"), [((3333, 3333, 3333), 0), ((9940, 9, 2), 0), ((9940, 8, 2), 50), ((9000, 900, 0), 100)])
def test_what_rounding_leaves_of_a_town_mix_is_no_time_for_the_open_part(shares: tuple[int, ...], unset: int) -> None:
    """SC38: the page says no idle time under half a percent. Whatever is left, the hands come to the whole day, and what is set keeps its proportions."""
    jobs = tuple(line(name, {"stone": 1}) for name in ("one", "two", "three"))
    loop = town(small(cards=(*jobs, DIG), mouths=1), mix("own", **{job.id: n for job, n in zip(jobs, shares) if n}), days={"town": "own"})
    does, rest = on(loop)[ANN], Fraction(unset, 10_000)
    assert sum(does.values()) == 1 and does.get(DIG.id, 0) == rest / 4
    assert [does.get(job.id, 0) for job in jobs] == [Fraction(n, sum(shares)) * (1 - rest) + rest / 4 for n in shares]


@pytest.mark.parametrize(("job", "moves", "seen"), [
    (FULL, rate("eaten", Acts.STORE, "roots", "-1/3"), [False]), (POT, rate("found", Acts.STORE, "roots", "1/3"), [False]),
    (POT, rate("found", Acts.STORE, "roots", 0), [False, True])], ids=["at its top", "at its bottom", "dry"])
def test_a_store_that_hovers_at_its_edge_never_makes_it_blink(job: Card, moves: Effect, seen: list[bool]) -> None:
    made = small(rate("cellar", Acts.CAP, "roots", 5, Per.STANDING, Do.SET), moves, cards=(DIG, job), mouths=1, stores=("roots", "stone", "meals", "wood"))
    loop, said = town(made, mix("own", **{job.id: 10_000}), days={"m0": "own"}, wood=50, roots=1), list[bool]()
    loop.run(20 * HOUR, seen=lambda at: said.append(idle(at)))
    said.append(idle(loop.now()))
    assert [on for n, on in enumerate(said) if n == 0 or said[n - 1] is not on] == seen
