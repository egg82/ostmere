"""An open dilemma holds the work it names (engine design/offers/dilemma-holds.txt, "DILEMMA HOLDS", invariants 193 to
195): a running tap stops where it is when the offer shows, a tap or a queue entry waits on the answer, a mix card is
WAITING, keeping releases the card with the work it had, breaking retires it unfinished, and a save written before
the hold existed loads and plays on held."""
from dataclasses import replace

import pytest

from ashfall_app.engine import (
    BP, QUANTITY_SCALE as Q, AfterTime, AnswerDef, AnswerId, AnswerOffer, AtLeast, Blocker, CardCount, CardDef, CardId,
    CardShare, CardView, Mix, MixId, OfferDef, OfferId, Outcome, PacingCurve, QueueEntry, Rules, RunKind, Running, Save,
    SaveMix, SetQueue,
    StoreDef, StoreId, SwitchMix, TapCard, TriggerDef, TriggerId, Unlock, UnlockKind, Unlocked, advance, decide, encode,
    new_save, rebase, rules_digest, validate_rules, view,
)
from ashfall_app.engine.cards.counts import completions, work_value

P, D = CardId("p"), OfferId("d")
KEEP, BREAK = AnswerId("keep"), AnswerId("break")
SHOWS = 30
WAITS_ON = AtLeast(Unlocked(Unlock(UnlockKind.ANSWERED, D)), 1, 1)


def world(holds: tuple[CardId, ...] = (P,)) -> Rules:
    show = TriggerDef(TriggerId("offer_d"), AfterTime(SHOWS), Outcome(unlocks=(Unlock(UnlockKind.OFFER, D),)),
                      (AtLeast(Running(P), 1, 1),))
    gone = Outcome(unlocks=(Unlock(UnlockKind.RETIRED, P),))
    r = Rules(stores=(StoreDef(StoreId("x"), 100 * Q, 0),), skills=(), standing=(), curve=PacingCurve((10**9 * Q,)),
              cards=(CardDef(P, 100, cap=1),), triggers=(show,), opening=(Unlock(UnlockKind.CARD, P),),
              offers=(OfferDef(D, (AnswerDef(KEEP), AnswerDef(BREAK, gone)), holds=holds),))
    validate_rules(r)
    return r


def card(r: Rules, s: Save) -> CardView:
    return next(v for v in view(s, r).cards if v.card == P)


def queued(r: Rules) -> Save:
    return decide(new_save(r), r, 0, SetQueue((QueueEntry(TapCard(P), AtLeast(CardCount(P), 1, 1)),)))


def test_a_running_tap_stops_where_it_is_when_the_offer_shows():
    r = world()
    s = advance(decide(new_save(r), r, 0, TapCard(P)), r, 5_000)
    assert completions(s, r, P) == 0 and work_value(s, P) == SHOWS * BP
    assert s.lanes[0].card is None, "the hold left the hands occupied"
    assert card(r, s).blocker == Blocker(WAITS_ON, None)


def test_the_players_tap_of_held_work_changes_nothing():
    r = world()
    s = advance(decide(new_save(r), r, 0, TapCard(P)), r, 5_000)
    assert decide(s, r, 5_000, TapCard(P)).lanes == s.lanes


def test_keeping_releases_the_queued_work_with_what_it_had():
    r = world()
    s = advance(queued(r), r, 5_000)
    assert completions(s, r, P) == 0 and len(s.queue) == 1 and s.lanes[0].card is None
    s = decide(s, r, 5_000, AnswerOffer(D, KEEP))
    assert s.lanes[0].card == P
    assert completions(advance(s, r, 5_000 + 100 - SHOWS - 1), r, P) == 0
    assert completions(advance(s, r, 5_000 + 100 - SHOWS), r, P) == 1


def test_breaking_retires_unfinished_work_and_the_queue_lets_go():
    r = world()
    s = decide(advance(queued(r), r, 5_000), r, 5_000, AnswerOffer(D, BREAK))
    assert completions(advance(s, r, 10_000), r, P) == 0 and s.queue == ()


def test_a_held_mix_card_is_waiting():
    r = world()
    s = decide(new_save(r), r, 0, SaveMix(Mix(MixId("m"), (CardShare(P, BP),))))
    s = advance(decide(s, r, 0, SwitchMix(MixId("m"))), r, 5_000)
    assert card(r, s).run is RunKind.WAITING
    assert completions(s, r, P) == 0 and work_value(s, P) == SHOWS * BP


def test_with_no_holds_the_work_finishes_and_the_digest_ignores_the_field():
    """Invariant 195; and the control: the same world without the hold runs P to its finish while the offer is open."""
    r = world(holds=())
    s = advance(decide(new_save(r), r, 0, TapCard(P)), r, 5_000)
    assert completions(s, r, P) == 1 and Unlock(UnlockKind.ANSWERED, D) not in s.unlocked
    bare = replace(r, offers=tuple(replace(o, holds=()) for o in r.offers))
    assert rules_digest(bare) == rules_digest(r) != rules_digest(world())


def test_a_save_written_before_the_hold_loads_mid_dilemma_and_plays_on():
    old, new = world(holds=()), world()
    s = advance(decide(new_save(old), old, 0, TapCard(P)), old, SHOWS + 10)
    assert Unlock(UnlockKind.OFFER, D) in s.unlocked and s.lanes[0].card == P
    s = rebase(encode(s, old), new)
    assert s.lanes[0].card is None, "the rebased save kept the hands on a frozen tap"
    later = advance(s, new, 5_000)
    assert completions(later, new, P) == 0 and work_value(later, P) == (SHOWS + 10) * BP
    kept = decide(later, new, 5_000, AnswerOffer(D, KEEP))
    assert completions(advance(decide(kept, new, 5_000, TapCard(P)), new, 6_000), new, P) == 1


@pytest.mark.xfail(strict=True, reason="the view draws a landing the hold will stop (weekone plumbing, make_bay2)")
def test_a_tap_the_offer_will_hold_before_it_lands_draws_no_landing():
    """The offer shows SHOWS seconds into P's run, so the bar's end at 100 will not come true by itself; the page draws
    no landing, on the card or its lane. Control: with no hold the same tap draws 100 and lands then; and a tap after
    the answer draws its landing again."""
    r = world()
    s = decide(new_save(r), r, 0, TapCard(P))
    assert card(r, s).completes_at is None
    assert [b.completes_at for b in view(s, r).lanes if b.card == P] == [None]
    free = world(holds=())
    s0 = decide(new_save(free), free, 0, TapCard(P))
    assert card(free, s0).completes_at == 100
    assert completions(advance(s0, free, 99), free, P) == 0 and completions(advance(s0, free, 100), free, P) == 1
    kept = decide(decide(advance(s, r, 5_000), r, 5_000, AnswerOffer(D, KEEP)), r, 5_000, TapCard(P))
    assert card(r, kept).completes_at == 5_000 + 100 - SHOWS
    assert completions(advance(kept, r, 5_000 + 100 - SHOWS), r, P) == 1


def test_the_view_names_the_open_offer_holding_a_card_until_it_is_answered():
    r = world()
    s = advance(decide(new_save(r), r, 0, TapCard(P)), r, 5_000)
    assert card(r, s).held_by == D
    assert card(r, advance(decide(new_save(r), r, 0, TapCard(P)), r, 5)).held_by is None
    assert card(r, decide(s, r, 5_000, AnswerOffer(D, KEEP))).held_by is None
