"""A card that the player's mix has the hands on says when its round is done and how far in it is, while the opening is on (#1063)."""
from dataclasses import replace

from ashfall_app.design.cards import Again, ByCrew, Card, Standing
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import CardShare, QueuedRun
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.actions import SetQueue
from ashfall_app.game.api import Done, act, view, visit
from ashfall_app.game.save import Save
from ashfall_app.game.views.choices import CardView
from ashfall_app.game.work import Matters
from tests.economy.small import HOUR
from tests.game.joined import book, done_work, job, start, with_mix

PICK, HAUL = CardId("pick"), CardId("haul")


def made(*more: Card) -> Catalogue:
    lines = (replace(job(c, 2, stages=None), standing=Standing((), (), None, None, None), again=Again.TAP, stretch=OPENING) for c in (PICK, HAUL))
    whole = book(*lines, *more)
    first, second = whole.stretches
    return replace(whole, stretches=(replace(first, id=OPENING), second), screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}),))


def mixed(catalogue: Catalogue) -> Save:
    return visit(with_mix(start(catalogue), "mine", pick=5_000, haul=5_000), catalogue, 0, True).save


def row(save: Save, catalogue: Catalogue, card: CardId = PICK) -> CardView:
    return next(c for c in view(save, catalogue).cards if c.card == card)


def test_each_card_of_the_mix_says_how_far_in_it_is_and_when_it_is_done() -> None:
    catalogue = made()
    seen = row(visit(mixed(catalogue), catalogue, HOUR, True).save, catalogue)
    assert (done_work(seen), seen.ready_at, seen.matters) == (HOUR // 2, 4 * HOUR, Matters.TIME_LEFT)


def test_a_card_that_a_share_began_says_so_too() -> None:
    sit = replace(job("sit", 4), stages=None, again=Again.TAP, doer=ByCrew(PersonTarget(PLAYER)), stretch=OPENING)
    catalogue = made(sit)
    save = visit(with_mix(start(catalogue), "mine", sit=5_000), catalogue, 0, True).save
    seen = row(visit(save, catalogue, HOUR, True).save, catalogue, sit.id)
    assert (done_work(seen), seen.ready_at) == (HOUR // 2, 8 * HOUR)


def test_while_a_tap_has_the_hands_the_mix_is_on_nothing() -> None:
    catalogue = made()
    save = mixed(catalogue)
    got = act(save, catalogue, 0, SetQueue((QueuedRun(HAUL),), True), save.actions)
    assert isinstance(got, Done)
    assert (done_work(row(got.save, catalogue)), row(got.save, catalogue).ready_at) == (None, None)


def test_after_the_opening_a_card_of_the_mix_has_no_end() -> None:
    catalogue = made()
    save = mixed(catalogue)
    after = replace(save, story=replace(save.story, opened=save.story.opened | {catalogue.stretches[1].id}))
    assert done_work(row(after, catalogue)) is None


def test_a_line_that_is_retired_is_off_the_page_and_its_mix_names_the_heir() -> None:
    catalogue = made()
    pick = catalogue.cards[PICK]
    assert pick.standing is not None
    gone = replace(pick, standing=replace(pick.standing, retired_by=ALWAYS, share_to=(Case(ALWAYS, HAUL),)))
    after = replace(catalogue, cards={**catalogue.cards, PICK: gone})
    seen = view(visit(mixed(catalogue), after, HOUR, True).save, after)
    assert [c.card for c in seen.cards if c.card in (PICK, HAUL)] == [HAUL]
    assert [m.parts for m in seen.mixes] == [(CardShare(HAUL, 10_000),)]
