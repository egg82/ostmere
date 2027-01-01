"""SC17: the page says what the job that an answer starts takes, and that is what the stores lose as it is given. Over the real catalogue, in a save kept
from play."""
from pathlib import Path

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.cards import state_of
from ashfall_app.game.actions import GiveAnswer, Refusal
from ashfall_app.game.api import act, view
from ashfall_app.game.save import decode
from tests.story.conftest import made as whole

__all__ = ["whole"]

SAVE = Path(__file__).parents[1] / "returns" / "i-1.save"


def test_an_answer_says_what_its_job_takes(whole: Catalogue) -> None:
    save, told = decode(SAVE.read_text()), 0
    for question in view(save, whole).questions:
        for answer in question.answers:
            if answer.refusal or answer.stands:
                continue
            after = act(save, whole, save.economy.time, GiveAnswer(question.question, answer.answer), save.actions)
            assert not isinstance(after, Refusal)
            paid: dict[str, int] = {}
            for card, state in after.save.economy.cards.items():
                if state.work is not None and state_of(save.economy, card).work is None:
                    paid |= {store: paid.get(store, 0) + n for store, n in state.paid.items()}
            said = {store: n for store, n, _ in answer.starts.cost} if answer.starts else {}
            assert said == paid, (question.question, answer.answer)
            told += bool(said)
    assert told == 1
