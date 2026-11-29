"""A fighting trip's count (engine design/combat/fights.txt, "A fighting trip's count"; week-six-plan item 4b): unit tests beside
the implementation. A card's fight names `fought`, which rises one unit on every completion whatever the odds, while its
makes come on the won share and its inputs are spent either way; a card with no fight (its town twin) may add to it in
its outcome, and nothing else may make it."""
from collections.abc import Callable
from dataclasses import replace

import pytest

from ashfall_app.engine import (
    QUANTITY_SCALE as Q, ActionId, AfterTime, Amount, CardDef, CardId, CardShare, FightDef, Flow, InvalidRulesError,
    LaneDef, LaneId, Mix, MixId, Outcome, PacingCurve, Rules, Save, SaveMix, SideDef, SideId, StandingDef, StoreDef,
    StoreId, SwitchMix, TapCard, ThreatDef, ThreatId, TriggerDef, TriggerId, advance, decide, new_save, validate_rules,
    view,
)

COUNT, ORE, LOST, POST, OTHER_LOST = (StoreId(n) for n in ("count", "ore", "lost", "post", "other_lost"))
WALK, TWIN = CardId("walk"), CardId("town_walk")
SIDE, CRAWLER, TOWN = SideId("walker"), ThreatId("crawler"), LaneId("town")
HOUR = 3600
STORES = (COUNT, ORE, LOST, POST, OTHER_LOST)


def world(side: int = 10, *, twin: CardDef | None = None, extra: tuple[CardDef, ...] = (),
          triggers: tuple[TriggerDef, ...] = (), standing: tuple[StandingDef, ...] = ()) -> Rules:
    """At side 10 against threat 10 half the walks are lost; at side 0 every one is."""
    walk = CardDef(WALK, HOUR, inputs=(Amount(POST, 2 * Q),), outcome=Outcome(stores=(Amount(ORE, 2 * Q),)),
                   fight=FightDef(SIDE, CRAWLER, LOST, fought=COUNT))
    town = twin or CardDef(TWIN, 4 * HOUR, lane=TOWN, inputs=(Amount(POST, 2 * Q),),
                           outcome=Outcome(stores=(Amount(ORE, 2 * Q), Amount(COUNT, Q))))
    r = Rules(tuple(StoreDef(s, 10**6 * Q, 10**5 * Q if s == POST else 0) for s in STORES), (), standing,
              PacingCurve((10**15,)), cards=(walk, town, *extra), triggers=triggers, lanes=(LaneDef(TOWN),),
              sides=(SideDef(SIDE, side),), threats=(ThreatDef(CRAWLER, 10),))
    validate_rules(r)
    return r


def whole(s: Save, store: StoreId) -> float:
    return next(x.segment.start_value for x in s.stores if x.store == store) / Q


def mixed(r: Rules, until: int) -> Save:
    mix = Mix(MixId("walks"), (CardShare(WALK, 10_000),))
    s = decide(decide(new_save(r), r, 0, SaveMix(mix)), r, 0, SwitchMix(mix.id))
    return advance(s, r, until)


def test_a_lost_walk_adds_to_the_count_makes_nothing_and_spends_its_inputs() -> None:
    r = world(side=0)
    s = advance(decide(new_save(r), r, 0, TapCard(WALK)), r, HOUR)
    assert (whole(s, COUNT), whole(s, ORE), whole(s, LOST)) == (1, 0, 1)
    assert whole(s, POST) == 10**5 - 2


def test_the_count_rises_on_every_walk_whatever_the_odds_and_the_makes_on_the_won_share() -> None:
    s = mixed(world(), 10 * HOUR)
    assert (whole(s, COUNT), whole(s, LOST), whole(s, ORE)) == (10, 5, 10)
    assert whole(mixed(world(side=0), 10 * HOUR), COUNT) == 10


def test_the_twin_adds_the_same_one_to_the_count_and_does_not_fight() -> None:
    r = world()
    s = advance(decide(new_save(r), r, 0, TapCard(TWIN)), r, 4 * HOUR)
    assert (whole(s, COUNT), whole(s, LOST), whole(s, ORE)) == (1, 0, 2)
    assert [f.runner for f in view(s, r).fights] == [WALK]


def test_watched_and_away_land_the_same_count() -> None:
    r = world()
    away = mixed(r, 9 * HOUR + 1234)
    mix = Mix(MixId("walks"), (CardShare(WALK, 10_000),))
    s = decide(decide(new_save(r), r, 0, SaveMix(mix)), r, 0, SwitchMix(mix.id))
    for t in range(0, 9 * HOUR + 1234, 457):
        s = advance(s, r, t)
        view(s, r)
    s = advance(s, r, 9 * HOUR + 1234)
    assert [whole(s, x) for x in STORES] == [whole(away, x) for x in STORES]


def _fighter(card: CardId) -> CardDef:
    return CardDef(card, HOUR, outcome=Outcome(stores=(Amount(COUNT, Q),)), fight=FightDef(SIDE, CRAWLER, OTHER_LOST))


@pytest.mark.parametrize("label,build,message", [
    ("a trigger's outcome", lambda: world(triggers=(TriggerDef(TriggerId("t"), AfterTime(1), Outcome(stores=(Amount(COUNT, Q),))),)),
     "walk: tally store count is made by an outcome"),
    ("a standing action's line", lambda: world(standing=(StandingDef(ActionId("a"), makes=(Flow(COUNT, 1),)),)),
     "walk: tally store count is on another runner's line"),
    ("another fight card's outcome", lambda: world(extra=(_fighter(CardId("other")),)),
     "walk: tally store count is made by an outcome"),
    ("a twin's flow", lambda: world(twin=CardDef(TWIN, HOUR, lane=TOWN, makes=(Flow(COUNT, 1),))),
     "walk: tally store count is on another runner's line"),
])
def test_anything_else_making_the_count_is_refused(label: str, build: Callable[[], Rules], message: str) -> None:
    with pytest.raises(InvalidRulesError, match=message):
        build()


def test_a_standing_fights_tally_still_takes_no_outcome() -> None:
    """The control: only a card's `fought` gains the twin's outcome; a standing fight's tally stays its line's alone."""
    raid = StandingDef(ActionId("raid"), fight=FightDef(SIDE, CRAWLER, OTHER_LOST, fought=StoreId("raids"), per_hour=10**6))
    r = world()
    with pytest.raises(InvalidRulesError, match="raid: tally store raids is made by an outcome"):
        validate_rules(replace(r, stores=(*r.stores, StoreDef(StoreId("raids"), 10**6 * Q)), standing=(raid,),
                               cards=(*r.cards, CardDef(CardId("x"), HOUR, outcome=Outcome(stores=(Amount(StoreId("raids"), Q),))))))
