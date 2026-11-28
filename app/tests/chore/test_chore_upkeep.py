"""A chip that raises a standing's draw, on the fixture (upkeep.py): while it shows the upkeep draws half again as much of
the post's store and makes no more, it stops raising once its cure drains the rime, and a player watching and one away
land the same tallies with the player's rule on the chip running the cure."""
from ashfall_app.engine import (
    QUANTITY_SCALE as Q, Order, Rules, Save, SetOrders, TapCard, advance, decide, new_save, value_at, view,
)
from tests.chore.upkeep import BANK, HOUR, KEPT, POST, POST_HELD, RIME, RIMED, SHOWS_AT, WHEN, rules

H = HOUR


def store(s: Save, which: str) -> float:
    return value_at(next(x.segment for x in s.stores if x.store == which), s.time) / Q


def drawn(r: Rules, until: int) -> tuple[float, float]:
    s = advance(new_save(r), r, until)
    return POST_HELD - store(s, str(POST)), store(s, str(KEPT))


def test_while_the_chip_shows_the_upkeep_draws_half_again_and_makes_the_same() -> None:
    before, kept_before = drawn(rules(), SHOWS_AT * H)
    assert (before, kept_before) == (SHOWS_AT, SHOWS_AT), "under the chip's level the upkeep draws its own rate"
    raised, kept = drawn(rules(), 24 * H)
    plain, kept_plain = drawn(rules(chip=False), 24 * H)
    assert plain == 24 and raised == SHOWS_AT + 12 * 1.5, "twelve hours shown: half again as much drawn"
    assert kept == kept_plain == 24, "the raise is on the draw alone"
    assert RIMED in view(advance(new_save(rules()), rules(), 24 * H), rules()).chips


def test_the_raise_ends_when_the_cure_drains_the_rime() -> None:
    r = rules()
    s = decide(advance(new_save(r), r, 13 * H), r, 13 * H, TapCard(BANK))
    s = advance(s, r, 20 * H)
    assert RIMED not in view(s, r).chips and store(s, str(RIME)) < SHOWS_AT
    assert POST_HELD - store(s, str(POST)) < 13 + 1.5 * 7, "drawn at the plain rate once the rime was banked"


def ruled(r: Rules) -> Save:
    """The player's rule on the chip, tapping its cure, written at the chip's first showing."""
    s = advance(new_save(r), r, SHOWS_AT * H)
    return decide(s, r, SHOWS_AT * H, SetOrders((Order(WHEN, TapCard(BANK)),)))


def tallies(s: Save) -> dict[str, float]:
    return {str(x.store): store(s, str(x.store)) for x in s.stores}


UNTIL, STEP = 40 * H, 60 * 7


def watched(r: Rules, tap_at: int | None = None) -> Save:
    """A look at every step. `tap_at`: the cure tapped by hand then, which the away player never does."""
    s = ruled(r)
    for t in range(SHOWS_AT * H + STEP, UNTIL, STEP):
        s = advance(s, r, t)
        view(s, r)
        if t == tap_at:
            s = decide(s, r, t, TapCard(BANK))
    return advance(s, r, UNTIL)


def test_a_player_watching_and_one_away_land_the_same_tallies() -> None:
    r = rules()
    away = advance(ruled(r), r, UNTIL)
    assert tallies(watched(r)) == tallies(away)
    assert POST_HELD - store(away, str(POST)) > UNTIL // H, "the chip showed and raised the draw on the way"
    assert store(away, "spare") == 72 - 3 * 4, "the rule ran the cure at each of the chip's three showings"


def test_a_tap_made_only_while_watching_lands_other_tallies() -> None:
    """The control: the comparison above can tell, since a hand tap on one side alone moves the tallies."""
    r = rules()
    assert tallies(watched(r, tap_at=SHOWS_AT * H + STEP * 30)) != tallies(advance(ruled(r), r, UNTIL))
