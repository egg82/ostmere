"""The hearth the working feeds, the places left outside and the galleries under glass, by the rates that name them."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.effects import Do, On
from ashfall_app.design.ids import EffectId
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.limits.carts import cart_days
from ashfall_app.economy.limits.wood import in_dry_wood
from ashfall_app.economy.state import Economy
from ashfall_app.economy.state import Economy
from ashfall_app.economy.stores import uses
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import numbers
from ashfall_app.game.known import Seam
from ashfall_app.game.town.now import burnt_out
from tests.economy.needs.test_cuts_act import HOUR, town
from tests.economy.small import Played, rate, there, through
from tests.economy.towns import HUNG, facts_of, holding, past

type Facts = dict[Name, Value]
NIGHT, MIDNIGHT, DAWN = 18 * HOUR, 24 * HOUR, 30 * HOUR
OVER = 136
"""Dry wood enough that the store stays over its room all night, so that nothing comes in."""
HEARTH: Facts = {(Fact.OPENED, "i-1"): True, (Fact.OPENED, "iii-9"): True, (Fact.STAGE, "clay_hearth"): 1,
                 (Fact.STATE, "sixth_is"): "hearth", **HUNG}
PLACES = ("post", "camp", "watch")
RIM: Facts = {(Fact.OPENED, "after-the-ending"): True, (Fact.STATE, "o_go_on"): True, (Fact.STATE, "season_now"): "drift",
              (Fact.STATE, "dune_order"): "none", (Fact.STATE, "dune_now"): "none"}


def fed(how: str) -> Facts:
    return {**HEARTH, (Fact.STATE, "fed_last"): how}


@pytest.fixture(scope="module", name="made")
def told(made: Catalogue) -> Catalogue:
    """What the game works out from the working and the season is told outright."""
    worked_out = ("fed_last", "sixth_is", "dune_now", "anchor_at", "lists_on", "fed_gallery")
    return replace(made, states={s: state for s, state in made.states.items() if str(s) not in worked_out})


def night(made: Catalogue, turns: tuple[tuple[int, str], ...], stops: tuple[int, ...] = (), wood: int = OVER) -> Economy:
    """A night with what the working gives the hearth, from each of `turns` on."""
    economy = past(holding(NIGHT, dry_wood=wood))
    ends = sorted({*stops, *(at for at, _ in turns[1:]), DAWN})
    for stop in ends:
        how = [how for at, how in turns if at <= economy.time][-1]
        economy = through(Played(economy, made, fed(how)), stop).economy
    return economy


def burned(made: Catalogue, *turns: tuple[int, str], stops: tuple[int, ...] = ()) -> Fraction:
    return OVER - there(night(made, turns, stops), "dry_wood")


@pytest.fixture(scope="module")
def unfed(made: Catalogue) -> Fraction:
    return burned(made, (NIGHT, "cold"))


def test_the_working_takes_the_hearth_s_wood_off_the_night(made: Catalogue, unfed: Fraction) -> None:
    hearth = 2 * 12
    for how, kept in (("lesser", hearth // 2), ("whole", hearth)):
        assert unfed - burned(made, (NIGHT, how)) == kept
    for first, then in (("cold", "whole"), ("whole", "cold")):
        assert unfed - burned(made, (NIGHT, first), (MIDNIGHT, then)) == hearth // 2


def test_one_long_step_and_many_leave_one_town_s_wood(made: Catalogue) -> None:
    """An old save in the middle is such a stop: nothing of how fast a store moves is kept."""
    turns = ((NIGHT, "cold"), (MIDNIGHT, "lesser"))
    many = burned(made, *turns, stops=tuple(range(NIGHT + 2_500, DAWN, 2_500)))
    assert abs(burned(made, *turns) - many) < Fraction(1, 100)


@pytest.mark.parametrize(("how", "cold"), [("whole", False), ("cold", True)])
def test_a_hearth_that_burns_nothing_is_not_out(made: Catalogue, how: str, cold: bool) -> None:
    now = Played(past(holding(NIGHT, dry_wood=0)), made, fed(how)).now()
    assert ("i-1/r_hearth" in burnt_out(now)) is cold


@pytest.mark.parametrize(("facts", "takes"), [
    (fed("whole"), True), ({(Fact.OPENED, "iii-9"): True, (Fact.STAGE, "clay_hearth"): 1}, False)])
def test_a_night_of_wood_is_what_burns_and_nothing_where_nothing_does(made: Catalogue, facts: Facts, takes: bool) -> None:
    asked = rate("night_of_wood", On.STORE, "nights_of_wood", 1, op=Do.TAKE)
    wood = in_dry_wood(town(made, facts, past(holding(NIGHT, dry_wood=100))), asked).amount
    assert isinstance(wood, Fraction)
    assert (wood > 0) is takes


def rim(made: Catalogue, inside: tuple[str, ...], dune: str) -> list[Fraction]:
    """The cart-days of each place's load now."""
    facts: Facts = {**RIM, **{(Fact.STATE, f"in_{p}"): p in inside for p in PLACES}, (Fact.STATE, "dune_now"): dune}
    at = town(made, facts, holding())
    return [cart_days(at, made.effects[EffectId(f"after-the-ending/r_rim_need_{p}_drift")]) for p in PLACES]


@pytest.mark.parametrize("buried", ["none", *PLACES])
def test_a_buried_road_ties_up_the_carts_longer(made: Catalogue, buried: str) -> None:
    days = [made.effects[EffectId(f"after-the-ending/r_rim_need_{p}_drift")].cart_days for p in PLACES]
    longer = [made.effects[EffectId(f"after-the-ending/r_dune_slow_{p}")].amount if p == buried else Fraction(1) for p in PLACES]
    assert rim(made, PLACES, buried) == [d * n for d, n in zip(days, longer, strict=True) if d is not None and isinstance(n, Fraction)]


def test_what_is_said_of_a_load_stays_the_load(made: Catalogue) -> None:
    facts = facts_of(made, {**RIM, (Fact.STATE, "in_camp"): False})
    said = numbers(new_save(made, 7, NIGHT), made, Seam())(facts)
    assert said(Ref("rate", ("after-the-ending", "r_rim_need_camp_drift"), "")) == 6


GALLERIES: Facts = {**{(Fact.OPENED, s): True for s in ("iii-1", "iii-4", "iii-5", "iii-6", "iv-5")},
                    (Fact.DONE, "first_face"): True, (Fact.SEEN, "working_stands"): True, (Fact.STATE, "night_face"): "open"}


def gallery_fat(made: Catalogue, lists: bool, gets: str, glass: bool, hand: str, *seen: str) -> Fraction:
    """What an hour of the galleries' lamps leaves of fat, the saving counted."""
    facts: Facts = {**GALLERIES, **{(Fact.SEEN, beat): True for beat in seen}, (Fact.STATE, "lists_on"): lists,
                    (Fact.STATE, "anchor_at"): "gallery", (Fact.STATE, "fed_gallery"): gets, (Fact.DONE, "lamp_glass"): glass,
                    (Fact.STATE, "o_hand"): hand}
    lamps = ("iii-1/r_fat_galleries", "iii-4/r_at_gallery", "iii-5/r_fed_gallery", "iii-5/r_fed_gallery_low")
    rows = [u for u in uses(town(made, facts, holding(NIGHT, fat=30, lamp_nights=30)), ()) if str(u.source).partition("@")[0] in lamps]
    return sum((n for u in rows for s, n in u.makes if s == "fat"), Fraction(0)) - sum(n for u in rows for s, n in u.takes if s == "fat")


@pytest.mark.parametrize("lists", [False, True])
@pytest.mark.parametrize(("glass", "hand", "burn"), [(False, "lamp", Fraction(1)), (True, "none", Fraction(2, 3)), (True, "lamp", Fraction(1, 2))])
def test_the_glass_cuts_what_is_saved_of_the_galleries_too(made: Catalogue, lists: bool, glass: bool, hand: str, burn: Fraction) -> None:
    assert [gallery_fat(made, lists, gets, glass, hand) for gets in ("whole", "lesser")] == [0, -burn / 2]


def test_from_the_fog_on_the_glass_leaves_no_fat_to_save(made: Catalogue) -> None:
    assert [gallery_fat(made, True, "whole", glass, "none", "fog_turn") for glass in (False, True)] == [0, 0]
