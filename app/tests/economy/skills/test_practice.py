"""`practice_hh`: "hand-hours that count toward the skill beside its work_hh, once when the card finishes, for the player if they were
on it"."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.cards import ByParty, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import PLAYER, EffectId, PersonId
from ashfall_app.economy.cards import finish
from ashfall_app.economy.loop import NOW
from ashfall_app.economy.skills.tops import lift_of
from ashfall_app.economy.state import CardState, Economy, Learned, Trip
from ashfall_app.engine.core.ids import CardId
from ashfall_app.engine.core.segments import Segment
from tests.economy.small import HOUR, OPEN, Played, card, small
from tests.economy.skills.test_skills import CRAFT, lift, skilled
from tests.economy.towns import holding

MARTIN = PersonId("martin")
PARTY = ByParty((Case(ALWAYS, 1),), 1, (PLAYER, MARTIN), (MARTIN,), ALWAYS, ())
STAND = replace(skilled(card("stand")), doer=PARTY, stages=1, work_hh=(Case(ALWAYS, Fraction(0)),), practice_hh=Fraction(6))


def learned(job: Card, who: PersonId, stage: int = 0, had: int = 0) -> int:
    """Hand-seconds of craft after one more stage is done by `who`."""
    economy = replace(holding(), skills={CRAFT: Learned(Segment(0, had, 0), lifts=(EffectId("top"),))},
                      cards={job.id: CardState(stage, trip=Trip((who,), (), 0, 0, {}))})
    after, _ = finish(Played(economy, small(lift("top"), cards=(job,)), OPEN, NOW).now().town, job)
    return after.skills[CRAFT].work.start_value


def test_it_counts_whole_for_the_player_and_never_for_somebody_else() -> None:
    assert (learned(STAND, PLAYER), learned(STAND, MARTIN)) == (6 * HOUR, 0)


def test_it_counts_once_as_the_last_stage_is_done() -> None:
    twice = replace(STAND, stages=2)
    assert (learned(twice, PLAYER), learned(twice, PLAYER, 1)) == (0, 6 * HOUR)


def test_nothing_is_kept_past_the_top() -> None:
    assert learned(STAND, PLAYER, had=16 * HOUR) == 19 * HOUR


def test_a_real_stand_teaches_whoever_stood(made: Catalogue) -> None:
    taught = {c.id: c.practice_hh for c in made.cards.values() if c.practice_hh}
    assert taught == {CardId(c): 6 for c in ("stand_wolves", "stand_open", "stand_last")}
    lifts = {s: next(e.id for e in made.effects.values() if lift_of(e) == s) for name in taught for s in [made.cards[name].skill[0].value] if s}
    skills = {s: Learned(Segment(0, 0, 0), lifts=(lift,)) for s, lift in lifts.items()}

    def after(who: PersonId, name: CardId) -> Economy:
        economy = replace(holding(), skills=skills, cards={name: CardState(trip=Trip((who,), (), 0, 0, {}))})
        return finish(Played(economy, made, OPEN, NOW).now().town, made.cards[name])[0]
    for name in taught:
        assert [sum(s.work.start_value for s in after(who, name).skills.values()) for who in (PLAYER, MARTIN)] == [6 * HOUR, 0], name
