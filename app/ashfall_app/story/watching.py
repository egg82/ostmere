"""Which of the counts can still settle something, for time to stop as one of them changes."""
from collections.abc import Mapping

from ..design.catalogue import Catalogue, Settles
from ..design.ids import BeatId, StateId, StretchId
from .state import Story


def watched(story: Story, catalogue: Catalogue) -> frozenset[StateId]:
    """`Catalogue.settles_by`, but for what is over: a stretch that has opened or ended, a rule that has stopped, a scene that has played
    and doesn't repeat. A count that only those read changes nothing in the story, however often it turns."""
    shut = story.opened | catalogue.beyond
    over: Mapping[Settles, frozenset[StretchId] | Mapping[StateId, object] | Mapping[BeatId, object]] = {
        Settles.OPENS: shut, Settles.ENDS: story.ended, Settles.FIXES: story.fixed, Settles.PLAYS: story.seen}
    return frozenset[StateId]().union(*(counts for (does, name), counts in catalogue.settlers.items()
                                        if counts and (name not in over.get(does, ()) or does is Settles.PLAYS and _again(BeatId(name), story, catalogue))))


def _again(beat: BeatId, story: Story, catalogue: Catalogue) -> bool:
    return catalogue.beats[beat].repeats or beat in story.dropped
