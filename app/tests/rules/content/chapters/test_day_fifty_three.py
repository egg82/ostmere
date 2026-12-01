"""Day fifty-three as shipped (week-eight plan items 12, 13 and 19), on the whole content: the causeway's step waits on the
morning only and its beat starts R4's clock, keeps the authored field week nine's cards read, shows the stamp and lifts
Camp 26; the ending offer is of no kind, its ask a price entry on each thing the trade takes and its stand an echo on the
trade alone, each keeping its own feature; the chapter's stage beats keep their order; and the night's last beat
unlocks the end feature that carries the content's end card. Ids only (CLAUDE.md, "Never spoil the owner")."""
import pytest

from ashfall_app.rules.schema import Opening, load_opening


@pytest.fixture(scope="module")
def opening() -> Opening:
    return load_opening()


def trigger(o: Opening, tid: str):
    [t] = [t for t in o.triggers if t.id == tid]
    return t


def unlocked(o: Opening, tid: str) -> set[tuple[str, str]]:
    return {(u.unlock_kind, u.id) for u in trigger(o, tid).outcome.unlocks}


def required(o: Opening, tid: str) -> set[str]:
    return {str(q.id) for q in trigger(o, tid).requires}


def test_the_far_ends_step_waits_on_the_morning_only_and_shows_once_the_causeway_is_laid(opening: Opening):
    [step] = [c for c in opening.cards if c.id == "far_end"]
    assert step.glows and step.cap == 1 and [(q.id, q.value) for q in step.requires] == [("drift_clock", 1136)]
    assert unlocked(opening, "t_far_end_shown") == {("card", "far_end")}
    assert trigger(opening, "t_far_end_shown").when.id == "causeway_laid"


def test_b37_starts_r4s_clock_keeps_n13_stays_shows_the_stamp_and_lifts_camp_26(opening: Opening):
    o = opening
    assert trigger(o, "t_b37").when.id == "far_end" and required(o, "t_b37") == {"layers_seen"}
    assert unlocked(o, "t_b37") == {("feature", "far_side"), ("feature", "n13_stays"), ("action", "r4_clock")}
    [place] = [p for p in o.places if p.id == "p_causeway"]
    assert place.reveal.id == "far_side"
    assert o.camp is not None
    [camp26] = [lv for lv in o.camp.levels if lv.at_items == 13_200_000]
    assert camp26.lifted_by == ["far_end"] and (camp26.pays_from, camp26.pays_to) == (12, 24)
    assert [(m.target, m.id, m.amount_bp) for m in camp26.modifiers] == [("cap", "seam_stone", 20000)]
    assert o.camp.levels[-1].held and not o.camp.levels[-1].lifted_by


def test_the_ending_offer_is_of_no_kind_and_its_ask_prices_every_input_of_the_trade(opening: Opening):
    [offer] = [x for x in opening.offers if x.id == "o_price"]
    assert offer.kind is None and offer.gate.id == "camp_clock" and offer.gate.value == 98
    [trade] = [c for c in opening.cards if c.id == "trade_warm"]
    ask, stand = offer.answers
    assert {(m.id, m.flow, m.store, m.amount_bp, m.source) for m in ask.outcome.modifiers} == {
        ("trade_warm", "cost", i.store, 15000, "o_price_ask") for i in trade.inputs}
    assert [u.id for u in ask.outcome.unlocks] == ["price_asked"] and ask.echo is None
    assert [u.id for u in stand.outcome.unlocks] == ["price_stood"] and not stand.outcome.modifiers
    assert stand.echo is not None and stand.echo.after_h == 8
    assert (stand.echo.modifier.target, stand.echo.modifier.id) == ("work", "trade_warm")


def test_the_stage_beats_keep_their_order(opening: Opening):
    o = opening
    assert trigger(o, "t_v13").when.id == "layers_clock" and required(o, "t_v13") == {"causeway_third"}
    assert [(trigger(o, t).when.id, trigger(o, t).when.value) for t in ("t_causeway_third", "t_bedesman_stone", "t_v14")] == [
        ("causeway", 3), ("causeway", 6), ("causeway", 9)]
    assert required(o, "t_bedesman_stone") == required(o, "t_v14") == {"paces_held"}


def test_the_nights_last_beat_unlocks_the_feature_that_carries_the_end_card(opening: Opening):
    o = opening
    assert ("feature", "week_eight_end") in unlocked(o, "t_v16") and "far_lights" in required(o, "t_v16")
    [end] = [f for f in o.features if f.card is not None]
    assert end.id == "week_eight_end"


def test_the_books_pages_fall_on_the_last_three_mornings(opening: Opening):
    pages = [trigger(opening, f"t_book_{n}") for n in (27, 28, 29)]
    assert [(t.line_only, t.when.id, t.when.value) for t in pages] == [
        (True, "drift_clock", 1112), (True, "drift_clock", 1136), (True, "drift_clock", 1160)]
