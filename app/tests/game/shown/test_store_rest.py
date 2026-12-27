"""The last row under a store's rate, for what no other row names (ruling 508)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact
from ashfall_app.design.effects import CardTarget, On, PersonTarget, ShownAs
from ashfall_app.design.ids import PLAYER, EffectId, PersonId
from ashfall_app.engine.core.units import RATE_SCALE
from ashfall_app.game.api import view
from ashfall_app.game.known import Seam
from ashfall_app.game.screen import View
from ashfall_app.game.show.desk import Desk, desk
from tests.economy.small import line, rate
from tests.economy.towns import facts_of
from tests.game.late_save import Ids, late_save
from tests.game.shown.random_saves import random_save
from tests.game.shown.test_view_small import WOOD, begun, book
from tests.story import small
from tests.story.conftest import made

__all__ = ["made"]


def rows(*unnamed: str) -> tuple[list[tuple[str | None, int]], int]:
    """The rows of a store that three cards with names make two of an hour each, and a rate with no name each of `unnamed`."""
    made, saws = book(), tuple(line(name, {"wood": 2}) for name in ("saw", "axe", "wedge"))
    made = replace(made, cards={**made.cards, **{c.id: c for c in saws}},
                   lines={**made.lines, **{f"card:{c.id}": (small.line(f"name_{c.id}", f"card:{c.id}"),) for c in saws}},
                   effects={e.id: e for e in (rate(f"r{n}", On.STORE, "wood", by) for n, by in enumerate(unnamed))})
    [store] = [s for s in view(begun(made), made).stores if s.store == WOOD]
    assert store.now is not None
    return list(store.sources), store.now.rate


@pytest.mark.parametrize("by", [1, 2, 500])
def test_the_rest_has_a_row_however_small_and_the_named_rows_keep_their_own(by: int) -> None:
    found, whole = rows(str(Fraction(by, RATE_SCALE)))
    assert dict(found)[None] == by and found[-1][0] is None
    assert found[:-1] == rows()[0] and sum(n for _, n in found) == whole


def test_a_rest_that_comes_to_nothing_has_no_row() -> None:
    assert None not in dict(rows()[0])
    assert None not in dict(rows("1/2", "-1/2")[0])
    assert None not in dict(rows(str(Fraction(1, 9 * RATE_SCALE)))[0]), "less than the page can say"


def named(made: Catalogue, shown_as: ShownAs, store: str = "dry_wood") -> tuple[View, list[tuple[str, str]]]:
    """The late save with one more rate off a store, shown as that, and its rows with their names."""
    made = replace(made, effects={**made.effects, EffectId("i-1/new"): replace(rate("i-1/new", On.STORE, store, -1000), shown_as=shown_as)})
    got = view(late_save(Ids.of(made)), made)
    [sent] = [s for s in wire_view(got).stores if s.store == store]
    return got, [(r.source or "", r.name) for r in sent.sources]


@pytest.fixture(scope="module")
def now(made: Catalogue) -> Desk:
    return desk(late_save(Ids.of(made)), made, Seam())


@pytest.fixture(scope="module")
def met(now: Desk) -> frozenset[PersonId]:
    return frozenset(now.met)


@pytest.fixture(scope="module")
def rest(made: Catalogue) -> list[int]:
    """What the late save's own rows leave without a name."""
    return [s.rate for x in wire_view(view(late_save(Ids.of(made)), made)).stores if x.store == "dry_wood" for s in x.sources if not s.source]


def test_a_rate_shown_as_a_person_has_their_row_once_the_player_has_met_them(made: Catalogue, met: frozenset[PersonId], rest: list[int]) -> None:
    known = min(met - {PLAYER})
    got, rows_of = named(made, PersonTarget(known))
    [sent] = [s for s in wire_view(got).stores if s.store == "dry_wood"]
    assert [name for source, name in rows_of if source == known] and [r.rate for r in sent.sources if not r.source] == rest


def test_a_rate_shown_as_somebody_the_player_has_not_met_has_no_row_of_theirs(made: Catalogue, met: frozenset[PersonId]) -> None:
    away = min(set(made.people) - met)
    assert away not in dict(named(made, PersonTarget(away))[1])


def test_a_rate_shown_as_a_card_has_its_row_once_the_card_is_on_screen_or_done(made: Catalogue, now: Desk) -> None:
    shown = next(c.id for c in now.cards if now.texts(f"card:{c.id}"))
    assert [name for source, name in named(made, CardTarget(shown))[1] if source == shown]


def test_a_rate_shown_as_a_card_that_is_neither_on_screen_nor_done_has_no_row_of_its(made: Catalogue, now: Desk) -> None:
    unseen = next(c for c in made.cards if c not in {x.id for x in now.cards} and not now.facts.holds(Atom(Fact.DONE, c)))
    assert unseen not in dict(named(made, CardTarget(unseen))[1])


@pytest.mark.parametrize("seed", range(6))
def test_hours_and_carts_are_no_store_and_have_no_rate(made: Catalogue, seed: int) -> None:
    """525: what `comes_by` a claim says how much is left, with no rate and no rows."""
    for s in view(random_save(made, seed, False), made).stores:
        if s.store in ("hand_hours", "cart_days") and s.now is not None:
            assert (s.now.rate, s.now.limit, s.sources, s.fills_at, s.empties_at) == (0, None, (), None, None)


def test_a_word_still_names_a_rate_that_goes_on_past_its_stretch(made: Catalogue) -> None:
    """524: i-0 line 49 is carried until its own `until`, and its word isn't."""
    d = desk(late_save(Ids.of(made)), made, Seam())
    d.work.facts = facts_of(made, {(Fact.OPENED, "i-0"): True, (Fact.STATE, "cart_news"): True, (Fact.SEEN, "t_hungry"): True})
    assert d.facts.holds(made.effects[EffectId("i-0/need_eating")].when) and d.cause("action_eating")
    d.work.facts = facts_of(made, {})
    assert not d.cause("action_eating")


def test_a_store_with_no_limit_is_sent_with_none() -> None:
    """SC75: it has numbers alone, so the page must be able to tell."""
    made = book()
    made = replace(made, effects={**made.effects, EffectId("loose"): replace(rate("loose", On.CAP, "wood", 0), no_cap=True)})
    [store] = [s for s in view(begun(made), made).stores if s.store == WOOD]
    assert store.cap is None
