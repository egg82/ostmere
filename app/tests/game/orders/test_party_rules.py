"""EN44 through the player's own door: rules for jobs with one place are set, kept, shown and refused."""
from dataclasses import replace

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact, Not, Op
from ashfall_app.design.ids import BeatId
from ashfall_app.economy.state import PartyRule, Pick
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.actions import OrderList, Refusal, SetOrder, Why
from ashfall_app.game.api import act, view
from ashfall_app.game.calendar import since
from ashfall_app.game.save import Save
from ashfall_app.game.views.choices import CardView
from tests.economy.cardlife.test_parties import NEVER, walk
from tests.game.joined import start
from tests.game.test_send import OTHER, WALK, made, out

ALL = PartyRule(Pick.RESTED, None, True)


def one(name: str, *only: str) -> Card:
    card = walk(name, slots=1, waits=NEVER, stages=None)
    return replace(card, doer=replace(card.doer, come=only)) if only else card


def begun(game: Catalogue) -> Save:
    save = start(game)
    return replace(save, story=replace(save.story, seen={**save.story.seen, BeatId("orders"): since(save.calendar)}))


def put(save: Save, game: Catalogue, *rules: PartyRule) -> Save | Refusal:
    got = act(save, game, save.economy.time, SetOrder(OrderList.PARTIES, rules), save.actions)
    return got if isinstance(got, Refusal) else got.save


def shown(save: Save, game: Catalogue, card: CardId = WALK) -> CardView:
    return next(c for c in view(save, game).cards if c.card == card)


def test_the_rule_for_every_job_leaves_a_job_alone_only_while_it_waits() -> None:
    until = Not(Atom(Fact.SEEN, "later", Op.TRUE))
    game = made(replace(one("walk"), doer=replace(one("walk").doer, waits=until)), walk("other"))
    save = begun(game)
    waiting = put(save, game, ALL)
    assert isinstance(waiting, Save) and not out(waiting)
    assert [shown(waiting, game, c).every_job for c in (WALK, OTHER)] == [False, False]
    own = put(save, game, ALL, PartyRule(Pick.RESTED, WALK))
    assert isinstance(own, Save) and out(own) and not shown(own, game).every_job
    later = replace(save, story=replace(save.story, seen={**save.story.seen, BeatId("later"): since(save.calendar)}))
    sent = put(later, game, ALL)
    assert isinstance(sent, Save) and out(sent) and shown(sent, game).every_job


def test_a_rule_is_refused_before_the_scene_twice_over_and_for_a_card_with_more_places() -> None:
    game = made(one("walk"), walk("other"))
    save = begun(game)
    assert put(start(game), game, ALL) == Refusal(Why.GONE)
    assert put(save, game, ALL, ALL) == Refusal(Why.BAD_SHAPE)
    assert put(save, game, PartyRule(Pick.BEST, OTHER)) == Refusal(Why.NOT_OFFERED)
    assert put(save, game, PartyRule(Pick.BEST, CardId("none"))) == Refusal(Why.GONE)
