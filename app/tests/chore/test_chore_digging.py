"""A chip that lowers a card's make, on the fixture (digging.py): a dig made while it shows makes a quarter less ore and
a dig made before it shows makes the same, it stops lowering once its cure drains the damp, and a player watching and one
away land the same tallies with the player's rule on the chip running the cure."""
from ashfall_app.engine import (
    QUANTITY_SCALE as Q, AtLeast, Order, Rules, Save, SetOrders, StoreValue, TapCard, advance, decide, new_save, value_at, view,
)
from tests.chore.digging import DIG, DIG_MAKES, DIG_S, DAMP, FIRE, FOUL, HOUR, ORE, SHOWS_AT, rules

H = HOUR
RULE_WHEN = AtLeast(StoreValue(DAMP), 20 * Q, 20 * Q)
SHOWN_FROM = 2 * SHOWS_AT * H
"""Damp builds half an item an hour, so the chip shows from the twenty-fourth hour."""


def store(s: Save, which: str) -> float:
    return value_at(next(x.segment for x in s.stores if x.store == which), s.time) / Q


def dug(r: Rules, at: int, base: Save | None = None) -> float:
    """The ore one dig tapped at `at` makes, from `base` (a new save by default) advanced to `at`."""
    s = advance(base or new_save(r), r, at)
    before = store(s, str(ORE))
    s = decide(s, r, at, TapCard(DIG))
    return store(advance(s, r, at + DIG_S), str(ORE)) - before


def test_a_dig_while_the_chip_shows_makes_a_quarter_less_and_before_it_the_same() -> None:
    r = rules()
    assert dug(r, H) == DIG_MAKES, "before the chip shows a dig makes its own"
    assert FOUL not in view(advance(new_save(r), r, H), r).chips
    assert FOUL in view(advance(new_save(r), r, SHOWN_FROM + H), r).chips
    assert dug(r, SHOWN_FROM + H) == DIG_MAKES * 0.75, "shown: three quarters of the ore"
    assert dug(rules(chip=False), SHOWN_FROM + H) == DIG_MAKES, "the control: the same chip with no effect lowers nothing"


def test_the_cure_drains_the_damp_and_the_dig_makes_its_own_again() -> None:
    r = rules()
    at = SHOWN_FROM + H
    s = decide(advance(new_save(r), r, at), r, at, TapCard(FIRE))
    s = advance(s, r, at + 600)
    assert FOUL not in view(s, r).chips and store(s, str(DAMP)) < SHOWS_AT
    assert dug(r, at + 600, s) == DIG_MAKES


def ruled(r: Rules) -> Save:
    """The player's rule, tapping the cure once the damp is well past the chip's level, written at its first showing."""
    s = advance(new_save(r), r, SHOWN_FROM)
    return decide(s, r, SHOWN_FROM, SetOrders((Order(RULE_WHEN, TapCard(FIRE)),)))


def tallies(s: Save) -> dict[str, float]:
    return {str(x.store): store(s, str(x.store)) for x in s.stores}


UNTIL, STEP = 80 * H, 60 * 7
DIGS = tuple(SHOWN_FROM + k * 6 * H + 90 * 60 for k in range(1, 9))
"""The player's own digs, at the same instants whether watching or away: a tap is a choice, a look is not."""


def played(r: Rules, look_every: int | None) -> Save:
    s = ruled(r)
    marks = sorted({*DIGS, *(range(SHOWN_FROM + (look_every or UNTIL), UNTIL, look_every) if look_every else ())})
    for t in marks:
        s = advance(s, r, t)
        if look_every:
            view(s, r)
        if t in DIGS:
            s = decide(s, r, t, TapCard(DIG))
    return advance(s, r, UNTIL)


def test_a_player_watching_and_one_away_land_the_same_tallies() -> None:
    r = rules()
    away = played(r, None)
    assert tallies(played(r, STEP)) == tallies(away)
    plain = played(rules(chip=False), None)
    assert store(away, str(ORE)) < store(plain, str(ORE)), "the chip showed on the way and lowered the digging"
    assert store(away, "wood") < 72, "the rule ran the cure"


def test_a_dig_tapped_only_while_watching_lands_other_tallies() -> None:
    """The control: the comparison above can tell, since a tap on one side alone moves the tallies."""
    r = rules()
    s = played(r, STEP)
    s = decide(advance(s, r, UNTIL), r, UNTIL, TapCard(DIG))
    assert tallies(advance(s, r, UNTIL + DIG_S)) != tallies(played(r, None))
