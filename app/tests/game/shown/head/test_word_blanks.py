"""No word that the page is given whole has a blank left in it: a crew's id in a cause's word is its lead's name."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.game.api import view
from ashfall_app.game.known import Seam
from ashfall_app.game.show.desk import Desk, desk
from ashfall_app.game.show.names import filled
from ashfall_app.game.show.said import called
from ashfall_app.game.work import Named
from tests.game.opening.drawn.test_still_drawn import put_so
from tests.game.opening.test_handover import before, made

SENT_WHOLE = ("claim:", "crew:", "item:", "skill:", "outcome:", "setting:", "bill:", "value:", "person:")
"""The page's own words that names.py gives as they are written."""


@pytest.fixture(scope="module")
def sheets() -> Catalogue:
    return made()


@pytest.fixture(scope="module")
def named(sheets: Catalogue) -> Desk:
    return desk(put_so(before("base"), "t_first_wood", stages={"take_stock": 1, "give_stool": 1}), sheets, Seam())


def test_no_word_given_whole_has_a_brace(named: Desk) -> None:
    causes = [filled(named, text) for rows in named.words.causes.values() for _, text in rows]
    # an hour or a place is said with its number, which the page fills where it says an amount (525)
    own = {key: text for key, text in named.words.own.items() if key.startswith(SENT_WHOLE) and key.removeprefix("item:") not in named.words.claims}
    assert causes and own
    assert [key for key, text in own.items() if "{" in text] == []
    assert [text for text in causes if "{" in text or "}" in text] == []


def test_the_share_of_a_crew_of_one_is_said_by_its_lead(named: Desk, sheets: Catalogue) -> None:
    seen = view(named.save, sheets)
    said = next(word for (kind, key), word in seen.names.items() if kind is Named.SOURCE and key == "action_n1_eating")
    lead = next(c.lead for c in sheets.crews if c.crew == "n1" and c.lead)
    assert said.startswith(called(named, lead, named.facts))
