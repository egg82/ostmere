"""The strip's one line for a job that an answer picked and that left Next without having started (SC81), for a mix that left it
because none of its jobs can ever be done again (991), and for a job whose card closed under the player's hands (ruling 1099). It waits, like a reply, until it has been on screen."""
from dataclasses import replace

from ...design.catalogue import Catalogue
from ...economy.hands.called import MIX_GONE, PICKED_GONE
from ...economy.saying.mix_names import names_of
from ...economy.settling.closed import JOB_OVER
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
        if not tally.startswith((PICKED_GONE, MIX_GONE, JOB_OVER)) or key in save.story.said:
            continue
        d = desk(save, catalogue, seam)
        if not (name := _name(d, tally)):
            continue   # the mix was deleted since
        words = d.words.page["job_over" if tally.startswith(JOB_OVER) else "picked_gone"].replace("{card}", name)
        heard, line = story.once(save.story, catalogue, facts_of(save, catalogue, seam), key, words, since(save.calendar))
        save = replace(save, story=heard, page=replied(save.page, (line,)))
    return save


def _name(d: Desk, tally: str) -> str:
    if tally.startswith((PICKED_GONE, JOB_OVER)):
        return d.card_name(CardId(tally.split(":", 1)[1]))
    named = names_of(mixes(d), lambda card: d.card_name(card) if card in d.catalogue.cards else "", d.words.page.get("idle", ""))
    return named.get(MixId(tally.removeprefix(MIX_GONE)), "")
