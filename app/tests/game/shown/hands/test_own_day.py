"""A crew of one named person is that person's row and day (SC72): the view says whose it is, saved or not, and the wire names it after them."""
from dataclasses import replace


from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.cards import Crew, Member
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import PersonId, StretchId
from ashfall_app.economy.hands.people import Folk
from ashfall_app.economy.state import CardShare, Day, Mix
from ashfall_app.engine.core.ids import MixId
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from tests.game.shown.test_people_listed import ANN, BOB, CUT, HEARTH, N1, begun, game, late, listed
from tests.story.conftest import made

__all__ = ["made"]


def sole(made: Catalogue) -> PersonId:
    [member] = next(c for c in made.crews if c.crew == N1).members
    assert isinstance(member.who, PersonTarget)
    return member.who.person


def crew(size: int) -> Catalogue:
    made = game(CUT)
    record = Crew(HEARTH, ALWAYS, None, tuple(Member(PersonTarget(p), ALWAYS) for p in (ANN, BOB)[:size]), size, (), StretchId("i-0"))
    return replace(made, crews=(record,))


def test_one_who_is_not_met_is_named_by_no_day():
    one = crew(1)
    got, _ = listed(begun(one), one)
    assert [d.person for d in got.days if d.person] == []


def test_what_their_row_shows_is_what_their_hands_do(made: Catalogue):
    save, who = late(made, 2), sole(made)
    days = {k: v for k, v in save.economy.days.items() if k != N1}
    mix = Mix(MixId("hers"), "hers", (CardShare(CUT, 10_000),))
    economy = replace(save.economy, mixes=(*save.economy.mixes, mix), days={**days, who: Day(mix.id)})
    town = Seam().town(economy, made, facts_of(replace(save, economy=economy), made, Seam()))
    assert set(Folk(town).day_of(who)[0]) == {CUT}
