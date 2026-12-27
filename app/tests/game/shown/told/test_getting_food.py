"""While the pot is dry the row of a person or crew says they are getting food (EN56, ruling 575), and nobody else's does. The loop runs
every town here dry by itself."""
from dataclasses import replace

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.conditions import Atom, Case, Fact, Op
from ashfall_app.design.ids import PLAYER, EffectId, PersonId
from ashfall_app.economy.hands.people import getting_food
from ashfall_app.economy.state import CardState, Claim, Day, Trip
from ashfall_app.economy.stores import MEALS, put
from ashfall_app.engine.core.ids import CardId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.api import advance, view
from ashfall_app.game.save import Save
from tests.economy.hands.test_hands import WOOD, crewed, job, town
from tests.economy.kept.test_pot_hands import CARDS
from tests.economy.small import HOUR, small
from tests.economy.test_empty_stores import COOKED
from tests.game.opening.test_handover import PLAYS, made, pair
from tests.game.opening.test_standing_stands import POT, on, with_the_hearth

LUCY = PersonId("lucy")
M0, M1, M2 = PersonId("m0"), PersonId("m1"), PersonId("m2")


def dried() -> tuple[Save, Save]:
    """A play's own save with the player at other work, before its pot is emptied and a quarter of an hour after. Lucy has a row."""
    save = on(with_the_hearth(pair(PLAYS[0])[1]), POT)
    save = on(advance(save, made(), save.economy.time + HOUR).save, CardId("cut_wood"))
    economy = save.economy
    own = replace(economy.days[PLAYER], rules=())   # one would lay a load of its own, and move a rate the return has nothing to do with
    save = replace(save, economy=replace(economy, days={**economy.days, PLAYER: own, LUCY: Day(None)}),
                   page=replace(save.page, looked=replace(save.page.looked, people=frozenset({LUCY}))))
    emptied = replace(save, economy=replace(save.economy, stores={**save.economy.stores, MEALS: put(0, save.economy.time)}))
    dry = advance(emptied, made(), emptied.economy.time + HOUR // 4).save
    assert "no_meal" in dry.economy.tallies
    return save, dry


def test_not_whoever_is_out_on_a_job_or_at_an_outpost_and_not_a_crew_that_is_all_out() -> None:
    book = crewed(small(cards=(*CARDS, job("walk")), mouths=3), (WOOD, (M1,)))
    book = replace(book, people={**book.people, M2: (Case(Atom(Fact.STATE, "m2_is", Op.IS, "town"), True),)})
    loop = town(book, facts={**COOKED, (Fact.STATE, "m2_is"): "post"}, roots=20, meat=20)
    trip = Trip((M1,), (), 0, 0, {})
    loop.economy = replace(loop.economy, cards={CardId("walk"): CardState(work=Segment(0, 0, 0), trip=trip)})
    assert getting_food(loop.now().town) == {M0}


def test_not_whoever_has_the_whole_day_claimed() -> None:
    loop = town(small(cards=CARDS, mouths=2), facts=COOKED)
    loop.economy = replace(loop.economy, claims=(Claim(EffectId("owed"), M1, Segment(0, 0, 0), 40 * HOUR),))
    assert getting_food(loop.now().town) == {M0}


def test_while_the_pot_is_dry_a_store_whose_rate_the_return_changes_is_untimed() -> None:
    before, dry = dried()
    later = dry
    while "no_meal" in later.economy.tallies:
        later = advance(later, made(), later.economy.time + HOUR // 4).save
    now, then = ({s.store: s.now.rate for s in view(save, made()).stores if s.rated and s.now} for save in (dry, later))
    changed = {store for store, rate in then.items() if now[store] != rate}
    assert {"roots", "meals"} <= changed < set(then), "the return turns some rates and leaves some"
    got = view(dry, made())
    assert {s.store for s in got.stores if s.untimed} == changed
    assert {s.store for s in wire_view(got).stores if s.untimed} == changed
    assert not any(s.untimed for s in view(before, made()).stores)
