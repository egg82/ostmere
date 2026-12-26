"""789, 773: what one day saves leaves everybody else's mix and day as they were, unless the player chose "for all"."""
import hashlib
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import CardShare, Day, Mix
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import SaveMix
from ashfall_app.game.api import view
from ashfall_app.game.save import Save, decode, encode
from tests.game.test_start_share import MAIN, THEIR, did, mix, offered
from tests.story.conftest import made

__all__ = ["made", "offered"]
THEIRS = MixId("theirs")


def apart(save: Save) -> Save:
    """A crew whose day runs a mix of its own."""
    economy = save.economy
    theirs = Mix(THEIRS, "Theirs", (CardShare(CardId("n1_forage"), 10_000),))
    mixes = (*(m for m in economy.mixes if m.id != THEIRS), theirs)
    return replace(save, economy=replace(economy, mixes=mixes, days={**economy.days, THEIR: Day(THEIRS)}))


def elses(save: Save, *mine: MixId) -> str:
    """Every mix but `mine` and every day but the player's, as one hash."""
    economy = save.economy
    seen = sorted((repr(m) for m in economy.mixes if m.id not in mine)), sorted((who, repr(day)) for who, day in economy.days.items() if who != PLAYER)
    return hashlib.sha256(repr(seen).encode()).hexdigest()


def test_the_last_job_is_taken_out_and_saved(offered: Save, made: Catalogue) -> None:
    both = apart(offered)
    idle = did(both, made, SaveMix(MAIN, ()))
    assert mix(idle, MAIN) == () and idle.economy.days[PLAYER] == both.economy.days[PLAYER]
    assert elses(idle, MAIN) == elses(both, MAIN)
    assert view(decode(encode(idle)), made).day is not None
