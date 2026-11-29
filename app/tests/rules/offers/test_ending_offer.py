"""A side beat on a beat's clock and an ending offer (week-eight-plan item 13), on fixtures/offers/endingoffer.toml merged onto
the opening alone: a line at ninety-six hours on the clock a beat starts; an offer of no kind two hours after it, once the line
is told, answered by hand; one answer keeps a sourced price entry on each of a trade card's three stores, shown on the card
before the tap, the other an echo; both unlock the feature the ending reads, and neither changes what the goal card reads.
Each plant is the fixture edited."""
from pathlib import Path

import pytest

from ashfall_app.engine import (
    QUANTITY_SCALE as Q, ActionId, AnswerId, AnswerOffer, CardId, FlowKind, OfferId, RateRef, Rules, Save, StoreId, TapCard,
    UnlockKind, advance, decide, explain, explain_work, new_save, view,
)
from ashfall_app.rules.checks.cards.answer_checks import one_off_answers, unlasting_offers, untallied_kinds
from ashfall_app.rules.checks.cards.promise_checks import unread_promises
from ashfall_app.rules.checks.run import check_opening
from ashfall_app.rules.schema import OPENING, Opening, load_opening, to_rules

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "offers" / "endingoffer.toml"
HOUR = 3600
OFFER, ASK, STAND = "t_o_price", "t_price_ask", "t_price_stand"
TRADE_STORES = ("t_wraps", "t_roots", "t_clay")
TAKES = {"t_wraps": 3, "t_roots": 6, "t_clay": 1}
FACE = 'id = "t_face"\nwhen = { test = "at_least", subject_kind = "store", id = "t_clock", value = 96 }'
ECHO = 'modifier = { target = "work", id = "t_trade", kind = "mul_bp", amount_bp = 10500, source = "t_price_stand" }'
READER = '[[triggers]]\nid = "t_end_stood"\nwhen = { test = "at_least", subject_kind = "unlocked", unlock_kind = "feature", id = "t_stood", value = 1 }\noutcome = { line_keys = ["t_l_end_stood"] }\n\n'


def loaded(tmp_path: Path, *edits: tuple[str, str]) -> Opening:
    """The fixture with each (old, new) replaced, old unique, loaded with every check."""
    text = FIXTURE.read_text()
    for old, new in edits:
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    o = load_opening(OPENING, (path,))
    check_opening(o)
    return o


def at(s: Save, r: Rules, hours: float) -> Save:
    return advance(s, r, int(hours * HOUR))


def started(r: Rules) -> Save:
    return advance(new_save(r), r, 0)


def shown(s: Save, r: Rules) -> bool:
    return any(str(o.offer) == OFFER and o.answer is None for o in view(s, r).offers)


def features(s: Save, r: Rules) -> set[str]:
    return {u.id for u in view(s, r).unlocked if u.kind == UnlockKind.FEATURE}


def answered(s: Save, r: Rules, which: str) -> Save:
    return decide(s, r, s.time, AnswerOffer(OfferId(OFFER), AnswerId(which)))


def sources(s: Save) -> set[str]:
    return {m.source for m in s.modifiers}


def price(s: Save, r: Rules, store: str) -> list[tuple[str, int]]:
    """The entries on what the trade takes of the store, as (source, amount_bp): what the card lists."""
    ref = RateRef(ActionId("t_trade"), FlowKind.COST, StoreId(store))
    return [(str(m.source), m.amount_bp) for m in explain(s, r, ref).muls if m.source.startswith("t_price")]


def trade_needs(s: Save, r: Rules) -> dict[str, float]:
    card = next(c for c in view(s, r).cards if c.card == "t_trade")
    return {str(n.store): n.quantity / Q for n in card.needs}


def test_the_side_beat_tells_its_line_at_ninety_six_hours_on_the_clock_the_beat_started(tmp_path: Path):
    r = to_rules(loaded(tmp_path))
    assert "t_face_told" not in features(at(started(r), r, 95.9), r)
    assert "t_face_told" in features(at(started(r), r, 96), r)


def test_the_offer_shows_two_hours_after_the_line_and_not_before(tmp_path: Path):
    r = to_rules(loaded(tmp_path))
    assert not shown(at(started(r), r, 97.9), r)
    assert shown(at(started(r), r, 98), r)


def test_the_offer_waits_for_the_line_when_the_line_is_late(tmp_path: Path):
    r = to_rules(loaded(tmp_path, (FACE, FACE.replace("96", "120"))))
    assert not shown(at(started(r), r, 119), r)
    assert shown(at(started(r), r, 120), r)


def test_the_offer_is_of_no_kind_and_nothing_answers_it_however_long_it_waits(tmp_path: Path):
    o = loaded(tmp_path)
    assert next(x for x in o.offers if x.id == OFFER).kind is None
    r = to_rules(o)
    s = at(started(r), r, 200)
    assert shown(s, r) and not features(s, r) & {"t_asked", "t_stood"}


def test_asking_keeps_a_price_entry_with_its_source_on_each_store_and_the_card_shows_the_new_price_before_the_tap(tmp_path: Path):
    r = to_rules(loaded(tmp_path))
    s = at(started(r), r, 98)
    assert [price(s, r, k) for k in TRADE_STORES] == [[], [], []], "control: nothing on the card before the answer"
    assert trade_needs(s, r) == {k: float(v) for k, v in TAKES.items()}
    asked = answered(s, r, ASK)
    assert [price(asked, r, k) for k in TRADE_STORES] == [[(ASK, 15000)]] * 3
    assert trade_needs(asked, r) == {k: v * 1.5 for k, v in TAKES.items()}
    done = at(decide(asked, r, asked.time, TapCard(CardId("t_trade"))), r, 100)
    assert any(c.card == "t_trade" for c in view(done, r).completed), "the new price is still one the stores at their caps can pay"


def test_a_planted_price_missing_on_one_store_is_not_listed_there(tmp_path: Path):
    clay = '  { target = "rate", id = "t_trade", flow = "cost", store = "t_clay", kind = "mul_bp", amount_bp = 15000, source = "t_price_ask" },\n'
    r = to_rules(loaded(tmp_path, (clay, "")))
    asked = answered(at(started(r), r, 98), r, ASK)
    assert [price(asked, r, k) for k in TRADE_STORES] == [[(ASK, 15000)], [(ASK, 15000)], []]


def test_standing_keeps_nothing_at_once_and_its_echo_lands_eight_hours_on(tmp_path: Path):
    r = to_rules(loaded(tmp_path))
    stood = answered(at(started(r), r, 98), r, STAND)
    assert [price(stood, r, k) for k in TRADE_STORES] == [[], [], []] and STAND not in sources(stood)
    assert STAND not in sources(at(stood, r, 105.9))
    assert STAND in sources(at(stood, r, 106))


def test_the_echo_needs_the_moment_clocks_texts_and_the_loader_names_them(tmp_path: Path):
    for key in ("store_moment_clock", "action_moment_clock"):
        text = FIXTURE.read_text()
        line = next(x for x in text.splitlines() if x.startswith(f"{key} ="))
        with pytest.raises(ValueError, match=key):
            loaded(tmp_path, (line + "\n", ""))


@pytest.mark.parametrize("which,feature,other", [(ASK, "t_asked", "t_stood"), (STAND, "t_stood", "t_asked")])
def test_each_answer_unlocks_its_own_feature_and_the_ending_reads_it(tmp_path: Path, which: str, feature: str, other: str):
    o = loaded(tmp_path)
    r = to_rules(o)
    s = answered(at(started(r), r, 98), r, which)
    assert feature in features(s, r) and other not in features(s, r)
    read = {c.id for t in o.triggers if t.id.startswith("t_end_") for c in [t.when]}
    assert feature in read


def test_the_offers_answers_pass_the_held_answers_checks(tmp_path: Path):
    o = loaded(tmp_path)
    assert OFFER not in unlasting_offers(o)
    assert not {ASK, STAND} & set(one_off_answers(o))
    assert untallied_kinds(o) == [] and not {ASK, STAND} & set(unread_promises(o))


def test_answers_with_one_outcome_are_found_and_an_echo_alone_tells_them_apart(tmp_path: Path):
    text = FIXTURE.read_text()
    prices = text[text.index("modifiers = [\n  { target = \"rate\""):text.index("[[offers.answers]]\nid = \"t_price_stand\"")]
    same = (prices, "\n"), ('unlocks = [{ unlock_kind = "feature", id = "t_stood" }]', 'unlocks = [{ unlock_kind = "feature", id = "t_asked" }]')
    echo = f'[offers.answers.echo]\nafter_h = 8\nline_key = "t_l_echo"\n{ECHO}\n'
    assert OFFER not in unlasting_offers(loaded(tmp_path, *same)), "control: the echo still tells the answers apart"
    assert OFFER in unlasting_offers(loaded(tmp_path, *same, (echo, "")))


def test_an_answer_nothing_reads_and_no_echo_keeps_is_a_one_off(tmp_path: Path):
    echo = f'[offers.answers.echo]\nafter_h = 8\nline_key = "t_l_echo"\n{ECHO}\n'
    o = loaded(tmp_path, (echo, ""), (READER, ""))
    assert STAND in one_off_answers(o)


def goal_reads(s: Save, r: Rules) -> str:
    """What the goal card shows and runs on: its needs, bar and speed, the entries on its work and on what it takes."""
    card = next(c for c in view(s, r).cards if c.card == "t_goal")
    cost = explain(s, r, RateRef(ActionId("t_goal"), FlowKind.COST, StoreId("t_wood")))
    return repr((card.needs, card.bar_total, card.speed, explain_work(s, r, CardId("t_goal")).muls, cost.muls))


@pytest.mark.parametrize("which", [ASK, STAND])
def test_neither_answer_changes_anything_the_goal_reads_even_after_the_echo_lands(tmp_path: Path, which: str):
    o = loaded(tmp_path)
    r = to_rules(o)
    s = at(started(r), r, 98)
    control = goal_reads(at(s, r, 120), r)
    kept = answered(s, r, which)
    assert goal_reads(at(kept, r, 120), r) == control
    assert sources(at(kept, r, 120)) & {ASK, STAND} == {which}, "the answer's entry is kept by then"


def test_a_planted_echo_on_the_goal_card_changes_what_it_reads(tmp_path: Path):
    r = to_rules(loaded(tmp_path, (ECHO, ECHO.replace('id = "t_trade"', 'id = "t_goal"'))))
    s = at(started(r), r, 98)
    assert goal_reads(at(answered(s, r, STAND), r, 120), r) != goal_reads(at(s, r, 120), r)
