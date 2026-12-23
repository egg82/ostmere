"""The share of the player's day that a card starts with (i-2, r_hand_share), which they can move after."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact, Op, Value
from ashfall_app.design.cards import ByCrew
from ashfall_app.design.effects import CardTarget, Do, Effect, On, Per, PersonTarget
from ashfall_app.design.ids import PLAYER, EffectId, PersonId
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.state import CardShare, Day, Mix, MixRule, MixShare, Otherwise, SeasonIs
from ashfall_app.engine.core.ids import CardId, MixId
from tests.economy.small import OPEN, Number, Played, line, rate, small, went
from tests.economy.towns import holding

FOG = (Fact.STATE, "fog")


def starts_with(name: str, percent: Number, fog: str) -> Effect:
    when = Atom(Fact.STATE, "fog", Op.IS, fog)
    return replace(rate(name, On.SHARE, "x", percent, Per.ONCE, Do.SET, when, (CardTarget(CardId("warm")),), "percent"),
                   reaches=(PersonTarget(PLAYER),))


HAND = replace(line("warm", {"warm": 1}), doer=ByCrew(PersonTarget(PLAYER)))
TOWN = small(starts_with("some", 17, "hand"), starts_with("none", 0, "cover"),
             cards=(HAND, line("cut", {"cut": 1}), line("dig", {"dig": 1})), stores=("warm", "cut", "dig"))
PEOPLED = replace(TOWN, people=small(mouths=1).people)
ANN = PersonId("m0")


def told(loop: Played, fog: Value) -> Played:
    return went(Played(loop.economy, loop.plan.catalogue, {**OPEN, FOG: fog}), 1)


def set_to(fog: Value, **bp: int) -> Played:
    mix = Mix(MixId("own"), "own", tuple(CardShare(CardId(c), n) for c, n in bp.items()))
    return told(Played(replace(holding(), mixes=(mix,), days={PLAYER: Day(mix.id)}), TOWN, OPEN), fog)


def shares(loop: Played) -> dict[str, int]:
    return {part.card: part.share_bp for part in loop.economy.mixes[0].parts if isinstance(part, CardShare)}


@pytest.mark.parametrize(("before", "after"), [
    ({"cut": 5000}, {"cut": 5000, "warm": 1700}),
    ({"cut": 5000, "dig": 5000}, {"cut": 5000, "dig": 3300, "warm": 1700}),
    ({"cut": 9000, "dig": 1000}, {"cut": 8300, "warm": 1700}),
    ({"warm": 500, "cut": 9500}, {"warm": 1700, "cut": 8300}),
])
def test_idle_time_goes_first_and_then_the_last_of_the_mix(before: dict[str, int], after: dict[str, int]) -> None:
    loop = set_to("hand", **before)
    assert shares(loop) == after
    assert loop.now().table.each[PLAYER][CardId("warm")] == Fraction(17, 100)


def test_it_is_set_once_and_the_player_can_move_it() -> None:
    loop = set_to("hand", cut=5000)
    moved = replace(loop.economy.mixes[0], parts=(CardShare(CardId("cut"), 5000), CardShare(CardId("warm"), 200)))
    loop.economy = replace(loop.economy, mixes=(moved,))
    assert shares(told(loop, "hand")) == {"cut": 5000, "warm": 200}


def test_another_answer_sets_it_afresh() -> None:
    off = told(set_to("hand", cut=5000), "cover")
    assert shares(off) == {"cut": 5000}
    assert shares(told(off, "hand")) == {"cut": 5000, "warm": 1700}


OWN, HERS, WET = MixId("own"), MixId("hers"), MixId("wet")
RULE = MixRule(SeasonIs("wet"), WET)
type Parts = dict[str, int]


def share(name: str, n: int) -> CardShare | MixShare:
    return MixShare(MixId(name), n) if name in (OWN, HERS, WET) else CardShare(CardId(name), n)


def days(fog: Value, mixes: dict[MixId, Parts], **who: Day) -> Played:
    """Everybody named has that day, and `me` is the player."""
    made = tuple(Mix(name, name, tuple(share(c, n) for c, n in parts.items())) for name, parts in mixes.items())
    given = {PLAYER if name == "me" else PersonId(name): day for name, day in who.items()}
    return told(Played(replace(holding(), mixes=made, days=given), PEOPLED, OPEN), fog)


def parts_of(loop: Played, mix: MixId | None) -> Parts:
    found = next(m for m in loop.economy.mixes if m.id == mix)
    return {p.card if isinstance(p, CardShare) else p.mix: p.share_bp for p in found.parts}


def mine(loop: Played) -> Parts:
    return parts_of(loop, loop.economy.days[PLAYER].active)


def spent_on(loop: Played, who: PersonId, card: str) -> Fraction:
    return loop.now().table.each[who].get(CardId(card), Fraction(0)) * 100


def test_a_share_that_is_as_high_or_higher_stays() -> None:
    """Ruling 394."""
    assert shares(set_to("hand", warm=4000, cut=6000)) == {"warm": 4000, "cut": 6000}
    assert shares(set_to("hand", cut=8300, warm=1700)) == {"cut": 8300, "warm": 1700}


def test_none_takes_it_to_nothing_and_its_hours_go_idle() -> None:
    """Ruling 394."""
    loop = set_to("cover", warm=4000, cut=6000)
    assert shares(loop) == {"cut": 6000}
    assert loop.now().table.each[PLAYER] == {"cut": Fraction(3, 5)}


def test_with_no_mix_the_player_gets_one_with_that_line_alone() -> None:
    """Ruling 394: it doesn't wait."""
    loop = told(Played(holding(), TOWN, OPEN), "hand")
    assert mine(loop) == {"warm": 1700}
    assert loop.now().table.each[PLAYER] == {"warm": Fraction(17, 100)}
    assert not told(Played(holding(), TOWN, OPEN), "cover").economy.mixes


def test_rules_and_no_mix_of_their_own_come_to_both() -> None:
    loop = days("hand", {WET: {"cut": 10_000}}, me=Day(None, (RULE,)))
    assert (mine(loop), parts_of(loop, WET)) == ({"warm": 1700}, {"cut": 8300, "warm": 1700})


@pytest.mark.parametrize("theirs", [Day(OWN), Day(None, (MixRule(SeasonIs("wet"), OWN),)), Day(HERS)])
def test_a_mix_that_somebody_else_runs_stays_as_it_was_and_the_player_gets_a_copy(theirs: Day) -> None:
    """Ruling 395: by choice, by a rule, or inside another."""
    loop = days("hand", {OWN: {"cut": 10_000}, HERS: {"own": 5000}}, me=Day(OWN), m0=theirs)
    assert (mine(loop), parts_of(loop, OWN), parts_of(loop, HERS)) == ({"cut": 8300, "warm": 1700}, {"cut": 10_000}, {"own": 5000})
    assert loop.economy.days[ANN] == theirs and len(loop.economy.mixes) == 3
    assert {m.name for m in loop.economy.mixes} == {"own", "hers"}


def test_a_mix_that_only_the_player_runs_is_not_copied() -> None:
    loop = days("hand", {OWN: {"cut": 10_000}, HERS: {"dig": 10_000}}, me=Day(OWN), m0=Day(HERS))
    assert [m.id for m in loop.economy.mixes] == [OWN, HERS] and mine(loop) == {"cut": 8300, "warm": 1700}


def test_the_share_goes_into_every_mix_that_the_players_rules_name() -> None:
    """Ruling 395, with one of them somebody else's too."""
    loop = days("hand", {OWN: {"cut": 5000}, WET: {"dig": 10_000}}, me=Day(OWN, (RULE, MixRule(Otherwise(), OWN))), m0=Day(WET))
    day = loop.economy.days[PLAYER]
    first, second = day.rules
    assert isinstance(first, MixRule) and isinstance(second, MixRule)
    assert day.active == second.mix == OWN and first.when == RULE.when
    assert parts_of(loop, OWN) == {"cut": 5000, "warm": 1700}
    assert parts_of(loop, first.mix) == {"dig": 8300, "warm": 1700} and parts_of(loop, WET) == {"dig": 10_000}


def test_what_a_mix_inside_theirs_has_of_it_counts() -> None:
    enough = days("hand", {OWN: {"wet": 5000, "cut": 5000}, WET: {"warm": 4000, "dig": 6000}}, me=Day(OWN))
    assert mine(enough) == {"wet": 5000, "cut": 5000}
    short = days("hand", {OWN: {"cut": 5000, "wet": 5000}, WET: {"warm": 2000, "dig": 8000}}, me=Day(OWN))
    assert mine(short) == {"cut": 5000, "wet": 4125, "warm": 875} and spent_on(short, PLAYER, "warm") == 17


def test_none_reaches_a_mix_inside_and_leaves_somebody_elses() -> None:
    """The player's hands alone: what holds the copy is written afresh too, and theirs is not."""
    loop = days("cover", {OWN: {"wet": 5000, "cut": 5000}, WET: {"warm": 4000, "dig": 6000}}, me=Day(OWN), m0=Day(WET))
    assert spent_on(loop, PLAYER, "warm") == 0 and spent_on(loop, PLAYER, "dig") == 30
    assert parts_of(loop, WET) == {"warm": 4000, "dig": 6000}


def test_a_line_that_only_the_player_can_work_counts_for_nobody_else() -> None:
    """Ruling 395: the rest of their lines have its part."""
    loop = days("other", {OWN: {"warm": 5000, "cut": 3000, "dig": 1000}}, me=Day(OWN), m0=Day(OWN))
    assert [spent_on(loop, PLAYER, c) for c in ("warm", "cut", "dig")] == [50, 30, 10]
    assert [spent_on(loop, ANN, c) for c in ("warm", "cut", "dig")] == [0, Fraction(135, 2), Fraction(45, 2)]


def test_cutting_the_span_gives_the_same_mixes() -> None:
    whole = days("hand", {OWN: {"cut": 10_000}}, me=Day(OWN), m0=Day(OWN))
    cut = went(Played(whole.economy, PEOPLED, whole.given), 2).economy
    assert cut == went(whole, 2).economy and len(cut.mixes) == 2


def test_the_real_sheets_have_two_and_both_are_one_cards(made: Catalogue) -> None:
    found = {e.id: (e.amount, e.within) for e in plan_of(made).first_shares}
    stone = (CardTarget(CardId("hand_on_stone")),)
    assert found == {EffectId("i-2/r_hand_share"): (17, stone), EffectId("i-2/r_hand_share_none"): (0, stone)}
