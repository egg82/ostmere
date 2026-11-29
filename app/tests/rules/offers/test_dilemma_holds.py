"""A dilemma holds the promised work while it is open (decisions/principles.md, "A promise is broken only by a choice",
"A dilemma left unanswered is allowed and is not a third, free option"), on fixtures/offers/dilemma.toml merged onto the
opening alone: the promise queues a capped hands build, the dilemma shows a little into it, and a player away for
hours comes back to the build where the dilemma found it. Breaking then retires unfinished work and hands it over;
keeping lets it run on to its finish."""
from pathlib import Path

import pytest

from ashfall_app.engine import AnswerId, AnswerOffer, CardId, OfferId, Rules, Save, Unlock, UnlockKind, advance, decide, new_save
from ashfall_app.engine.cards.counts import completions
from ashfall_app.rules.schema import OPENING, load_opening, to_rules

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "offers" / "dilemma.toml"
ASK, TEST = OfferId("t_ask"), OfferId("t_test")
MINE, KEEP, BREAK = AnswerId("t_ask_mine"), AnswerId("t_test_keep"), AnswerId("t_test_break")
BUILD, THEIRS = CardId("t_build"), CardId("t_their_build")
SHOWN_AT, AWAY_UNTIL = 200, 20_000


@pytest.fixture(scope="module")
def rules() -> Rules:
    return to_rules(load_opening(OPENING, (FIXTURE,)))


def shown(r: Rules) -> Save:
    """Promised at 100 and the dilemma shown at 200, with the build still running."""
    s = decide(advance(new_save(r), r, 100), r, 100, AnswerOffer(ASK, MINE))
    s = advance(s, r, SHOWN_AT)
    assert Unlock(UnlockKind.OFFER, TEST) in s.unlocked and completions(s, r, BUILD) == 0
    return s


def test_the_control_kept_at_once_finishes_the_build_while_away(rules: Rules):
    """Kept the instant it shows, the build runs to its finish while the player is away: a hold that never let go would
    pass the tests below."""
    s = decide(shown(rules), rules, SHOWN_AT, AnswerOffer(TEST, KEEP))
    assert completions(advance(s, rules, AWAY_UNTIL), rules, BUILD) == 1


@pytest.mark.xfail(strict=True, reason="#729: an open dilemma does not hold its promise's work")
def test_an_open_dilemma_holds_the_promised_work(rules: Rules):
    assert completions(advance(shown(rules), rules, AWAY_UNTIL), rules, BUILD) == 0


@pytest.mark.xfail(strict=True, reason="#729: an open dilemma does not hold its promise's work")
def test_breaking_after_time_away_retires_unfinished_work_and_hands_it_over(rules: Rules):
    s = decide(advance(shown(rules), rules, AWAY_UNTIL), rules, AWAY_UNTIL, AnswerOffer(TEST, BREAK))
    assert Unlock(UnlockKind.RETIRED, BUILD) in s.unlocked
    assert any(ls.card == THEIRS for ls in s.lanes) and any(m.source == "t_test_break" for m in s.modifiers)
    assert completions(s, rules, BUILD) == 0, "the breaking answer retired work that had already finished"


@pytest.mark.xfail(strict=True, reason="#729: an open dilemma does not hold its promise's work")
def test_keeping_after_time_away_lets_the_build_run_on_to_its_finish(rules: Rules):
    s = advance(shown(rules), rules, AWAY_UNTIL)
    assert completions(s, rules, BUILD) == 0
    s = advance(decide(s, rules, AWAY_UNTIL, AnswerOffer(TEST, KEEP)), rules, AWAY_UNTIL + 10_000)
    assert completions(s, rules, BUILD) == 1
