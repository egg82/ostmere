"""EN44's `best` on jobs with odds: the least harm in all, then the least of the worst, on small towns and on the real sheets."""
from collections.abc import Callable, Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByParty, Card, Outcome
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Op, Value
from ashfall_app.design.effects import On
from ashfall_app.design.ids import PLAYER, OutcomeId, PersonId, StateId
from ashfall_app.economy.cardlife import standing
from ashfall_app.economy.cardlife.parties import party_now
from ashfall_app.economy.cardlife.odds import Odds, odds_now
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import CardShare, Day, Economy, Me, Mix, PartyRule, Pick
from ashfall_app.economy.stores import Town
from ashfall_app.economy.went import HOME
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from tests.economy.cardlife.test_parties import NEVER, WALK, A, B, C
from tests.economy.cardlife.test_standing import BEST, job, picks, ruled
from tests.economy.small import DAY, HOUR, Played, line
from tests.economy.towns import holding

JOHN, MARTIN, DAVY = (PersonId(p) for p in ("john", "martin", "davy"))
STAND, SPAR = CardId("last_stand"), CardId("spar")


def comes(name: str, of: dict[PersonId, str], harms: bool = False, worst: bool = False) -> Outcome:
    odds = tuple(Case(Atom(Fact.SENT, WALK, Op.IS, str(p)), Fraction(n)) for p, n in of.items())
    return Outcome(OutcomeId(name), ALWAYS, odds, {}, worst=worst, harms=harms)


def test_the_least_harm_in_all_goes_before_the_best_chance_of_the_good_outcome() -> None:
    odds = (comes("good", {A: "0.6", B: "0.4", C: "0.3"}), comes("away", {A: "0", B: "0.3", C: "0.5"}),
            comes("hurt", {A: "0.2", B: "0.05", C: "0.1"}, True, True), comes("sick", {A: "0.2", B: "0.25", C: "0.1"}, True))
    assert picks(ruled(BEST), job(outcomes=odds)) == ((C,), None)


def test_with_as_much_harm_the_least_of_the_worst_goes_and_then_the_most_rested() -> None:
    odds = (comes("good", {A: "0.7", B: "0.6", C: "0.6"}), comes("hurt", {A: "0.2", B: "0.2", C: "0.2"}, True),
            comes("lost", {A: "0.1", B: "0", C: "0"}, worst=True), comes("away", {A: "0", B: "0.2", C: "0.2"}))
    assert picks(ruled(BEST, home={B: 9, C: 3}), job(outcomes=odds)) == ((C,), None)
    assert picks(ruled(BEST, home={B: 3, C: 9}), job(outcomes=odds)) == ((B,), None)


def test_whoever_nothing_can_come_of_it_for_is_never_the_best() -> None:
    odds = (comes("good", {B: "0.5"}), comes("hurt", {B: "0.5"}, True, True))
    assert picks(ruled(BEST), job(outcomes=odds)) == ((B,), None)


def real(made: Catalogue, *waits_for: str) -> Catalogue:
    """The sheet's own card with its own odds and rates on odds, open from the start and wanting some wood, and a line that trains Combat."""
    card = made.cards[STAND]
    assert isinstance(card.doer, ByParty)
    wood = {StoreId(s): Fraction(20) for s in waits_for}
    card = replace(card, when=ALWAYS, doer=replace(card.doer, leaves_out=(), waits=NEVER), inputs=(Case(ALWAYS, wood),))
    spar = replace(line("spar", {"dry_wood": 1}), skill=made.cards[CardId("practice_combat")].skill)
    odds = {e.id: e for e in made.effects.values() if e.on is On.ODDS or e.id.endswith("/r_combat_top")}
    odds = {i: replace(e, when=ALWAYS) if e.on is On.TOP else e for i, e in odds.items()}
    people = {p: (Case(ALWAYS, p in (JOHN, MARTIN, "elizabeth")),) for p in made.people}
    return replace(made, cards={STAND: card, SPAR: spar}, effects=odds, people=people, questions={}, states={}, crews=(), bill=())


def town_of(made: Catalogue) -> Played:
    mix = Mix(MixId("own"), "own", (CardShare(SPAR, 10_000),))
    economy = replace(holding(dry_wood=0), mixes=(mix,), days={PLAYER: Day(mix.id)}, tallies={HOME + PLAYER: 0})
    return Played(replace(economy, orders=replace(economy.orders, parties=(PartyRule(Pick.BEST, None, me=Me.ANY),))), made, {(Fact.OPENED, "i-2"): True})


def test_on_the_real_card_whoever_it_cant_harm_goes(made: Catalogue) -> None:
    """The first outcome of its sheet can't come of a party of Davy, which is why the first outcome is no measure."""
    game = real(made)
    game = replace(game, people={**game.people, DAVY: (Case(ALWAYS, True),)})
    loop = town_of(game)
    assert party_now(loop.now().town, game.cards[STAND]).people == (DAVY,)


def left(made: Catalogue, step: int, begins: Callable[[], None] = lambda: None) -> tuple[Economy, tuple[PersonId, ...]]:
    loop, end = town_of(real(made, "dry_wood")), DAY
    for to in range(step, end + 1, step):
        begins()
        while loop.run(to) is not None or loop.economy.time < to:
            pass
    trip = state_of(loop.economy, STAND).trip
    return loop.economy, trip.people if trip else ()


def test_on_the_real_card_one_step_picks_whom_many_do(made: Catalogue, monkeypatch: pytest.MonkeyPatch) -> None:
    """The player is no better than the rest and less rested as it begins, and is better by the time the wood is there: a level of Combat came on the way."""
    whole, many = left(made, DAY), left(made, HOUR // 2)
    assert whole == many and whole[1] == (PLAYER,)
    kept = dict[tuple[PersonId, ...], Odds]()

    def once_a_step(town: Town, card: Card, party: tuple[PersonId, ...], settings: Mapping[StateId, Value]) -> Odds:
        return kept.setdefault(party, odds_now(town, card, party, settings))
    monkeypatch.setattr(standing, "odds_now", once_a_step)
    assert left(made, DAY, kept.clear) != left(made, HOUR // 2, kept.clear), "a rank kept for a whole step is caught"
