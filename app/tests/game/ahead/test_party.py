"""SC27 and ruling 393: what a card says of a party before it is sent."""
from dataclasses import replace

from ashfall_app.api.game.convert_ahead import party_shown
from ashfall_app.design.cards import Member
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import Do, On, Per, PersonTarget
from ashfall_app.design.ids import PLAYER, EffectId, PersonId, StateId
from ashfall_app.design.records import Screen
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import Hurt
from ashfall_app.economy.steps import Sent, apply
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Refusal, Why
from ashfall_app.game.api import advance, party
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, encode
from ashfall_app.game.views.choices import Party
from ashfall_app.game.work import Named
from tests.economy.cardlife.test_parties import A, B, C, walk
from tests.economy.small import HOUR, rate
from tests.game.joined import book, start
from tests.story.small import line

WALK, OTHER, ORE = CardId("walk"), CardId("other"), StoreId("ore")


def made(*, floor: int = 0) -> Catalogue:
    """Two jobs of a day out, for one or two people. The first takes five ore, and `m2` is left out of it."""
    first = walk(inputs={"ore": 5}, out=(Member(PersonTarget(C), ALWAYS),), empty=(A,))
    got = book(first, walk("other"))
    least = rate("least", On.FLOOR, "ore", floor, Per.STANDING, Do.SET)
    names = tuple(Screen("people", p, ALWAYS, {"name": f"the {p}"}) for p in (PLAYER, A, B, C))
    ui = tuple(Screen("ui-words", k, ALWAYS, {"kind": k.partition(":")[0], "text": k}) for k in ("item:ore", "label:cant_now", "person:player", "state:left_out", "state:gone", "state:hurt"))
    lines = {f"card:{c}": (line(f"name_{c}", f"card:{c}"),) for c in (WALK, OTHER)}
    return replace(got, people={**got.people, **{p: (Case[bool](ALWAYS, True),) for p in (A, B, C)}}, screens=(*got.screens, *names, *ui),
                   effects={**got.effects, **({least.id: least} if floor else {})}, lines={**got.lines, **lines})


def asked(save: Save, game: Catalogue, *people: str, card: CardId = WALK) -> Party:
    before = encode(save)
    got = party(save, game, card, tuple(PersonId(p) for p in people))
    assert isinstance(got, Party) and encode(save) == before
    return got


def out(save: Save, game: Catalogue, card: CardId, *people: str) -> Save:
    step = apply(save.economy, game, facts_of(save, game, Seam()), (Sent(card, tuple(PersonId(p) for p in people)),))
    return advance(replace(save, economy=step.economy), game, save.economy.time + 1).save


def test_it_says_who_goes_who_else_could_and_who_cant() -> None:
    game = made()
    got = asked(start(game, ore=9), game, A)
    others = dict(got.others)
    assert got.people == (A,) and got.refusal is None and others[B] is None
    assert (r := others[C]) and isinstance(r, Refusal) and r.why is Why.LEFT_OUT


def test_somebody_who_isnt_in_town_is_not_on_the_board_and_not_named() -> None:
    game = made()
    away = replace(game, people={p: cases for p, cases in game.people.items() if p != B})
    here, got = asked(start(game, ore=9), game, A), asked(start(away, ore=9), away, A)
    assert B in dict(here.others) and (Named.PERSON, B) in here.names
    assert B not in dict(got.others) and (Named.PERSON, B) not in got.names


def test_the_whole_party_waits_for_one_who_is_on_another_job_and_is_told_which() -> None:
    game = made()
    save = out(start(game, ore=9), game, OTHER, B)
    got = asked(save, game, A, B)
    assert got.refusal == Refusal(Why.BUSY, people=((B, OTHER),))
    wire = party_shown(WALK, got).party
    assert [(k.person, k.because) for k in wire.cannot_go] == [(B, "name_other")]


def laid_up(save: Save, **more: object) -> Save:
    """`m1`, for two days, and off some work for three more."""
    now = save.economy.time
    hurt = Hurt(B, EffectId("fall"), now, now + 48 * HOUR, now + 120 * HOUR)
    return replace(save, economy=replace(save.economy, hurts=(replace(hurt, **more),)))


def test_one_who_is_hurt_is_on_the_board_with_how_long_picked_or_not() -> None:
    game = made()
    save = laid_up(start(game, ore=9))
    now, days = save.economy.time, 24 * HOUR
    beside, picked = asked(save, game, A), asked(save, game, A, B)
    assert beside.refusal is None and picked.refusal == Refusal(Why.HURT, people=((B, StateId("hurt")),))
    for got in (beside, picked):
        (hurt,) = party_shown(WALK, got).party.hurts
        assert (hurt.person, hurt.name, hurt.bed_until, hurt.work_until) == (B, "the m1", now + 2 * days, now + 5 * days)


def test_one_who_is_up_again_and_kept_from_nothing_here_has_no_hurt_on_the_board() -> None:
    game = made()
    got = asked(laid_up(start(game, ore=9), up=True), game, A)
    assert got.hurts == () and dict(got.others)[B] is None


def test_one_too_many_is_the_partys_size() -> None:
    game = made()
    got = asked(start(game, ore=9), game, PLAYER, A, B)
    assert got.refusal and got.refusal.why is Why.PARTY_SIZE


def test_the_time_out_is_the_time_they_are_gone() -> None:
    game = made()
    save = start(game, ore=9)
    got = asked(save, game, A)
    trip = state_of(out(save, game, WALK, A).economy, WALK)
    assert got.out == 24 * HOUR and trip.trip and trip.ends == got.out


def test_what_a_floor_keeps_back_cant_be_paid() -> None:
    """Nine ore with six kept back: three of the five."""
    game = made(floor=6)
    got = asked(start(game, ore=9), game, A)
    assert got.refusal == Refusal(Why.SHORT, short=((ORE, units(2)),))
    assert asked(start(game, ore=11), game, A).refusal is None


def test_a_card_or_somebody_it_never_takes_is_refused() -> None:
    game = made()
    save = start(game, ore=9)
    assert party(save, game, CardId("wall"), (A,)) == Refusal(Why.GONE)
    assert party(save, game, WALK, (PersonId("nobody"),)) == Refusal(Why.NOT_OFFERED)
    assert party(save, game, WALK, (A, A)) == Refusal(Why.BAD_SHAPE)
    assert (Named.PERSON, "nobody") not in asked(save, game, A).names
