"""An answer of the opening puts the cards it names at the front of the player's queue (main's design/people/townsfolk.txt, "Queued one-off")."""
import json
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found
from ashfall_app.design.compile.checks import problems
from ashfall_app.design.ids import PLAYER, BeatId
from ashfall_app.economy.state import CardShare, CardState, MixRule, Otherwise, QueuedTap
from ashfall_app.engine.core.ids import AnswerId, CardId, MixId, OfferId
from ashfall_app.game.actions import GiveAnswer, SaveMix, Send, SetQueue, SetRules
from ashfall_app.game.api import advance
from ashfall_app.story.state import Since
from tests.design.opening.opening_sheets import first_two
from tests.economy.small import HOUR
from tests.game.opening.player import CREW, Player, begun, catalogue

ASKED, WALK, HERS, REST = OfferId("o_cart_opening"), CardId("walk_ridge"), CardId("n1_walk_ridge"), CardId("rest")
DONE = (CardId("search_coat"), CardId("knap_edge"), CardId("take_stock"), CardId("build_shelter"))
SEEN = (BeatId("offer_o_cart"), BeatId("t_tired"), BeatId("t_hungry"))


def asked(made: Catalogue) -> Player:
    """The question on the page, and nothing else set or running."""
    play = begun(made)
    now, told = play.save.economy, play.save.story
    play.save = replace(play.save, economy=replace(now, cards={**now.cards, **{card: CardState(stage=1) for card in DONE}}),
                        story=replace(told, seen={**told.seen, **{beat: Since(0, 1) for beat in SEEN}}))
    for at in (1, 2):  # the scenes that this brings, and then what waits for them to be read
        play.step(at)
    assert ASKED in play.save.story.asked
    return play


def answered(play: Player, answer: str) -> int:
    at = play.save.economy.time
    assert play.do(at, GiveAnswer(ASKED, AnswerId(answer))), play.refused
    return at


def finished(play: Player, to: int) -> dict[CardId, int]:
    return {done.card: done.at for done in advance(play.save, play.made, to).finished}


def test_with_the_hands_free_the_card_starts_as_the_answer_is_given() -> None:
    play = asked(catalogue()[0])
    at = answered(play, "go")
    assert finished(play, at + 4 * HOUR)[WALK] == at + 4 * HOUR


def test_a_job_under_way_has_the_hands_to_its_end_and_the_card_is_next() -> None:
    play = asked(catalogue()[0])
    assert play.do(play.save.economy.time, Send(REST, ())), play.refused
    at = answered(play, "go")
    assert play.save.economy.days[PLAYER].tap == REST
    assert play.save.economy.orders.queue == (QueuedTap(WALK, answered=True), QueuedTap(REST, began=0, taps=1))
    done = finished(play, at + 4 * HOUR + 60)
    assert at < done[REST] and done[WALK] == done[REST] + 4 * HOUR


def test_it_goes_before_what_was_queued_which_stays() -> None:
    play = asked(catalogue()[0])
    now = play.save.economy.time
    assert play.do(now, Send(REST, ())) and play.do(now, SetQueue((QueuedTap(REST, times=2),))), play.refused
    answered(play, "go")
    assert play.save.economy.orders.queue == (QueuedTap(WALK, answered=True), QueuedTap(REST, times=2, began=0, taps=1))


@pytest.mark.parametrize("ruled", [False, True])
def test_the_other_answer_leaves_the_players_queue_and_its_crew_sets_out_whatever_its_rules(ruled: bool) -> None:
    """Main's answer puts a rule for the walk before her others. Here a card with stages goes before any rule by itself."""
    play = asked(catalogue()[0])
    now = play.save.economy.time
    if ruled:
        alone = MixId("forage")
        assert play.do(now, SaveMix(alone, (CardShare(CardId("n1_forage"), 10_000),), "forage"))
        assert play.do(now, SetRules(CREW, (MixRule(Otherwise(), alone),))), play.refused
    at = answered(play, "she_goes")
    assert play.save.economy.orders.queue == () and finished(play, at + 4 * HOUR)[HERS] == at + 4 * HOUR


@pytest.mark.parametrize(("sheet", "queues", "says"), [("i-1", ["walk_ridge"], "only an answer of the opening"), ("i-0", ["no_such_card"], "no_such_card"),
                                                       ("i-0", ["gather_wood"], "gather_wood")])
def test_the_compiler_refuses_it_in_a_later_stretch_and_a_card_that_no_tap_starts(sheet: str, queues: list[str], says: str) -> None:
    found = first_two()
    offers = [json.loads(line) for line in found[f"{sheet}/offers.jsonl"].splitlines()]
    offers[0]["answers"][0]["queues"] = queues
    found[f"{sheet}/offers.jsonl"] = "\n".join(json.dumps(r) for r in offers)
    made, _ = compile_found(found)
    (fault,) = [p for p in problems(made, {}) if " queues " in p and offers[0]["id"] in p]
    assert says in fault
