"""The strip's one line for a job that an answer picked and that left Next without having started (SC81). It waits, like a reply,
until it has been on screen."""
from dataclasses import replace

from ...design.catalogue import Catalogue
from ...economy.hands.called import PICKED_GONE
from ...engine.core.ids import CardId, LineKey
from ...story import steps as story
from ..calendar import since
from ..joint import facts_of
from ..known import Seam
from ..page import replied
from ..save import Save
from ..show.desk import desk


def told(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    for tally in save.economy.tallies:
        key = LineKey(tally)
        if not tally.startswith(PICKED_GONE) or key in save.story.said:
            continue
        d = desk(save, catalogue, seam)
        words = d.words.page["picked_gone"].replace("{card}", d.card_name(CardId(tally.removeprefix(PICKED_GONE))))
        heard, line = story.once(save.story, catalogue, facts_of(save, catalogue, seam), key, words, since(save.calendar))
        save = replace(save, story=heard, page=replied(save.page, (line,)))
    return save
