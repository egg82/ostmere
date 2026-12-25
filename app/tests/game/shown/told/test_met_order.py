"""The Book's people stand in the order they were met: the save keeps it from the first request that finds each, and several found at once
stand in the catalogue's order. A save from before it was kept puts first those who have spoken, by the first day they did."""
import json
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.design.records import Screen
from ashfall_app.game.api import look, view, visit
from ashfall_app.game.page import Look
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.views.book import BookPart
from tests.game.shown.test_view_small import begun, book
from tests.story import small

ANN, BOB, CAT = PersonId("ann"), PersonId("bob"), PersonId("cat")


def game() -> Catalogue:
    """Ann, Bob and Cat, in that order in the catalogue, each with a line on their page. Nothing meets them by itself."""
    made = book()
    who = (PLAYER, ANN, BOB, CAT)
    known = {f"person:{p}": (small.line(f"known_{p}", f"person:{p}"),) for p in (ANN, BOB, CAT)}
    return replace(made, people={p: (Case(ALWAYS, True),) for p in who}, beats={}, lines={**made.lines, **known},
                   line_ids=made.line_ids | {x.id for lines in known.values() for x in lines},
                   screens=(*made.screens, *(replace(made.screens[1], id=p, fields={"name": p}) for p in (BOB, CAT)),
                            Screen("ui-words", "heading:people", ALWAYS, {"kind": "heading", "text": "People"})))


def meets(save: Save, made: Catalogue, *people: PersonId) -> Save:
    """By a request that says the picture has drawn them, the save written and read again after it."""
    return decode(encode(look(save, made, save.economy.time, Look(people=frozenset(people)), frozenset())))


def listed(save: Save, made: Catalogue) -> list[str]:
    [part] = [p for p in view(save, made).book if p.part is BookPart.PEOPLE]
    return [page.page.removeprefix("person_") for page in part.pages]


def test_they_stand_as_they_were_met_and_not_as_the_catalogue_has_them():
    made = game()
    save = meets(meets(begun(made), made, BOB), made, ANN)
    assert listed(save, made) == ["bob", "ann"]


def test_two_met_at_once_stand_in_the_catalogues_order():
    made = game()
    save = meets(meets(begun(made), made, CAT), made, BOB, ANN)
    assert listed(save, made) == ["cat", "ann", "bob"]


def test_a_visit_keeps_it_too():
    made = game()
    save = begun(made)
    save = replace(save, page=replace(save.page, looked=replace(save.page.looked, people=frozenset({BOB}))))
    save = visit(save, made, save.economy.time, True).save
    assert listed(meets(save, made, ANN), made) == ["bob", "ann"]


def before_it_was_kept(save: Save, spoke: dict[PersonId, tuple[int, ...]]) -> Save:
    save = replace(save, page=replace(save.page, looked=replace(save.page.looked, people=frozenset({ANN, BOB, CAT})), spoke=spoke))
    doc = json.loads(encode(save))
    doc["page"].pop("met_order", None)
    return decode(json.dumps(doc))


@pytest.mark.parametrize(("spoke", "stand"), [
    ({BOB: (3, 5), CAT: (1,)}, ["cat", "bob", "ann"]),
    ({}, ["ann", "bob", "cat"]),
    ({CAT: (2,), BOB: (2,)}, ["bob", "cat", "ann"]),
], ids=["by-first-day", "nobody-spoke", "the-same-day"])
def test_an_old_save_puts_first_whoever_spoke_first_and_keeps_that(spoke: dict[PersonId, tuple[int, ...]], stand: list[str]):
    made = game()
    old = before_it_was_kept(begun(made), spoke)
    assert listed(old, made) == stand, "before anything is written"
    kept = meets(old, made)
    assert listed(kept, made) == stand
    later = replace(kept, page=replace(kept.page, spoke={ANN: (0,)}))
    assert listed(meets(later, made), made) == stand, "written once"


def test_the_order_stays_when_a_page_is_new_again_and_is_read():
    made = game()
    save = meets(meets(begun(made), made, BOB), made, ANN)
    read = Look(read=frozenset({"person_bob", "person_ann"}))
    save = look(save, made, save.economy.time, read, frozenset())
    save = replace(save, page=replace(save.page, looked=replace(save.page.looked, known={**save.page.looked.known, BOB: ()})))
    [part] = [p for p in view(save, made).book if p.part is BookPart.PEOPLE]
    assert [(p.page, p.new) for p in part.pages] == [("person_bob", True), ("person_ann", False)]
    again = look(save, made, save.economy.time, Look(read=frozenset({"person_bob"})), frozenset())
    assert listed(again, made) == ["bob", "ann"]
