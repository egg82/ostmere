"""The strip's one line for each job in the player's mix that has used up what it lived on (SC43). It waits, like a reply, until it
has been on screen, so it is there after an absence too."""
from dataclasses import replace

from ...design.catalogue import Catalogue
from ...design.ids import PLAYER
from ...economy.cards import state_of
from ...economy.hands.mixes import ran_out, runs, saved_shares
from ...economy.hands.people import folk_of
from ...economy.stages import finished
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
    mix = saved_shares(town, runs(town, PLAYER).mix)
    for card in mix:
        key = LineKey(f"ran_out:{card}")
        if key in save.story.said or not ran_out(town, card):
            continue
        d = desk(save, catalogue, seam)
        rest = any(other.id in mix and not finished(state_of(town.economy, other.id), other) for other in folk_of(town).open)
        words = d.words.page["ran_out" if rest else "ran_out_all"].replace("{card}", d.card_name(card))
        heard, line = story.once(save.story, catalogue, facts, key, words, since(save.calendar))
        save = replace(save, story=heard, page=replied(save.page, (line,)))
    return save
