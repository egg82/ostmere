"""A raid is news and stands among the jobs that ended by its time; a reply isn't talk (ruling 612)."""
import json
from dataclasses import replace
from typing import Any

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PlaceId
from ashfall_app.design.records import Slot
from ashfall_app.engine.core.ids import LineKey
from ashfall_app.game.api import look, view, visit
from ashfall_app.game.page import Look
from ashfall_app.game.save import Save, decode, encode
from tests.economy.small import HOUR
from tests.game.joined import start
from tests.game.shown.told.test_never_on_screen import LATER, MADE, may, next_visit, raid_news, raided, talk
from tests.game.shown.told.test_told_in_order import LATE, built, lands, made
from tests.story.small import line


def with_raid(book: Catalogue, at: int | None) -> tuple[Save, Catalogue]:
    """Opened late: the wall's stages were done at 5 and at 8 hours, and a raid came at `at`."""
    raid = replace(book, lines={**book.lines, Slot.RAID: (line("raid", Slot.RAID),)})
    save = start(raid)
    raids = replace(save.economy.raids, untold=((PlaceId("yard"), None, 1),), last=at)
    return visit(replace(save, economy=replace(save.economy, raids=raids)), raid, LATE, True).save, raid


def news(save: Save, book: Catalogue) -> list[str]:
    return [str(x.line) for e in view(save, book).ended for x in e.lines]


def test_a_raid_after_a_scene_nobody_has_read_waits_for_its_end() -> None:
    save, book = with_raid(made(lands("s", built(1))), 6 * HOUR)
    got = view(save, book)
    assert news(save, book) == ["w1"] and got.scene is not None and got.scene.more


def test_a_raid_line_that_waits_among_the_talk_of_an_old_save_is_told() -> None:
    save = raided(may(start(MADE), False))
    old: Any = json.loads(encode(save))
    last = old["page"]["last"]
    (raid,) = [e for e in last["ended"] if e["result"]["is"] == "raid"]
    last["ended"] = [{**e, "result": {k: v for k, v in e["result"].items() if k != "is"}} for e in last["ended"] if e is not raid]
    last["talk"] = [*last["talk"], *raid["result"]["lines"]]
    del old["economy"]["raids"]["last"]
    loaded = decode(json.dumps(old))
    assert [(x.line, x.reply, x.unheard) for x in view(loaded, MADE).talk] == [("raid", True, True)]
    again = next_visit(loaded, 2 * LATER)
    assert talk(again) == [] and raid_news(again) == ["raid"]
    heard = look(loaded, MADE, LATER, Look(), frozenset(), frozenset({LineKey("raid")}))
    assert heard.economy.raids.untold == () and heard.story.raid_turns == {"raid": 1}
