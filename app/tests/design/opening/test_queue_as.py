"""What a card can be in the queue: the view's field and the refusals agree on every card of the opening (#1063)."""
from tests.design.opening.test_opening_compiles import Found
from tests.design.opening.test_opening_compiles import opened as opened

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.state import AmountMark, OnStore, QueuedRun, QueuedTap, TapRule
from ashfall_app.game import doing
from ashfall_app.game.actions import Refusal, SetQueue, SetRules
from ashfall_app.game.api import new_save, view
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.work import Queueing, queues_as


def test_every_opening_card_is_taken_by_the_queue_and_the_rules_as_the_view_says(opened: Found) -> None:
    made = opened[0]
    save = new_save(made, 7, 20 * 3600)
    facts, low = facts_of(save, made, Seam()), OnStore(sorted(made.stores)[0], False, AmountMark(0), AmountMark(1))

    town = Seam().town(save.economy, made, facts)

    def taken(action: SetQueue | SetRules) -> bool:
        return not isinstance(doing.change(save, made, town, action, Seam()), Refusal)

    seen = set[Queueing | None]()
    for card in (c for c in made.cards.values() if c.stretch == OPENING):
        says = queues_as(card, facts)
        seen.add(says)
        got = (taken(SetQueue((QueuedTap(card.id, 1),))), taken(SetQueue((QueuedRun(card.id),))), taken(SetRules(PLAYER, (TapRule(low, card.id),))))
        assert got == (says is Queueing.TAP, says is Queueing.RUN, says is not None), card.id
    assert seen == {Queueing.TAP, Queueing.RUN, None}, "the opening has one of each, or this checks less than it says"
    shown = view(save, made).cards
    assert shown and all(c.queue_as is queues_as(made.cards[c.card], facts) for c in shown)


def test_a_card_of_a_later_stretch_is_neither(made: Catalogue) -> None:
    """The sheets' own cards, none of which is the opening's."""
    facts = facts_of(new_save(made, 7, 20 * 3600), made, Seam())
    late = [c for c in made.cards.values() if c.stretch != OPENING]
    assert late and all(queues_as(c, facts) is None for c in late)
