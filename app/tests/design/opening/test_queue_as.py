"""What a card can be in the queue: the view's field and the refusals agree on every card of the opening (#1063)."""
from tests.design.opening.test_opening_compiles import Found
from tests.design.opening.test_opening_compiles import opened as opened

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.stages import only_takes, own_days, runs_by_tap, takes_hands
from ashfall_app.economy.loads.lying import by_load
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
    facts, low = facts_of(save, made, Seam()), OnStore(sorted(made.shown_stores - made.finds)[0], False, AmountMark(0), AmountMark(1))

    town = Seam().town(save.economy, made, facts)

    def taken(action: SetQueue | SetRules) -> bool:
        return not isinstance(doing.change(save, made, town, action, Seam()), Refusal)

    seen = set[Queueing | None]()
    for card in (c for c in made.cards.values() if c.stretch == OPENING):
        says = queues_as(card, facts)
        seen.add(says)
        got = (taken(SetQueue((QueuedTap(card.id),))), taken(SetQueue((QueuedRun(card.id),))), taken(SetRules(PLAYER, (TapRule(low, card.id),))))
        assert got == (says is Queueing.TAP, says is Queueing.RUN, says is not None), card.id
    assert seen == {Queueing.TAP, Queueing.RUN, None}, "the opening has one of each, or this checks less than it says"
    shown = view(save, made).cards
    assert shown and all(c.queue_as is queues_as(made.cards[c.card], facts) for c in shown)


def test_of_the_later_stretches_next_and_a_rule_take_what_has_the_hands_and_a_line_of_the_mix_that_a_tap_runs(made: Catalogue) -> None:
    """The sheets' own cards, none of which is the opening's. The one tap of a line is a run of its round (854), and Next and the rules
    take any other job that has the player's hands or their whole day (SC23, SC75), or that only takes from the stores (1101)."""
    save = new_save(made, 7, 20 * 3600)
    facts, low = facts_of(save, made, Seam()), OnStore(sorted(made.shown_stores - made.finds)[0], False, AmountMark(0), AmountMark(1))
    town, seen = Seam().town(save.economy, made, facts), set[Queueing | None]()
    for card in (c for c in made.cards.values() if c.stretch != OPENING):
        says = queues_as(card, facts)
        seen.add(says)
        line = card.standing is not None
        hands = isinstance(card.doer, ByCrew) and (runs_by_tap(card) if line else takes_hands(card, facts) or bool(own_days(card, facts)) or only_takes(card, facts))
        load = line and by_load(card)
        assert says is (Queueing.LOAD if load else (Queueing.RUN if line else Queueing.TAP) if hands else None), card.id
        got = tuple(
            not isinstance(doing.change(save, made, town, action, Seam()), Refusal)
            for action in (SetQueue((QueuedTap(card.id),)), SetQueue((QueuedRun(card.id),)), SetRules(PLAYER, (TapRule(low, card.id),)))
        )
        assert got == (says in (Queueing.TAP, Queueing.LOAD), says is Queueing.RUN, says is not None), card.id
    assert seen == {Queueing.TAP, Queueing.RUN, Queueing.LOAD, None}
