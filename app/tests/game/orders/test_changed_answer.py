"""SC81 and ruling 1192: a changed answer's job leaves Next if it hasn't begun, and its pile goes back whole. Otherwise it would start one day
with nobody having asked, and the page has no button to take it out."""
from dataclasses import replace

from ashfall_app.design.cards import ByParty, Card
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import PersonId, StateId
from ashfall_app.design.records import Answer, StateDef, StateKind
from ashfall_app.economy.state import QueuedTap
from ashfall_app.engine.core.ids import AnswerId, CardId, OfferId, StoreId
from ashfall_app.game.actions import GiveAnswer, Refusal
from ashfall_app.game.api import act, advance, visit
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.joined import book, job, start
from tests.story.questions.asking import is_, question, reply
from tests.story.small import sets

ASK, PINS, CAGE, ORE = OfferId("ask"), CardId("pins"), CardId("cage"), StoreId("ore")
WORKER = PersonId("worker")


def picked(name: str, price: int) -> Card:
    return job(name, 1, when=is_("way", name), needs={"ore": price}, stages=1,
               doer=ByParty((Case(ALWAYS, 1),), 1, (WORKER,), (WORKER,), ALWAYS, ()))


def picks(name: str) -> Answer:
    return replace(reply(name, does=sets(way=name)), queues=(CardId(name),))


ANSWERS = (picks("pins"), picks("cage"))
MADE = replace(book(picked("pins", 12), picked("cage", 24), questions=(question("ask", answers=ANSWERS, changes=ANSWERS),),
                    states=(StateDef(StateId("way"), StateKind.CHOICE, ("none", "pins", "cage"), "none", None),)))
MADE = replace(MADE, cards={name: card for name, card in MADE.cards.items() if name in (PINS, CAGE)})


def given(save: Save, answer: str) -> Save:
    got = act(save, MADE, save.economy.time, GiveAnswer(ASK, AnswerId(answer)), save.actions)
    assert not isinstance(got, Refusal), got
    return got.save


def waiting(save: Save) -> list[str]:
    return [entry.card for entry in save.economy.orders.queue if isinstance(entry, QueuedTap)]


def piles(save: Save) -> dict[str, int]:
    return {name: n for name in (PINS, CAGE) if (state := save.economy.cards.get(name)) and (n := state.pile.get(ORE, 0))}


def ore(save: Save) -> int:
    return save.economy.stores[ORE].start_value


def test_a_changed_answer_takes_back_what_it_had_put_into_next() -> None:
    save, now = given(visit(start(MADE), MADE, HOUR, True).save, "pins"), HOUR
    for answer, left in (("cage", PINS), ("pins", CAGE)):
        save = advance(save, MADE, now := now + 3 * HOUR).save
        assert waiting(save) == [left] == list(piles(save))
        whole = ore(save) + sum(piles(save).values())
        save = given(save, answer)
        assert waiting(save) == [answer] and not piles(save) and ore(save) == whole
    while waiting(save):
        save = advance(save, MADE, now := now + HOUR).save
    save = given(save, "cage")
    assert save.economy.cards[PINS].trip and waiting(save) == ["cage"], "what has begun goes on"
