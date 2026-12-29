"""A save from the middle of the lessons of iii-7, when they were counted by the days alone, keeps the count it showed."""
import pytest

from ashfall_app.game.codec import Json
from ashfall_app.game.versions import defaulted


@pytest.mark.parametrize(("book", "today", "done"), [("keep", 5, 4), ("keep", 40, 12), ("give", 40, 6)])
def test_keeps_the_count_of_the_days(book: str, today: int, done: int) -> None:
    doc: dict[str, Json] = {"economy": {"tallies": {}}, "story": {"seen": {"first_dawn": {"dawn": 2}}, "states": {"o_book": book}}, "calendar": {"days": today}}
    story = defaulted(doc)["story"]
    assert isinstance(story, dict) and story["states"] == {"o_book": book, "letters_done": done}
