"""EN51: work goes on while the game is closed, but a card that could hurt or kill somebody stops one step short until a visit."""
import random
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest

from ashfall_app.design.cards import Card, Outcome, SetTo
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Not, Op
from ashfall_app.design.ids import PLAYER, OutcomeId, StateId
from ashfall_app.economy.cardlife.odds import HARM, can_hurt, roll
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.state import Learned
from ashfall_app.economy.steps import town
from ashfall_app.engine.core.ids import SkillId, StoreId
from ashfall_app.game.actions import Refusal, Why
from ashfall_app.game.api import advance, forecast, party, visit
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.screen import Party
from tests.economy.cardlife.test_parties import A, B, walk
from tests.economy.cardlife.test_odds_points import LIFT
from tests.economy.small import DAY, HOUR
from tests.game.joined import start
from tests.game.test_send import WALK, made as game_of, out, sent, why
from tests.story.small import state

HURT = {StateId("player_is"): SetTo("hurt")}


def comes(name: str, odds: str, when: Condition = ALWAYS, **sets: SetTo) -> Outcome:
    return Outcome(OutcomeId(name), when, (Case(ALWAYS, Fraction(odds)),), {StateId(s): to for s, to in sets.items()})


def risky(when: Condition = ALWAYS, **more: Any) -> Card:
    return walk(outcomes=(comes("won", "0.5"), replace(comes("hurt", "0.5", when), sets=HURT)), **more)


def game_with(card: Card) -> Catalogue:
    game = game_of(card)
    return replace(game, states={**game.states, StateId("player_is"): state("player_is")})


def done(save: Save) -> int:
    return state_of(save.economy, WALK).stage


def test_it_stops_one_step_short_for_as_long_as_the_game_is_closed_and_finishes_at_the_visit() -> None:
    game = game_with(risky())
    gone = sent(start(game), game, A)
    away = advance(gone, game, 30 * DAY)
    assert WALK not in {f.card for f in away.finished} and done(away.save) == 0 and out(away.save) == (A,)
    assert WALK not in {f.card for f in away.save.story.owed}
    seen = visit(away.save, game, 30 * DAY, True)
    state_then = state_of(gone.economy, WALK)
    assert done(seen.save) == 1 and out(seen.save) == ()
    ended = [e.result.finish for e in seen.ended if e.result.finish.card == WALK]
    assert [r.outcome for r in ended] == [roll(gone.seed, WALK, state_then.turns, state_then.chances)]
    assert [r.at for r in ended] == [30 * DAY]


def test_with_the_page_open_it_finishes_as_the_page_next_asks() -> None:
    game = game_with(risky(hours=1))
    save = visit(sent(start(game), game, A), game, 1800, False).save
    seen = visit(save, game, HOUR + 60, False)
    assert not seen.opened and done(seen.save) == 1


def test_one_that_cannot_hurt_this_party_finishes_while_the_game_is_closed() -> None:
    game = game_with(risky(when=Atom(Fact.SENT, str(WALK), Op.IS, str(B))))
    assert done(advance(sent(start(game), game, A), game, 2 * DAY).save) == 1
    assert done(advance(sent(start(game), game, B), game, 2 * DAY).save) == 0
    never = game_with(walk(outcomes=(comes("won", "1"), replace(comes("hurt", "0"), sets=HURT))))
    assert done(advance(sent(start(never), never, A), never, 2 * DAY).save) == 1


def test_a_card_that_goes_again_by_itself_makes_one_trip_a_visit() -> None:
    game = game_with(risky(stages=None, brings={StoreId("fat"): 2}))
    away = advance(sent(start(game), game, A), game, 10 * DAY).save
    seen = visit(away, game, 10 * DAY, True).save
    assert done(away) == 0 and done(seen) == 1 and out(seen) == (A,)
    assert done(advance(seen, game, 20 * DAY).save) == 1


@pytest.mark.parametrize("card", [risky(), risky(hours=None), risky(stages=2)], ids=["gone", "by the hour", "two stages"])
def test_a_span_cut_anywhere_stops_at_the_same_place(card: Card) -> None:
    game = game_with(card)
    save, end = sent(start(game), game, A), 5 * DAY
    whole = advance(save, game, end).save
    assert state_of(whole.economy, WALK).held and not state_of(whole.economy, WALK).lit
    for seed in range(3):
        cut = save
        for stop in sorted((*random.Random(seed).sample(range(end), 8), 12 * HOUR, DAY)):
            cut = advance(cut, game, stop).save
        assert advance(cut, game, end).save == whole


def on_the_walk(save: Save, game: Catalogue) -> bool:
    there = town(save.economy, game, facts_of(save, game, Seam()))
    return any(WALK in plan for worker in hands_now(there) for plan in worker.plans)


def test_nobody_works_or_learns_on_one_that_has_stopped() -> None:
    skilled = risky(hours=None, skill=(Case[SkillId | None](ALWAYS, SkillId("combat")),))
    game = game_with(skilled)
    game = replace(game, effects={**game.effects, LIFT.id: LIFT})
    save = sent(start(game), game, PLAYER)
    risen = replace(save.economy, skills={SkillId("combat"): Learned(lifts=(LIFT.id,))})
    stopped, gone = (advance(replace(save, economy=risen), game, days * DAY).save for days in (2, 6))
    at_the_stop, later = stopped.economy, gone.economy
    assert on_the_walk(replace(save, economy=risen), game) and not on_the_walk(stopped, game)
    learned, since = (economy.skills[SkillId("combat")].work.start_value for economy in (at_the_stop, later))
    assert state_of(at_the_stop, WALK).held and learned > 0 and since == learned
    assert state_of(at_the_stop, WALK).work == state_of(later, WALK).work


def test_what_lands_if_nobody_looks_in_says_when_they_are_back() -> None:
    game = game_with(risky())
    got = forecast(sent(start(game), game, A), game, 3 * DAY)
    assert not isinstance(got, Refusal) and next(x.at for x in got.landings if x.card == WALK) == DAY


def test_a_party_of_whom_nothing_can_come_is_refused_and_nothing_raises() -> None:
    game = game_with(walk(outcomes=(comes("won", "1", Not(ALWAYS)),)))
    save = start(game)
    said = party(save, game, WALK, (A,))
    assert isinstance(said, Party) and said.refusal and said.refusal.why is Why.GREYED
    assert said.odds and not said.odds.chances
    assert why(save, game, A).why is Why.GREYED and out(advance(save, game, 2 * DAY).save) == ()


NEVER_HURT = {"hunt_lone", "walk_1", "hunt_boar", "first_cart", "hunt_rut", "push_gallery", "drive_elk", "street_walk", "tahr_hunt",
              "walk_gully", "walk_ring", "walk_rocks", "north_walk", "scarp_walk"}
"""Read one by one in the sheets. A card that is new here is read, then named here or its state in odds.HARM."""


def test_what_can_hurt_is_what_the_outcome_says_and_a_worst_one_need_not() -> None:
    made = game_of(risky())
    said = walk(outcomes=(comes("won", "1"), replace(comes("lost", "1"), harms=True), replace(comes("hurt", "1"), worst=True)))
    assert can_hurt(made, said, ((OutcomeId("lost"), 1),))
    assert not can_hurt(made, said, ((OutcomeId("lost"), 0), (OutcomeId("hurt"), 1), (OutcomeId("won"), 1)))


def test_every_real_card_that_can_hurt_somebody_is_known_to(made: Catalogue) -> None:
    cards = [card for card in made.cards.values() if card.outcomes]
    calm = {str(c.id) for c in cards if not can_hurt(made, c, tuple((o.id, 1) for o in c.outcomes))}
    assert calm == NEVER_HURT
    told = {state for card in cards for o in card.outcomes for state in o.sets}
    assert HARM.keys() <= told
