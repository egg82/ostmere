"""What goes before the shares of a day (EN110, EN139, answer 324), each on one small town."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByCrew, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Fact
from ashfall_app.design.effects import CardTarget, CrewTarget, Do, Effect, On, Per, PersonTarget, Target
from ashfall_app.design.ids import PLAYER, CrewId, EffectId, PersonId
from ashfall_app.design.parts.after import After
from ashfall_app.economy.changes import pay
from ashfall_app.economy.hands.claims import parts_of
from ashfall_app.economy.hands.hours import cost_in_hours, hours
from ashfall_app.economy.nights.night import Dawned, passed
from ashfall_app.economy.plan import NIGHTFALL, plan_of
from ashfall_app.economy.state import CardShare, Day, Economy, Mix
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from tests.economy.hands.test_hands import WALLS, crewed
from tests.economy.small import DAY, HOUR, OPEN, Number, Played, card, line, rate, small, there, through, went
from tests.economy.towns import holding

ANN, BO = PersonId("m0"), PersonId("m1")
CUT, DIG = line("cut", {"wood": 1}), line("dig", {"stone": 1})
CAPS = tuple(rate(f"cap_{s}", On.CAP, s, 100_000, Per.STANDING) for s in ("wood", "stone", "meals"))


def takes(name: str, amount: Number, unit: str, who: Target, per: Per = Per.DAY, within: tuple[Target, ...] = ()) -> Effect:
    return replace(rate(name, On.SHARE, "x", amount, per, Do.TAKE, within=within, unit=unit), reaches=(who,))


def owed(name: str, amount: Number) -> Effect:
    return rate(name, On.NEED, "hand_hours", amount, Per.ONCE)


def town(*effects: Effect, mouths: int = 0) -> Catalogue:
    return small(*CAPS, *effects, cards=(CUT, DIG), stores=("wood", "stone", "meals"), mouths=mouths)


def set_to(made: Catalogue, **bp: int) -> Played:
    mix = Mix(MixId("own"), "own", tuple(CardShare(CardId(c), n) for c, n in bp.items()))
    return Played(replace(holding(wood=0, stone=0, meals=0), mixes=(mix,), days={PLAYER: Day(mix.id)}), made, OPEN)


def on(loop: Played, who: PersonId = PLAYER) -> Mapping[CardId, Fraction]:
    return loop.now().table.each.get(who, {})


def charged(loop: Played, cost: Effect) -> Played:
    loop.economy = pay(loop.now().town, cost)[0]
    return loop


ME = PersonTarget(PLAYER)


def test_a_claim_leaves_the_last_of_the_mix_short_and_idle_time_goes_first() -> None:
    made = town(takes("c", 25, "percent", ME))
    assert on(set_to(made, cut=5000, dig=5000)) == {"cut": Fraction(1, 2), "dig": Fraction(1, 4)}
    assert on(set_to(made, cut=5000, dig=2000)) == {"cut": Fraction(1, 2), "dig": Fraction(1, 5)}


def test_a_claim_that_is_a_cards_share_is_the_least_it_can_be_and_counts_once() -> None:
    """EN110."""
    made = town(takes("c", 25, "percent", ME, within=(CardTarget(CardId("cut")),)))
    assert on(set_to(made, dig=10_000)) == {"cut": Fraction(1, 4), "dig": Fraction(3, 4)}
    assert on(set_to(made, cut=2500, dig=7500)) == {"cut": Fraction(1, 4), "dig": Fraction(3, 4)}
    assert on(set_to(made, cut=4000, dig=6000)) == {"cut": Fraction(2, 5), "dig": Fraction(3, 5)}


def test_older_claims_are_filled_first_and_the_last_owes_nothing() -> None:
    made = town(takes("a", 90, "percent", ME), takes("b", 25, "percent", ME, within=(CardTarget(CardId("cut")),)))
    loop = set_to(made, dig=10_000)
    assert on(loop) == {"cut": Fraction(1, 10)} and not loop.economy.claims


def test_a_claim_on_the_town_takes_the_same_of_everybody_but_the_player() -> None:
    made = town(rate("w", On.NEED, "hand_hours", 1, Per.DAY, unit="people"), mouths=2)
    loop = set_to(made, dig=10_000)
    assert on(loop) == {"dig": 1}
    assert on(loop, ANN) == on(loop, BO) == {"cut": Fraction(1, 4), "dig": Fraction(1, 4)}


@pytest.mark.parametrize(("since", "slots", "each"), [(0, 3, {}), (1, 3, {ANN: Fraction(1, 8), BO: Fraction(1, 8)}),
                                                     (1, 1, {ANN: Fraction(1, 16), BO: Fraction(1, 16)}), (2, 3, {})])
def test_a_load_takes_hours_of_its_filled_places_on_the_day_after(since: int, slots: int, each: Mapping[PersonId, Fraction]) -> None:
    load = replace(card("load"), doer=ByCrew(CrewTarget(CrewId("hands")), slots), stages=2)
    night = replace(rate("night", On.HOURS, "x", 3, Per.EACH, Do.TAKE, unit="hand_hours"), reaches=(CardTarget(CardId("load")),), each=(CardTarget(CardId("load")),))
    made = small(night, cards=(load,), mouths=2)
    at = Played(holding(), made, {**OPEN, (Fact.DAYS, "load@1"): since}).now().town
    parts = parts_of(at, (PLAYER, ANN, BO), {CrewId("hands"): (ANN, BO)}, set(), lambda _crew, _who: False, {}, ())
    assert {who: sum(p.of_day for p in had) for who, had in parts.items()} == each


def test_an_answers_hours_are_worked_off_before_any_share_after_the_standing_claims() -> None:
    """6 hours at the three quarters a claim leaves is 8 hours."""
    made = town(takes("c", 25, "percent", ME))
    loop = charged(set_to(made, dig=7500), takes("cost", 25, "percent", ME, Per.ONCE))
    assert on(loop) == {}
    assert there(went(loop, 8).economy, "stone") == 0 and not loop.economy.claims
    assert there(went(loop, 4).economy, "stone") == 3


def test_what_does_not_fit_runs_on_past_the_dawn_one_after_the_other() -> None:
    loop = set_to(town(), dig=10_000)
    for name in ("a", "b"):
        charged(loop, takes(name, 100, "percent", ME, Per.ONCE))
    went(loop, 24)
    assert [c.source for c in loop.economy.claims] == ["b"]
    assert there(went(loop, 25).economy, "stone") == 1


def test_a_crews_hours_come_from_the_crew_alone() -> None:
    made = crewed(town(mouths=2), (WALLS, (ANN,)))
    loop = charged(set_to(made), replace(takes("cost", 1, "days", CrewTarget(WALLS), Per.ONCE), on=On.HOURS))
    assert on(loop, ANN) == {} and sum(on(loop, BO).values()) == 1
    went(loop, 24)
    assert not loop.economy.claims


def test_a_first_job_is_owed_once_and_pays_at_the_seventh_dawn_after_it() -> None:
    """EN139."""
    fed = replace(rate("fed", On.STORE, "meals", 84, Per.ONCE), after=After(EffectId("job"), 7))
    made = town(owed("job", 48), fed, mouths=2)
    loop = set_to(made)
    went(loop, 23)
    assert loop.economy.claims[0].done_at is None and there(loop.economy, "wood") == 0
    went(loop, 2)
    assert loop.economy.claims[0].done_at == DAY and there(loop.economy, "wood") == 1

    def dawn(at: int) -> Economy:
        return passed(Dawned(replace(loop.now().town, economy=replace(loop.economy, time=at)), False, None, False, 1)).economy
    assert there(dawn(7 * DAY), "meals") == 0
    after = dawn(8 * DAY)
    assert there(after, "meals") == 84 and not after.claims


def test_two_pays_for_the_same_hours_each_come_once() -> None:
    """The third and the seventh dawn after them."""
    pays = [replace(rate(n, On.STORE, n, 5, Per.ONCE), after=After(EffectId("job"), days)) for n, days in (("wood", 3), ("meals", 7))]
    loop = went(set_to(town(owed("job", 24), *pays, mouths=1)), 24)
    loop.economy = replace(loop.economy, stores=holding(wood=0, meals=0).stores)
    got = list[tuple[Fraction, Fraction]]()
    for n in range(1, 10):
        at = replace(loop.now().town, economy=replace(loop.economy, time=loop.economy.time + (DAY if n > 1 else 0)))
        loop.economy = passed(Dawned(at, False, None, False, 1)).economy
        got.append((there(loop.economy, "wood"), there(loop.economy, "meals")))
    assert got == [(0, 0)] * 3 + [(5, 0)] * 4 + [(5, 5)] * 2 and not loop.economy.claims


def again_and_again(name: str, brings: str, hours: Number) -> Card:
    """A card with no stages, done as often as there are hours for it."""
    return replace(card(name), stages=None, work_hh=(Case(ALWAYS, Fraction(hours)),), brings={StoreId(brings): Fraction(18)})


@pytest.mark.parametrize("beds", [again_and_again("beds", "ash", "3.6"), line("beds", {"ash": 5})])
def test_a_card_that_takes_nothing_works_its_claim_and_its_share_on_at_a_full_store(beds: Card) -> None:
    """What won't fit is lost (format.md, "Standing cards"; ruling 382)."""
    made = small(takes("c", 15, "percent", ME, within=(CardTarget(beds.id),)), *CAPS, cards=(beds, DIG), stores=("ash", "stone"))
    for share, comes in ((0, Fraction(3, 20)), (4000, Fraction(2, 5))):
        loop = set_to(made, beds=share, dig=10_000 - share)
        loop.economy = replace(loop.economy, stores=holding(ash=36, stone=0).stores)
        assert on(went(loop, 0)) == {"beds": comes, "dig": 1 - comes}
        went(loop, 48)
        assert (there(loop.economy, "ash"), there(loop.economy, "stone")) == (36, 48 * (1 - comes)) and on(loop)[beds.id] == comes


def test_a_claim_on_a_card_done_again_and_again_makes_what_the_card_does() -> None:
    """EN110: 3.6 hours a day is one time a day."""
    beds = again_and_again("beds", "ash", "3.6")
    made = small(takes("c", 15, "percent", ME, within=(CardTarget(beds.id),)), *CAPS, cards=(beds, DIG), stores=("ash", "stone"))
    loop = set_to(made, dig=10_000)
    loop.economy = replace(loop.economy, stores=holding(ash=0, stone=0).stores)
    assert there(went(loop, 24).economy, "ash") == 18


def test_a_card_that_takes_something_hands_its_claim_on_at_a_full_store() -> None:
    saw = line("saw", {"plank": 2}, {"wood": 1})
    made = small(takes("c", 25, "percent", ME, within=(CardTarget(saw.id),)), *CAPS, cards=(saw, DIG), stores=("wood", "stone", "plank"))
    loop = set_to(made, dig=10_000)
    loop.economy = replace(loop.economy, stores=holding(wood=9, stone=0, plank=36).stores)
    assert on(loop) == {"dig": 1}


@pytest.mark.parametrize("cuts", [(7,), (1, 1, 20, 2), (11, 13)])
def test_a_claim_and_owed_hours_over_a_dawn_come_to_the_same_wherever_the_span_is_cut(cuts: tuple[int, ...]) -> None:
    made = town(takes("c", 17, "percent", ME), owed("job", 70), mouths=2)

    def end(stops: tuple[int, ...]) -> Economy:
        loop = charged(set_to(made, cut=3000, dig=7000), takes("cost", 100, "percent", ME, Per.ONCE))
        dawn, last = loop.economy.dusk + NIGHTFALL, 60 * HOUR
        for at in sorted({dawn, last, *(sum(stops[:n + 1]) * 4321 for n in range(len(stops)))}):
            through(loop, at)
            if at == dawn:
                assert len(loop.economy.claims) == 2
                loop.economy = passed(Dawned(loop.now().town, False, None, False, 1)).economy
        assert not loop.economy.claims
        return loop.economy
    assert end(cuts) == end(())


def test_the_real_claims_and_costs_are_hours_of_somebodys_day(made: Catalogue) -> None:
    """The working on the beds (EN110), the first job's three sums and what waits on one of them (EN139)."""
    plan = plan_of(made)
    least = next(e for e in plan.daily if e.id == "i-6/r_working")
    assert hours(least) == 4 and least.within == (CardTarget(CardId("warm_beds")),)
    assert {e.id: hours(e) for e in plan.owed_once} == {"v-6/r_job_roofs": 96, "v-6/r_job_beds": 168,
                                                      "v-6/r_job_ridge": 240, "ii-6/r_wake_again": 24, "iii-7/r_toby_rope": 9, "v-2/r_job_cans": 2,
                                                      "v-5/r_light_day": 24, "i-6/r_martin_up": 8, "i-6/r_richard_away": 8, "iv-1/r_pile_left": 48,
                                                      "iv-3/r_clerk_denis": 24, "iv-3/r_reader_prudence": 24, "iv-4/r_lens_vincent": 24,
                                                      "ii-2/r_book_evening": 4, "ii-7/r_evening_late": 48, "iii-4/r_cradle_oliver": 12,
                                                      "iii-9/r_rope_watch": 12, "iv-5/r_marian_cart": 8, "iv-5/r_marian_driven": 0,
                                                      "v-3/r_crew_lit": 24, "v-3/r_crew_lit_all": 72,
                                                      "v-5/r_hen_round": 48, "v-6/r_lost_stones": 72, "v-6/r_lost_binding": 24, "v-6/r_lost_beds": 72}
    assert not plan.owed_anew
    assert [e.id for e in plan.awaiting[EffectId("v-6/r_job_beds")]] == ["v-6/r_job_beds_pay"]
    costs = [e for q in made.questions.values() for a in (*q.answers, *q.changes) for case in a.cost for e in case.value]
    assert len([e for e in costs if cost_in_hours(e)]) > 80
