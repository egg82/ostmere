"""The strip's one line for each job in the player's mix that has used up what it lived on (SC43). It waits, like a reply, until it
has been on screen, so it is there after an absence too."""
from dataclasses import replace

from ...design.catalogue import Catalogue
from ...design.ids import PLAYER
from ...economy.hands.mixes import ran_out, runs, saved_shares
from ...engine.core.ids import LineKey
from ...story import steps as story
from ..calendar import since
from ..joint import facts_of
from ..known import Seam
from ..page import replied
from ..save import Save
from ..show.desk import desk


def told(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    facts = facts_of(save, catalogue, seam)
    town = seam.town(save.economy, catalogue, facts)
    for card in saved_shares(town, runs(town, PLAYER).mix):
        key = LineKey(f"ran_out:{card}")
        if key in save.story.said or not ran_out(town, card):
            continue
        d = desk(save, catalogue, seam)
        words = d.words.page["ran_out"].replace("{card}", d.card_name(card))
        heard, line = story.once(save.story, catalogue, facts, key, words, since(save.calendar))
        save = replace(save, story=heard, page=replied(save.page, (line,)))
    return save
