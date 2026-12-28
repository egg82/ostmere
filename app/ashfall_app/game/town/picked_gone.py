"""The strip's one line for a job that an answer picked and that left Next without having started (SC81), and for a mix that left it
because none of its jobs can ever be done again (991). It waits, like a reply, until it has been on screen."""
from dataclasses import replace

from ...design.catalogue import Catalogue
from ...economy.hands.called import MIX_GONE, PICKED_GONE
from ...economy.saying.mix_names import names_of
from ...engine.core.ids import CardId, LineKey, MixId
from ...story import steps as story
from ..calendar import since
from ..joint import facts_of
from ..known import Seam
from ..page import replied
from ..save import Save
from ..show.desk import Desk, desk
from ..show.hands import mixes


def told(save: Save, catalogue: Catalogue, seam: Seam) -> Save:
    for tally in save.economy.tallies:
        key = LineKey(tally)
        if not tally.startswith((PICKED_GONE, MIX_GONE)) or key in save.story.said:
            continue
        d = desk(save, catalogue, seam)
        if not (name := _name(d, tally)):
            continue   # the mix was deleted since
        words = d.words.page["picked_gone"].replace("{card}", name)
        heard, line = story.once(save.story, catalogue, facts_of(save, catalogue, seam), key, words, since(save.calendar))
        save = replace(save, story=heard, page=replied(save.page, (line,)))
    return save


def _name(d: Desk, tally: str) -> str:
    if tally.startswith(PICKED_GONE):
        return d.card_name(CardId(tally.removeprefix(PICKED_GONE)))
    named = names_of(mixes(d), lambda card: d.card_name(card) if card in d.catalogue.cards else "", d.words.page.get("idle", ""))
    return named.get(MixId(tally.removeprefix(MIX_GONE)), "")
