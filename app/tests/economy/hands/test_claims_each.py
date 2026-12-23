"""What takes part of the player's day by a count, as a party sets out, or once a season, each on one small town."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.conditions import Atom, Fact, Name, Value
from ashfall_app.design.effects import CardTarget, Effect, Per, StateTarget
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, EffectId, StateId
from ashfall_app.economy.hands.claims import parts_of
from ashfall_app.economy.night import Dawned, passed
from ashfall_app.economy.state import Economy
from tests.economy.hands.test_claims import ME, takes
from tests.economy.small import DAY, OPEN, Played, begun, small
from tests.economy.test_cards_start import A, JOB, WALK, send
from tests.economy.towns import holding

SEASON: Name = (Fact.STATE, "season")
OUT = StateTarget(StateId("out"))


def day(loop: Played) -> list[tuple[str, float]]:
    return [(p.source, float(p.of_day)) for p in parts_of(loop.now().town, (PLAYER,), {}, frozenset()).get(PLAYER, ())]


def test_what_stands_is_held_every_day_by_how_many_there_are() -> None:
    each = replace(takes("stone", 5, "percent", ME, Per.EACH), each=(OUT,))
    made = small(each, counts=("out",))
    held = {n: day(begun(holding(), made, {**OPEN, (Fact.STATE, "out"): n})) for n in (0, 1, 3)}
    assert held == {0: [], 1: [("stone", 0.05)], 3: [("stone", 0.15)]}


def test_a_run_is_owed_once_as_it_sets_out_and_the_first_is_not() -> None:
    run = replace(takes("run", Fraction(1, 4), "fraction", ME, Per.EACH), each=(CardTarget(JOB),), when=Atom(Fact.DONE, str(JOB)))
    made = small(run, cards=(WALK,))
    for done, owed in ((False, []), (True, [6 * 3600])):
        loop = begun(send(holding(), JOB, (A,)), made, {**OPEN, (Fact.DONE, str(JOB)): done}, out=12)
        assert loop.run(1) is None and [c.whole for c in loop.economy.claims] == owed
        assert loop.run(2) is None and len(loop.economy.claims) == len(owed)


def dawned(economy: Economy, made: Catalogue, facts: dict[Name, Value]) -> Economy:
    town = replace(begun(economy, made, facts).now().town, economy=replace(economy, time=economy.time + DAY))
    return passed(Dawned(town, False, None, False, 1)).economy


def test_a_season_takes_its_part_at_the_first_dawn_it_holds_at_and_once() -> None:
    """Ruling 484."""
    bind: Effect = replace(takes("bind", Fraction(3, 25), "days", ME, Per.SEASON), each=(OUT,), when=Atom(Fact.STATE, "chosen"))
    made, economy, marks = small(bind, counts=("out", "chosen")), holding(), list[int]()
    for season, chosen in (("drift", 0), ("drift", 1), ("drift", 1), ("clear", 1)):
        economy = dawned(economy, made, {**OPEN, SEASON: season, (Fact.STATE, "out"): 6, (Fact.STATE, "chosen"): chosen})
        marks.append(len(economy.claims))
    assert marks == [0, 1, 1, 2]
    assert economy.claims[0].source == EffectId("bind") and economy.claims[0].whole == int(Fraction(18, 25) * DAY)


def test_a_part_that_goes_once_is_owed_as_its_when_first_holds_and_a_percentage_is_of_a_whole_day() -> None:
    """Ruling 487."""
    rope = replace(takes("rope", 25, "percent", ME, Per.ONCE), when=Atom(Fact.STATE, "chosen"))
    made, owed = small(rope, counts=("chosen",)), list[list[int]]()
    economy = holding()
    for chosen in (0, 1, 0, 1):
        loop = begun(economy, made, {**OPEN, (Fact.STATE, "chosen"): chosen})
        assert loop.run(1) is None
        economy = loop.economy
        owed.append([c.whole for c in economy.claims])
    assert owed == [[], [6 * 3600], [6 * 3600], [6 * 3600]]
    of_a_card = small(replace(rope, within=(CardTarget(JOB),)), cards=(WALK,), counts=("chosen",))
    loop = begun(holding(), of_a_card, {**OPEN, (Fact.STATE, "chosen"): 1})
    assert loop.run(1) is None and not loop.economy.claims, "the trip takes them already"
