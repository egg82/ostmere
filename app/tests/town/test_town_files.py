"""SC57 and SC59: the picture names the file that shows a state, and says what moves."""
from ashfall_app.game.drawn import Loop
from tests.town.sheets import file, look, person, shows, side, spot, thing, town

SPOTS = [spot("yard", 0, (100, 100), None), spot("bench", 2)]


def test_somebody_is_shown_by_the_file_of_their_state() -> None:
    made = town(people=[person("ann", side("bench", "sits")), person("bob", side("bench", "stands"))], spots=SPOTS,
                files=[file("ann", "is sits", "sitting_front"), file("cat", "is stands", "other")])
    seen = look(made)
    assert seen is not None and {f.person: f.pose for f in seen.figures} == {"ann": "sitting_front", "bob": "is stands"}


def test_a_loop_has_its_frames_and_a_still_thing_has_none() -> None:
    made = town(spots=SPOTS, scene=[thing("fire", "yard"), thing("well", "yard")],
                scenes=[shows("i-1/fire", "smoke"), shows("i-1/well", "full")], files=[file("fire", "smoke", "smoke", 8, 160)])
    seen = look(made)
    assert seen is not None
    assert {p.piece: (p.state, p.loop) for p in seen.pieces} == {"fire": ("smoke", Loop(8, 160)), "well": ("full", None)}
