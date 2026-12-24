"""What brought a line, where that is a card or an answer (SC52), in its words as the line is said."""
from ....design.ids import BeatId
from ....design.records import OnStage
from ....engine.core.ids import AnswerId, CardId, LineKey, OfferId
from ...told import Cause, LinkTo
from ..desk import Desk
from ..names import card_name


def of_scene(d: Desk, beat: BeatId) -> Cause | None:
    """The card whose stage the scene lands on."""
    lands = d.catalogue.beats[beat].lands
    return _card(d, lands.card) if isinstance(lands, OnStage) else None


def of_line(d: Desk, line: LineKey) -> Cause | None:
    """A line outside a scene, by where the sheets have it play: `<card>@<stage>`, `<card>=<outcome>` or `<question>=<answer>`."""
    where, _ = d.words.seats.get(line, ("", 0))
    if not isinstance(where, str):
        return None
    of, _, answer = where.partition("=")
    if (question := d.catalogue.questions.get(OfferId(of))) is not None:
        given = next((a for a in (*question.answers, *question.changes) if a.id == AnswerId(answer) and a.card), None)
        words = d.line(given.card[0]) if given else ""
        return Cause(LinkTo.QUESTION, question.id, words) if words else None
    return _card(d, CardId(of.partition("@")[0]))


def _card(d: Desk, card: CardId) -> Cause | None:
    words = card_name(d, card) if card in d.catalogue.cards else ""
    return Cause(LinkTo.CARD, card, words) if words else None
