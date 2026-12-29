"""The steps for a stopped mix are said until the first one is dealt with, once a game (SC43). One that nothing runs has none (1097)."""
from collections.abc import Iterable
from dataclasses import replace

from ...design.catalogue import Catalogue
from ...economy.hands.mixes import in_use, retired_in
from ...engine.core.ids import LineKey, MixId
from ...story import steps as story
from ...story.state import Story
from ..joint import facts_of
from ..known import Seam
from ..save import Save

LEARNED = LineKey("lesson:stopped_mix")


def owed(said: Story) -> bool:
    return LEARNED not in said.said


def stopped(save: Save, greyed: Iterable[MixId]) -> MixId | None:
    """Of those that have stopped, the one whose steps are said."""
    used = in_use(save.economy)
    return next((mix for mix in greyed if mix in used), None) if owed(save.story) else None


def learned(before: Save, after: Save, catalogue: Catalogue, seam: Seam) -> Save:
    """`after` what the player did: with the lesson over once a mix that had stopped no longer has."""
    if owed(after.story) and (_stopped(before, catalogue, seam) & in_use(before.economy)) - _stopped(after, catalogue, seam):
        return replace(after, story=story.kept_said(after.story, LEARNED))
    return after


def _stopped(save: Save, catalogue: Catalogue, seam: Seam) -> set[MixId]:
    town = seam.town(save.economy, catalogue, facts_of(save, catalogue, seam))
    return {mix.id for mix in save.economy.mixes if retired_in(town, mix.id)}
