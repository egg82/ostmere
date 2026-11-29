"""A chip that halves the outpost's quarry make, on the fixture (camp.py): a quarry tapped while it shows makes half the
stone and one tapped before it shows makes its own, it stops halving once its cure drains the ash, and a player watching and one
away land the same tallies with the player's rule on the chip running the cure."""
from ashfall_app.engine import (
    QUANTITY_SCALE as Q, AtLeast, Order, Rules, Save, SetOrders, StoreValue, TapCard, advance, decide, new_save, value_at, view,
)
from tests.chore.camp import ASH, CHOKED, HANG, HOUR, QUARRY, QUARRY_MAKES, QUARRY_S, SHOWS_AT, STONE, rules

H = HOUR
RULE_WHEN = AtLeast(StoreValue(ASH), 20 * Q, 20 * Q)
SHOWN_FROM = 2 * SHOWS_AT * H
"""Ash builds half an item an hour, so the chip shows from the twenty-fourth hour."""


def store(s: Save, which: str) -> float:
    return value_at(next(x.segment for x in s.stores if x.store == which), s.time) / Q


def quarried(r: Rules, at: int, base: Save | None = None) -> float:
    """The stone one quarry tapped at `at` makes, from `base` (a new save by default) advanced to `at`."""
    s = advance(base or new_save(r), r, at)
    before = store(s, str(STONE))
    s = decide(s, r, at, TapCard(QUARRY))
    return store(advance(s, r, at + QUARRY_S), str(STONE)) - before


def test_a_quarry_while_the_chip_shows_makes_half_the_stone_and_before_it_the_same() -> None:
    r = rules()
    assert quarried(r, H) == QUARRY_MAKES, "before the chip shows a quarry makes its own"
    assert CHOKED not in view(advance(new_save(r), r, H), r).chips
    assert CHOKED in view(advance(new_save(r), r, SHOWN_FROM + H), r).chips
    assert quarried(r, SHOWN_FROM + H) == QUARRY_MAKES * 0.5, "shown: half the stone"
    assert quarried(rules(chip=False), SHOWN_FROM + H) == QUARRY_MAKES, "the control: the same chip with no effect lowers nothing"


def test_the_cure_drains_the_ash_and_the_quarry_makes_its_own_again() -> None:
    r = rules()
    at = SHOWN_FROM + H
    s = decide(advance(new_save(r), r, at), r, at, TapCard(HANG))
    s = advance(s, r, at + 600)
    assert CHOKED not in view(s, r).chips and store(s, str(ASH)) < SHOWS_AT
    assert quarried(r, at + 600, s) == QUARRY_MAKES


def ruled(r: Rules) -> Save:
    """The player's rule, tapping the cure once the ash is well past the chip's level, written at its first showing."""
    s = advance(new_save(r), r, SHOWN_FROM)
    return decide(s, r, SHOWN_FROM, SetOrders((Order(RULE_WHEN, TapCard(HANG)),)))


def tallies(s: Save) -> dict[str, float]:
    return {str(x.store): store(s, str(x.store)) for x in s.stores}


UNTIL, STEP = 80 * H, 60 * 7
TAPS = tuple(SHOWN_FROM + k * 6 * H + 90 * 60 for k in range(1, 9))
"""The player's own quarry taps, at the same instants whether watching or away: a tap is a choice, a look is not."""


def played(r: Rules, look_every: int | None) -> Save:
    s = ruled(r)
    marks = sorted({*TAPS, *(range(SHOWN_FROM + (look_every or UNTIL), UNTIL, look_every) if look_every else ())})
    for t in marks:
        s = advance(s, r, t)
        if look_every:
            view(s, r)
        if t in TAPS:
            s = decide(s, r, t, TapCard(QUARRY))
    return advance(s, r, UNTIL)


def test_a_player_watching_and_one_away_land_the_same_tallies() -> None:
    r = rules()
    away = played(r, None)
    assert tallies(played(r, STEP)) == tallies(away)
    plain = played(rules(chip=False), None)
    assert store(away, str(STONE)) < store(plain, str(STONE)), "the chip showed on the way and lowered the quarry"
    assert store(away, "wraps") < 130, "the rule ran the cure"


def test_a_quarry_tapped_only_while_watching_lands_other_tallies() -> None:
    """The control: the comparison above can tell, since a tap on one side alone moves the tallies."""
    r = rules()
    s = played(r, STEP)
    s = decide(advance(s, r, UNTIL), r, UNTIL, TapCard(QUARRY))
    assert tallies(advance(s, r, UNTIL + QUARRY_S)) != tallies(played(r, None))
