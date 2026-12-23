"""EN73 on the real catalogue: every name a sum has is worked out or owed by a later item, and where no run can change a number the
game and the sheets' own reader (tools/reset_sheets/sums/values.py) give the same one."""
from dataclasses import replace
from fractions import Fraction

from sums.values import value
from test_catalogue_sums import index
from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.saying.sums import READ, Answer, NoNumber, comes_to
from ashfall_app.design.sum_language import Num, Ref, nodes
from ashfall_app.economy.saying.numbers import HEADS, KINDS, NAMED
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import GAME, OWED, numbers, owed
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam

STORY = {"away", "gives", "takes", *READ}


def refs(book: Catalogue) -> dict[str, Ref]:
    return {n.text: n for s in book.sums.values() for n in nodes(s.body) if isinstance(n, Ref)}


def sourced(ref: Ref) -> bool:
    if ref.kind in ("game", "people"):
        return ref.parts[0] in ({*GAME, *NAMED} if ref.kind == "game" else HEADS)
    return ref.kind in STORY or ref.kind in KINDS


def test_every_name_has_one_source_or_one_item_that_owes_it(made: Catalogue) -> None:
    found = refs(made)
    assert len(found) > 1000
    assert [text for text, ref in found.items() if not sourced(ref) and owed(ref) is None] == []
    assert [text for text, ref in found.items() if ref.kind in ("game", "people") and sourced(ref) and owed(ref) is not None] == []


def test_what_is_owed_is_said_by_some_line_and_owed_once(made: Catalogue) -> None:
    names = [name for each in OWED.values() for name in each]
    used = {ref.text for ref in refs(made).values()} | {f"{ref.kind}:" for ref in refs(made).values()}
    assert len(names) == len(set(names))
    assert set(names) <= used


def test_a_number_no_run_changes_is_the_one_the_sheets_reader_gives(made: Catalogue) -> None:
    save, sheets, seen, wrong = new_save(made, 7, 20 * 3600), index(), 0, list[str]()
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    ask = numbers(save, made, Seam())
    for text, ref in refs(made).items():
        if ref.kind in STORY or owed(ref) is not None or (want := value(ref, sheets)) is None:
            continue
        seen += 1
        try:
            got = comes_to(ref, facts, ask, lambda state, value: "")
        except NoNumber as why:
            wrong.append(f"{text}: none, {why}")
            continue
        assert isinstance(got, Fraction)
        if abs(float(got) - want) > 0.01:
            wrong.append(f"{text}: {float(got)} for {want}")
    assert seen > 500
    assert wrong == []
    assert comes_to(Num("0.5"), facts, ask, lambda state, value: "") == Fraction(1, 2)


def test_the_towns_named_numbers_are_worked_out_from_the_real_sheets(made: Catalogue) -> None:
    save = new_save(made, 7, 20 * 3600)

    def asked(name: str, **states: str) -> Answer:
        at = story.with_states(save, **states)
        cards = {**at.economy.cards, CardId("seed_ground"): CardState(stage=1)}
        at = replace(at, economy=replace(at.economy, cards=cards))
        kept = facts_of(at, made, Seam())
        assert isinstance(kept, KeptFacts)
        return numbers(at, made, Seam())(kept)(Ref("game", (name,), f"game:{name}"))
    assert [asked(n) for n in ("beds_planted", "fire_burn_night")] == [0, 24]
    assert [asked("bed_beds", mary_digs=way, o_mary=said) for way, said in (("stone", "stone"), ("stream", "stream"), ("stream", "left"))] == [
        2, 3, 2]


def test_the_roofs_still_to_steepen_are_all_of_the_stages_before_any_is_built(made: Catalogue) -> None:
    save = new_save(made, 7, 20 * 3600)
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    found = [s.body for s in made.sums.values() if {n.text for n in nodes(s.body) if isinstance(n, Ref)} == {
        "stages:steep_roofs", "stage:steep_roofs"}]
    assert [comes_to(body, facts, numbers(save, made, Seam()), lambda state, value: "") for body in found] == [4]


def test_en156_one_page_paid_with_a_supper_is_its_own_row(made: Catalogue) -> None:
    save = story.with_states(new_save(made, 7, 20 * 3600), o_far="supper", lost_supper=True)
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    ask = numbers(save, made, Seam())(facts)
    row = next(s for s in made.screens if s.id == "value:work_paid=o_far")
    assert [ask(Ref("game", (n,), f"game:{n}")) for n in ("pages_gone", "great_workings")] == ["one page", row.fields["text"]]
