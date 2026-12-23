"""EN47 to EN49: what the board shows is what is rolled, whoever goes, and nothing but the save's seed, the card and its try decides."""
from collections import Counter
from dataclasses import replace
from fractions import Fraction
from itertools import combinations
from typing import Any

import pytest

from ashfall_app.design.cards import ByParty, Card, Outcome
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Fact
from ashfall_app.design.ids import EffectId, OutcomeId, PersonId
from ashfall_app.economy.cardlife.odds import roll
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.skills.tops import steps as levels
from ashfall_app.economy.state import Learned
from ashfall_app.economy.steps import begin, odds
from ashfall_app.engine.core.ids import CardId, SkillId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.api import advance, party
from ashfall_app.game.save import Save
from ashfall_app.game.screen import Odds, Party
from tests.economy.cardlife.test_parties import A, B, walk
from tests.economy.small import DAY, HOUR
from tests.economy.towns import facts_of
from tests.game.joined import start
from tests.game.test_send import WALK, made as game_of, sent

THIRDS = tuple(Outcome(OutcomeId(n), ALWAYS, (Case(ALWAYS, Fraction(odds)),), {}) for n, odds in (("won", "0.5"), ("lost", "0.3"), ("hurt", "0.2")))
FIRST_HOURS = ("hunt_wolf", "stand_wolves", "stand_open", "stand_last", "hunt_lone", "hunt_bear", "search_dark")
LIFT = EffectId("i-4/r_combat_top_i4")


def shown(save: Save, game: Catalogue, *people: PersonId) -> Odds:
    said = party(save, game, WALK, people)
    assert isinstance(said, Party) and said.odds
    return said.odds


def ended(save: Save, game: Catalogue, *stops: int) -> OutcomeId | None:
    for at in stops:
        save = advance(save, game, at).save
    return next(f.outcome for f in save.story.owed if f.card == WALK)


def risky(**more: Any) -> Card:
    return walk(outcomes=THIRDS, **more)


def test_what_is_shown_is_what_comes_over_many_seeds() -> None:
    game = game_of(risky())
    save = start(game)
    gone = state_of(sent(save, game, A).economy, WALK)
    rolls = 4000
    came = Counter(roll(n, WALK, gone.turns, gone.chances) for n in range(rolls))
    for name, chance in shown(save, game, A).chances:
        assert abs(came[name] / rolls - chance) < 0.03, came
    for n in range(5):
        assert ended(sent(replace(save, seed=n), game, A), game, 2 * DAY) == roll(n, WALK, gone.turns, gone.chances)


def test_looking_in_on_the_way_changes_nothing_and_a_new_try_rolls_again() -> None:
    game = game_of(risky())
    save = sent(start(game), game, A)
    assert ended(save, game, 2 * DAY) == ended(save, game, HOUR, 5 * HOUR, DAY - 1, DAY, 2 * DAY)
    chances = tuple((OutcomeId(n), x) for n, x in (("won", 5), ("lost", 3), ("hurt", 2)))
    assert len({roll(7, WALK, turn, chances) for turn in range(30)}) == 3


def test_the_board_has_the_odds_with_each_other_person_along() -> None:
    game = game_of(risky())
    said = party(start(game), game, WALK, (A,))
    assert isinstance(said, Party) and dict(said.others)[B] == said.odds


def able(card: Card) -> list[tuple[PersonId, ...]]:
    assert isinstance(card.doer, ByParty)
    return [who for n in range(max(1, card.doer.least), 5) for who in combinations(card.doer.come, n)]


@pytest.mark.parametrize("name", FIRST_HOURS)
def test_every_party_of_the_first_act_has_something_come_of_it(made: Catalogue, name: str) -> None:
    card = made.cards[CardId(name)]
    for who in able(card):
        chances = odds(begin(made, 20 * HOUR), made, facts_of(made, {}), card.id, who).chances
        assert sum(n for _, n in chances) == 1 and all(n >= 0 for _, n in chances)


@pytest.mark.parametrize(("name", "worst"), [("hunt_wolf", "knocked_down"), ("hunt_bear", "one_hurt")])
def test_a_level_takes_a_point_off_the_outcome_that_hurts_for_a_party_with_the_player(made: Catalogue, name: str, worst: str) -> None:
    lift = made.effects[LIFT]
    economy = begin(made, 20 * HOUR)
    better = replace(economy, skills={SkillId("combat"): Learned(Segment(0, levels(lift)[0], 0), (LIFT,))})
    card, facts = CardId(name), facts_of(made, {(Fact.OPENED, "i-2"): True})
    for who in able(made.cards[card]):
        was, now = (dict(odds(e, made, facts, card, who).chances) for e in (economy, better))
        assert was[OutcomeId(worst)] - now[OutcomeId(worst)] == (Fraction(1, 100) if "player" in who else 0)
