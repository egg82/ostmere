"""The buyer comes on the sixth night after the seam was held. The news lands the morning after the first of them."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, StretchId
from ashfall_app.design.saying.sums import NoNumber
from ashfall_app.game.api import new_save
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.economy.saying.asking import asked, said


def heard(made: Catalogue, days: int) -> Save:
    """This many dawns after the morning of the news."""
    save = new_save(made, 7, 20 * 3600)
    story = replace(save.story, seen={**save.story.seen, BeatId("news"): Since(0, 0)}, opened=save.story.opened | {StretchId("iii-5")})
    return replace(save, story=story, calendar=replace(save.calendar, dawns=days, days=days))


@pytest.mark.parametrize(("days", "nights"), [(0, 5), (1, 4), (5, 0), (9, 0)])
def test_the_nights_to_the_sixth_count_down_from_the_news(made: Catalogue, days: int, nights: int) -> None:
    assert asked(heard(made, days), made, "nights_to_sixth") == nights


@pytest.mark.parametrize(("days", "nights"), [(0, "five nights"), (4, "a night"), (5, "no nights")])
def test_the_lines_say_the_nights_in_words_with_their_noun(made: Catalogue, days: int, nights: str) -> None:
    save = heard(made, days)
    assert f"which is {nights} from now" in said(save, made, "o_fetch.6")
    for line in ("runs_short.4", "runs_short.4.2"):
        assert f"It's {nights} until the buyer comes." in said(save, made, line)


def test_before_the_news_nothing_counts_them(made: Catalogue) -> None:
    with pytest.raises(NoNumber):
        asked(new_save(made, 7, 20 * 3600), made, "nights_to_sixth")
