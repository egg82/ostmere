"""Nothing the economy can't do goes unsaid: every count and every rate has something that does it or an item that owes it."""
from collections.abc import Callable, Mapping
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from ashfall_app import catalogue_file
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.codec import dump
from ashfall_app.design.effects import Do, Effect, On, Per, PersonTarget
from ashfall_app.design.parts.kept import Holder
from ashfall_app.design.ids import EffectId, PersonId, StateId
from ashfall_app.economy import plan
from ashfall_app.economy.placing import turns
from ashfall_app.economy.placing.scribes import clerk_rates
from ashfall_app.economy.limits.kinds import counted
from ashfall_app.economy.hands.hours import cost_in_hours, held_daily
from ashfall_app.economy.owners import BY_WORKS, OWED, lacking, owing
from ashfall_app.economy.limits.later import NOT_THE_TOWNS, OWED_RATES
from ashfall_app.economy.hands.gives import handed
from ashfall_app.economy.nights.lamps import MEND
from ashfall_app.economy.plan import Plan, town_stores, plan_of
from ashfall_app.engine.core.ids import StoreId
from tests.economy.small import rate, small


@pytest.fixture(scope="module")
def loaded(made: Catalogue, tmp_path_factory: pytest.TempPathFactory) -> Catalogue:
    path = tmp_path_factory.mktemp("catalogue") / "it.jsonl"
    path.write_text(dump(made), encoding="utf-8")
    return catalogue_file.load_catalogue(path)


def test_the_list_of_owed_rates_is_what_the_sheets_have(made: Catalogue) -> None:
    """Fewer means that an item brought some, or a sheet lost one: take the count down."""
    assert owing(made) == OWED


def test_the_real_catalogue_loads(made: Catalogue, loaded: Catalogue) -> None:
    assert loaded == made


def nobody_counts(made: Catalogue) -> Catalogue:
    state = made.states[StateId("no_meal")]
    return replace(made, states={**made.states, StateId("new"): replace(state, id=StateId("new"))})


def with_rate(made: Catalogue, new: Effect) -> Catalogue:
    return replace(made, effects={**made.effects, new.id: new})


def nobody_does(made: Catalogue) -> Catalogue:
    return with_rate(made, rate("new", On.STORE, "fat", 1, Per.WEEK, unit="points"))


def like_one_that_is_named(made: Catalogue) -> Catalogue:
    """An item owes the rate it is a copy of, and not this one."""
    return with_rate(made, replace(made.effects[EffectId("v-5/r_crock_keep")], id=EffectId("new")))


def turns_a_raid_away(made: Catalogue) -> Catalogue:
    return with_rate(made, replace(made.effects[EffectId("v-3/r_ounce_turned")], id=EffectId("new")))


def is_worth_something(made: Catalogue) -> Catalogue:
    return with_rate(made, replace(made.effects[EffectId("ii-7/r_post_bare")], id=EffectId("new")))


@pytest.mark.parametrize(("spoil", "says"), [(turns_a_raid_away, r"raids visits \(1\)"), (is_worth_something, r"worth band_worth \(1\)"),
                                             (nobody_counts, r"nothing counts \['new'\]"), (nobody_does, r"store points \(4\)"),
                                             (like_one_that_is_named, r"store days \(1\)")])
def test_one_with_nobody_is_refused_as_the_game_loads_it(loaded: Catalogue, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                         spoil: Callable[[Catalogue], Catalogue], says: str) -> None:
    (tmp_path / "it.jsonl").touch()
    def load(_: str) -> Catalogue:
        return spoil(loaded)
    monkeypatch.setattr(catalogue_file, "load", load)
    with pytest.raises(ValueError, match=says):
        catalogue_file.load_catalogue(tmp_path / "it.jsonl")


def of_a_day(amount: int, per: Per, unit: str | None = None, op: Do = Do.ADD) -> Effect:
    return replace(rate("h", On.HOURS, "x", amount, per, op, unit=unit), reaches=(PersonTarget(PersonId("ann")),))


@pytest.mark.parametrize(("new", "what"), [
    (of_a_day(-2, Per.DAY), "claim"), (of_a_day(2, Per.ONCE, "days", Do.TAKE), "claim"), (of_a_day(2, Per.DAY), "to have"),
    (of_a_day(0, Per.DAY, op=Do.SET), "to have"), (of_a_day(-1, Per.DAY, "people"), "people"), (of_a_day(-1, Per.SEASON, "days"), "season"),
    (of_a_day(1, Per.VISIT, "hand_hours"), "visit")])
def test_hours_of_somebodys_day_that_nobody_brings_are_owed_and_an_answers_are_not(new: Effect, what: str) -> None:
    assert lacking(new, frozenset()) == what
    cost = of_a_day(2, Per.ONCE, "days", Do.TAKE)
    assert lacking(cost, {cost.id}) is None


def test_every_real_rate_of_hours_is_an_answers_cost_or_charged_once_or_owed(made: Catalogue) -> None:
    hours, passed_on = [e for e in made.effects.values() if e.on is On.HOURS], handed(made)
    costs = [e for e in hours if e.id in passed_on and cost_in_hours(e)]
    plan = plan_of(made)
    done = {e.id for e in hours} & {*BY_WORKS, MEND, *(e.id for e in turns.short(made).values()), *(e.id for e in (*plan.daily, *plan.day_changes, *plan.owed_once, *plan.owed_anew, *clerk_rates(made)))}
    done |= {e.id for e in hours if counted(e) and any(e.id in line.price for line in made.bill)}
    assert len(costs) > 30 and sum(n for (on, _), n in owing(made).items() if on is On.HOURS) == len(hours) - len(costs) - len(done)


def named(table: Mapping[str, tuple[str, ...]]) -> list[EffectId]:
    return [EffectId(name) for names in table.values() for name in names]


def firing(of: Plan) -> list[Effect]:
    return [*of.at_once, *(e for by in (of.with_card, of.with_use) for effects in by.values() for e in effects)]


def test_each_rate_that_is_owed_by_name_still_needs_its_item(made: Catalogue) -> None:
    """One that something does now, or that the sheets have lost, comes off the list."""
    names, passed_on = named(OWED_RATES), handed(made)
    assert len(names) == len({*names, *named(NOT_THE_TOWNS)}) - len(named(NOT_THE_TOWNS))
    assert [name for name in names if name not in made.effects or not lacking(made.effects[name], passed_on)] == []


def test_each_rate_that_isnt_the_towns_would_act_on_it(made: Catalogue, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(plan, "LATER", frozenset[EffectId]())
    every = Plan(made)
    acting = {e.id for e in (*every.at_once, *(e for told in every.caps.values() for e in told))}
    assert [name for name in named(NOT_THE_TOWNS) if name not in acting] == []


def test_what_fills_the_reserve_acts_since_its_stores_have_no_cap(made: Catalogue) -> None:
    reserve = {StoreId("reserve_meals"), StoreId("reserve_oil")}
    into = {e.id for e in made.effects.values() if e.on is On.STORE and reserve & set(town_stores(e))}
    every = Plan(made)
    assert len(into) > 4
    assert into - {*handed(made), *(e.id for e in (*firing(every), *every.even, *every.nightly))} == set()


def test_nothing_that_is_owed_fires(made: Catalogue) -> None:
    fired, passed_on = firing(Plan(made)), handed(made)
    assert len(fired) > 50
    waited, uncapped = set(named(NOT_THE_TOWNS)), Plan(made).uncapped
    assert [e.id for e in fired if e.id in plan.LATER and not (e.id in waited and set(town_stores(e)) <= uncapped)
            or lacking(e, passed_on)] == []


@pytest.mark.parametrize(("of", "says"), [
    (replace(rate("a", On.CAP, "fat", 9, Per.STANDING, unit="meals"), held_in=Holder.CELLAR), "meals"),
    (rate("a", On.STORE, "fat", Fraction(1, 2), Per.ONCE, Do.TIMES), "level")])
def test_a_rate_that_would_be_read_as_another_is_owed(of: Effect, says: str) -> None:
    """A cellar's room in meals would be read as items, and so would a part of a store."""
    assert dict(owing(small(of))) == {(of.on, says): 1}


def test_a_rate_on_either_path_owes_nothing() -> None:
    assert not owing(small(rate("a", On.NEED, "fat", 1), rate("b", On.STORE, "fat", 1, Per.NIGHT), rate("c", On.CAP, "fat", 9, Per.STANDING),
                           rate("d", On.NEED, "fat", 2, Per.STANDING, Do.TIMES)))


def test_what_the_piece_asks_of_its_holder_is_what_the_hold_of_the_player_takes(made: Catalogue) -> None:
    told, holds = made.effects[EffectId("v-3/r_piece_claim")], [made.effects[EffectId(f"v-5/r_hold_{part}")] for part in ("roll", "piece")]
    assert all(map(held_daily, holds)) and {e.unit for e in (told, *holds)} == {"hand_hours"}
    amounts = [e.amount for e in holds]
    assert amounts == [4, 1] and told.amount == 5
