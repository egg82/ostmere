"""Two kinds of offer on a test chapter (fixtures/offers/offerkinds.toml) merged after the shipped ones: one whose answers
start a card, one whose answers start nothing and install a modifier. The loader carries each answer's modifier, an
answer lands it in its target's explain() with the answer as source (engine design/people/townsfolk.txt, "Offers")."""
from pathlib import Path

import pytest

from ashfall_app.engine import (
    AnswerId, AnswerOffer, CardId, FlowKind, OfferId, Rules, Save, StoreId, RateRef, advance, decide, explain, new_save,
)
from ashfall_app.rules.schema import Opening, merge_chapters, to_rules

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "offers" / "offerkinds.toml"
HEARTH = RateRef(CardId("k_hearth"), FlowKind.MAKE, StoreId("damp_wood"))


@pytest.fixture(scope="module")
def built(shipped_opening: Opening) -> Rules:
    """The fixture chapter's rules on the session's shipped opening, built in setup so no test's timed call pays for them."""
    return to_rules(merge_chapters(shipped_opening, (FIXTURE,)))


def sources(save: Save, r: Rules) -> list[str]:
    return [str(m.source) for m in explain(save, r, HEARTH).muls]


def test_an_answers_modifier_is_in_its_targets_explain_with_the_answer_as_source(built: Rules):
    r = built
    shown = advance(new_save(r), r, 200)
    assert sources(shown, r) == []
    hers = decide(shown, r, 200, AnswerOffer(OfferId("k_bank"), AnswerId("k_hers")))
    assert sources(hers, r) == ["k_hers"]
    assert [m.amount_bp for m in explain(hers, r, HEARTH).muls] == [11000]
    his = decide(shown, r, 200, AnswerOffer(OfferId("k_bank"), AnswerId("k_his")))
    assert sources(his, r) == ["k_his"]


def test_the_card_kind_leaves_the_modifier_unset(built: Rules):
    r = built
    asked = decide(advance(new_save(r), r, 200), r, 200, AnswerOffer(OfferId("k_ask"), AnswerId("k_ask_no")))
    assert sources(asked, r) == []
