"""SC17: the page says what the job that an answer starts takes, and that is what the stores lose as it is given. Over the real catalogue, in a save kept
from play. And whoever alone can do that job makes what it lacks first, on a mix of the player's too (format.md, `queues`)."""
from dataclasses import replace
from pathlib import Path

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PersonId
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.hands.people import folk_of
from ashfall_app.economy.state import CardShare, Day, Mix
from ashfall_app.engine.core.ids import AnswerId, CardId, MixId, OfferId
from ashfall_app.game.actions import GiveAnswer, Refusal
from ashfall_app.game.api import act, view
from ashfall_app.game.known import Seam
from ashfall_app.game.save import decode
from ashfall_app.game.show.desk import desk
from ashfall_app.story.state import Asked, Since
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


def test_a_picked_job_has_its_store_made_before_a_mix_that_the_player_set(whole: Catalogue) -> None:
    save, who, bay, asked = decode(SAVE.read_text()), PersonId("martin"), CardId("bay"), OfferId("o_stay")
    mine = Mix(MixId("mine"), "mine", (CardShare(CardId("cut_wood"), 10_000),))
    story = replace(save.story, answered={k: v for k, v in save.story.answered.items() if k != asked}, asked={**save.story.asked, asked: Asked(Since(0, 0))},
                    states={k: v for k, v in save.story.states.items() if k not in ("o_stay", "martin_sleeps")})
    economy = replace(save.economy, mixes=(mine,), days={**save.economy.days, who: Day(mine.id)}, stores={k: v for k, v in save.economy.stores.items() if k != "poles"},
                      cards={k: v for k, v in save.economy.cards.items() if k != bay})
    after = act(replace(save, story=story, economy=economy), whole, save.economy.time, GiveAnswer(asked, AnswerId("bay")), save.actions)
    assert not isinstance(after, Refusal)
    assert folk_of(desk(after.save, whole, Seam()).at.town).day_of(who) == ({"cut_poles": 1}, {"cut_wood": 1})
