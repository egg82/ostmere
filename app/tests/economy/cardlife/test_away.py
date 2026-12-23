"""EN96: going home frees the player from an unpick at once, and what that costs the mark in progress (answer 349)."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.cards import ByParty, Card, Member
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Join, Name, Not, Op, Value
from ashfall_app.design.effects import CardTarget, Effect, Event, On, Per, PersonTarget
from ashfall_app.design.ids import PLAYER, EffectId
from ashfall_app.economy.cardlife.away import NAMING, takes
from ashfall_app.economy.cards import send, state_of
from ashfall_app.economy.state import CardShare, CardState, Day, Economy, Mix
from ashfall_app.economy.steps import Dawn, LightCame, apply, dawn
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from tests.economy.small import DAY, HOUR, OPEN, Played, begun, card, rate, small, there
from tests.economy.towns import facts_of, holding

STONE = Atom(Fact.STATE, "at_watch")
UNPICK = Atom(Fact.STATE, "way", Op.IS, "unpick")
WHO = ByParty((Case(ALWAYS, 1),), 1, (PLAYER,), (PLAYER,), Not(ALWAYS), (Member(PersonTarget(PLAYER), Not(STONE)),))


def unpick(name: str, needs: bool = True) -> Card:
    return replace(card(name, {"meals": 6}), doer=WHO, stages=3, when=UNPICK, work_hh=(Case(ALWAYS, Fraction(12)),),
                   needs={n: STONE for n in (1, 2, 3)} if needs else {}, at_share=True)


def lost(name: str, hours: int = 12) -> Effect:
    """What a half-day off the stone takes."""
    made = rate("off", On.HOURS, "x", -hours, Per.EACH, when=Join(True, (UNPICK, Not(STONE))))
    return replace(made, reaches=(CardTarget(CardId(name)),), each=(Event("game:half_day_away"),))


def facts(at_stone: bool, way: str = "unpick", naming: bool = False) -> dict[Name, Value]:
    return {**OPEN, (Fact.STATE, "at_watch"): at_stone, (Fact.STATE, "way"): way, (Fact.STATE, "full_days"): naming}


class Play:
    """One unpick, with the player's whole hand on it whenever they are at the stone. Time 0 is a dawn."""

    def __init__(self, name: str = "lift_long", hours: int = 12, loses: bool = True, also: tuple[Effect, ...] = (), needs: bool = True) -> None:
        self.id = CardId(name)
        self.made: Catalogue = small(*((lost(name, hours),) if loses else ()), *also, cards=(unpick(name, needs),))
        whole = Mix(MixId("own"), "own", (CardShare(self.id, 10_000),))
        self.economy: Economy = replace(holding(meals=30), mixes=(whole,), days={PLAYER: Day(MixId("own"))})
        self.finished = 0

    def on(self, hours: int, now: Mapping[Name, Value], seen: bool = True) -> "Play":
        """So many hours with these facts, over any dawns on the way, each after a day the player looked in on or not."""
        end = self.economy.time + hours * HOUR
        while True:
            to = min(end, (self.economy.time // DAY + 1) * DAY)
            self._run(to, now)
            if to % DAY == 0:
                due = frozenset({Dawn.VISITED} if seen else ())
                self.economy = dawn(self.economy, self.made, facts_of(self.made, now), due, 1).economy
            if to == end:
                return self

    def _run(self, to: int, now: Mapping[Name, Value]) -> None:
        if now[Fact.STATE, "at_watch"] and self.state.trip is None:
            self.economy = send(self.economy, self.id, (PLAYER,))
        loop: Played = begun(self.economy, self.made, now, {self.id: 1})
        while True:
            told = loop.run(to)
            self.finished += told is not None
            if told is None and not loop.afresh:
                break
        self.economy = loop.economy

    def opened(self, now: Mapping[Name, Value]) -> "Play":
        self.economy = apply(self.economy, self.made, facts_of(self.made, now), (LightCame(),)).economy
        return self

    @property
    def state(self) -> CardState:
        return state_of(self.economy, self.id)


HERE, HOME = facts(True), facts(False)


def test_home_halfway_through_a_mark_and_back() -> None:
    play = Play().on(1, HERE)
    assert play.state.trip and play.state.trip.people == (PLAYER,)
    play.on(5, HERE).on(0, HOME)
    assert play.state.trip is None and play.state.work is None, "at once"
    assert play.on(3, HOME).state.given == 6 * HOUR, "not yet half a day"
    play.on(5, HERE)
    assert play.finished == 0
    play.on(1, HERE)
    assert (play.finished, play.state.stage) == (1, 1), "the six hours done before count"
    assert there(play.economy, "meals") + Fraction(play.state.pile.get(StoreId("meals"), 0)) == 18, "one price a mark, the next is begun"


def test_each_half_day_away_takes_work_and_never_below_none() -> None:
    play = Play(hours=2).on(8, HERE).on(11, HOME).on(0, HERE)
    assert play.state.work and play.state.work.start_value == 8 * HOUR
    for away, left in ((12, 6), (24, 4), (36, 2), (48, 0), (96, 0)):
        play = Play(hours=2).on(8, HERE).on(away, HOME).on(0, HERE)
        assert play.state.work and play.state.work.start_value == left * HOUR, away


def test_two_marks_done_and_one_begun() -> None:
    play = Play().on(28, HERE)
    assert (play.finished, play.state.stage) == (2, 2)
    play.on(60, HOME)
    assert play.state.stage == 2, "a finished mark stays built"
    play.on(11, HERE)
    assert play.finished == 2, "the four hours of the third are lost"
    assert play.on(1, HERE).finished == 3


def test_a_change_to_breaking_and_back() -> None:
    play = Play().on(28, HERE).on(48, facts(True, "break"))
    assert (play.finished, play.state.stage, play.state.trip) == (2, 2, None), "nobody unpicks a stone that is to be broken"
    assert play.state.given == 4 * HOUR
    play.on(48, facts(False, "break"))
    assert (play.state.stage, play.state.given) == (2, 4 * HOUR)
    assert play.on(8, HERE).finished == 3


def test_nothing_is_lost_while_the_game_is_closed() -> None:
    play = Play(hours=2).on(8, HERE).on(16, HOME)
    assert play.state.given == 6 * HOUR, "the day they went home they had looked in"
    play.on(10 * 24, HOME, seen=False)
    assert play.state.given == 6 * HOUR
    play.on(14, HOME).opened(HOME).on(1, HOME).on(0, HERE)
    assert play.state.work and play.state.work.start_value == 6 * HOUR, "nor from the dawn until the game was opened"


def test_nothing_is_lost_on_the_days_of_the_naming() -> None:
    play = Play(hours=2).on(8, HERE).on(72, facts(False, naming=True))
    assert play.state.trip is None and play.state.given == 8 * HOUR
    after = play.on(12, HOME).on(0, HERE).state.work
    assert after and after.start_value == 6 * HOUR, "the days after it count again"


def test_a_rate_of_none_that_takes_over_stops_the_loss() -> None:
    waits = Atom(Fact.STATE, "ward_waits")
    none = replace(lost("lift_long", 0), id=EffectId("none"), when=waits, takes_over=(EffectId("off"),))
    held = {**HOME, (Fact.STATE, "ward_waits"): True}
    play = Play(hours=2, also=(none,)).on(8, HERE).on(72, held)
    assert (play.state.given, play.state.away_since) == (8 * HOUR, None), "no clock runs for a sum of none"
    play = Play(hours=2, also=(none,)).on(8, HERE).on(24, HOME).on(72, held).on(0, HERE)
    assert play.state.work and play.state.work.start_value == 4 * HOUR, "the two half-days before it took over still count"
    play = Play(hours=2, also=(none,)).on(8, HERE).on(72, held).on(12, HOME).on(0, HERE)
    assert play.state.work and play.state.work.start_value == 6 * HOUR, "and the loss goes on once it stops"


def test_an_unpick_that_no_rate_reaches_waits_and_loses_nothing() -> None:
    for name in ("lens_lift", "row_lift", "copy_ewer"):
        play = Play(name, loses=False).on(8, HERE).on(100, HOME)
        assert play.state.trip is None and play.state.given == 8 * HOUR
        assert play.on(4, HERE).finished == 1


def test_a_span_away_cut_anywhere_loses_the_same() -> None:
    cut = Play(hours=2).on(11, HERE)
    for hours in (1, 7, 5, 3, 13, 1, 10):
        cut.on(hours, HOME)
    assert cut.economy == Play(hours=2).on(11, HERE).on(40, HOME).economy


def test_a_card_that_leaves_the_player_out_isnt_begun_again() -> None:
    """Nothing it needs holds it back here: only who it leaves out does."""
    play = Play(loses=False, needs=False).on(8, HERE).on(100, HOME)
    assert play.state.trip is None and play.state.work is None
    assert play.on(4, HERE).finished == 1


def test_the_real_unpicks_and_the_rate_that_takes(made: Catalogue) -> None:
    assert NAMING in made.states
    unpicks = {c.id for c in made.cards.values() if c.at_share}
    assert len(unpicks) == 8
    for name in unpicks:
        job = made.cards[name]
        assert isinstance(job.doer, ByParty) and job.doer.come == (PLAYER,) and job.work_hh and job.hours_out is None
    off = {**OPEN, (Fact.STATE, "ward_way"): "unpick", (Fact.STATE, "ward_is"): "shut", (Fact.STATE, "at_watch"): False, (Fact.OPENED, "iv-3"): True}
    town = begun(holding(), made, off).now().town
    assert {name: takes(town, name) for name in unpicks if takes(town, name)} == {"lift_long": 12 * HOUR, "lift_short": 12 * HOUR}
