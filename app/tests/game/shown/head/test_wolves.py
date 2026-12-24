"""How often the wolves come and what tonight's would take, where the smoked strips are opened up (ruling 600.1)."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.engine.core.ids import LineKey, StoreId
from ashfall_app.game.api import view
from ashfall_app.game.known import Seam
from ashfall_app.game.show.desk import desk
from ashfall_app.game.show.head import stores
from tests.economy.nights.test_raids import BARE, GATE, HUNG, JOHN, LAMPS
from tests.economy.towns import facts_of, holding
from tests.game.late_save import Ids, late_save
from tests.story.conftest import made

__all__ = ["made"]


def said(made: Catalogue, more: Mapping[Name, Value], told: bool = True, **held: int) -> dict[str, str]:
    """Each store's sentence about the raids, with the gate hung and `held` in the stores."""
    save = late_save(Ids.of(made))
    save = replace(save, economy=holding(save.economy.time, **held),
                   story=replace(save.story, raid_turns={LineKey("raid"): 1} if told else {}))
    looked = save.page.looked
    save = replace(save, page=replace(save.page, looked=replace(looked, stores=looked.stores | {StoreId(s) for s in held})))
    d = desk(save, made, Seam())
    d.work.facts = facts_of(made, {**GATE, **more})
    drawn = stores(d)
    assert "smoked_strips" in {str(s.store) for s in drawn}, "a store that isn't drawn says nothing, whatever the rule"
    return {str(s.store): s.raid for s in drawn if s.raid is not None}


def words(n: int) -> dict[str, str]:
    return {"smoked_strips": f"The wolves come every 2 nights, and take up to {n}."}


@pytest.mark.parametrize(("more", "strips", "n"), [({}, 30, 6), (JOHN, 30, 14), (BARE, 30, 12), (LAMPS, 30, 3), ({**JOHN, **LAMPS}, 30, 7),
                                                   (JOHN, 8, 8), (HUNG, 30, 6)])
def test_it_says_what_tonights_raid_would_take(made: Catalogue, more: Mapping[Name, Value], strips: int, n: int) -> None:
    assert said(made, more, smoked_strips=strips, fat=20, meat=20) == words(n)


def test_nothing_is_said_before_a_raid_has_been_told(made: Catalogue) -> None:
    assert said(made, {}, told=False, smoked_strips=30) == {}


@pytest.mark.parametrize("but", [{(Fact.STATE, "season"): "clear"}, {(Fact.DONE, "wall_gate"): False}])
def test_nothing_is_said_while_the_raids_are_not_on(made: Catalogue, but: Mapping[Name, Value]) -> None:
    assert said(made, but, smoked_strips=30) == {}


def test_nothing_is_said_while_tonights_raid_would_take_no_strips(made: Catalogue) -> None:
    assert said(made, {}, smoked_strips=0, pelts=2) == {}


def test_the_sentence_is_sent_and_is_no_part_of_the_rate(made: Catalogue) -> None:
    save = late_save(Ids.of(made))
    save = replace(save, story=replace(save.story, raid_turns={LineKey("raid"): 1}))
    got = view(save, made)
    assert [s.wolves for s in wire_view(got).stores if s.store == StoreId("smoked_strips")] == [
        s.raid for s in got.stores if s.store == StoreId("smoked_strips")]
