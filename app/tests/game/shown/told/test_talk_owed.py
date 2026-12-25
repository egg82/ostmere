"""The view says of each line of talk whether the page still owes it, so the page keeps no memory of its own."""
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.game.joined import start
from tests.game.shown.told.test_never_on_screen import LATER, MADE, first, may, next_visit, raided, shown


def owed(save: Save) -> list[tuple[str, bool]]:
    return [(str(x.line), x.unheard) for x in view(save, MADE).talk]


def raids(save: Save) -> list[tuple[str, bool]]:
    return [(str(x.line), e.unheard) for e in view(save, MADE).ended if e.card is None for x in e.lines]


def test_talk_is_owed_until_the_page_says_it_has_shown_it() -> None:
    save = first()
    assert owed(save) == [("nag", True), ("chat", True)]
    assert owed(shown(save)) == [("nag", False), ("chat", False)]


def test_a_raid_line_said_twice_running_is_owed_again() -> None:
    once = raided(may(start(MADE), False))
    assert raids(once) == [("raid", True)]
    seen = shown(once)
    assert raids(seen) == [("raid", False)]
    assert raids(raided(seen, 2 * LATER)) == [("raid", True)]


def test_what_goes_with_its_visit_is_owed_while_it_is_there() -> None:
    save = next_visit(may(first(), False))
    assert owed(save) == []
    assert owed(next_visit(may(save, True), 2 * LATER)) == [("nag", True), ("chat", True)]
