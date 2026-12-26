"""A name that the game gave a mix follows what is in it, and one that the player typed never changes by itself (SC37, design 86)."""
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import OPENING
from ashfall_app.design.records import Screen
from ashfall_app.economy.saying.mix_names import unnamed
from ashfall_app.economy.state import CardShare, Mix, MixShare
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import Action, SaveMix
from ashfall_app.game.api import Done, act, advance, view
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.work import Named
from ashfall_app.story.state import MIX_NAMES
from tests.game.shown.test_people_listed import DIG, SAW, WALK, game
from tests.game.shown.test_view_small import begun

A, B = MixId("a"), MixId("b")
HALF = 5_000


@cache
def made() -> Catalogue:
    small = game(DIG, SAW, WALK)
    first = Screen("ui-words", "state:first_mix", ALWAYS, {"kind": "state", "text": "the first"})
    return replace(small, screens=(*small.screens, first), cards={**small.cards, **{c: replace(small.cards[c], stretch=OPENING) for c in (DIG, SAW, WALK)}})


def parts(*ids: CardId | MixId) -> tuple[CardShare | MixShare, ...]:
    return tuple(MixShare(MixId(i), 10_000 // len(ids)) if i in (A, B) else CardShare(CardId(i), 10_000 // len(ids)) for i in ids)


def did(save: Save, action: Action) -> Save:
    got = act(save, made(), save.economy.time, action, save.actions)
    assert isinstance(got, Done), got
    return got.save


def put(save: Save, mix: MixId, *ids: CardId | MixId, name: str | None = None) -> Save:
    return did(save, SaveMix(mix, parts(*ids), name))


def names(save: Save) -> dict[MixId, str]:
    shown = view(save, made()).names
    return {m.id: shown[Named.MIX, m.id] for m in save.economy.mixes}


def job(card: CardId) -> str:
    return view(put(begun(made()), A, card, name="x"), made()).names[Named.CARD, card]


def with_mixes(*mixes: Mix) -> Save:
    save = begun(made())
    return replace(save, economy=replace(save.economy, mixes=mixes))


def reloaded(save: Save) -> Save:
    """As saved by a build that didn't tell the names apart yet, and read by this one."""
    since = {k: v for k, v in save.story.since.items() if k != MIX_NAMES}
    old = replace(save, story=replace(save.story, since=since))
    return advance(decode(encode(old)), made(), save.economy.time).save


def test_the_name_follows_the_jobs() -> None:
    save = put(with_mixes(Mix(B, "kept", parts(DIG))), A, DIG)
    assert names(save)[A] == job(DIG)
    save = put(save, A, SAW, DIG)
    assert names(save)[A] == f"{job(SAW)} + {job(DIG)}"
    assert names(put(save, A, DIG))[A] == job(DIG)


@pytest.mark.parametrize("typed", ["Night", "of a job"])
def test_a_typed_name_stays_through_every_change(typed: str) -> None:
    typed = job(DIG) if typed == "of a job" else typed
    save = put(with_mixes(), A, SAW)
    save = put(save, A, SAW, name=typed)
    for jobs in ((SAW, DIG), (WALK,), (DIG,)):
        save = put(save, A, *jobs)
        assert names(save)[A] == typed
    assert names(reloaded(with_mixes())) == {}
    assert names(advance(decode(encode(save)), made(), save.economy.time).save)[A] == typed


def test_a_mix_inside_another_is_said_by_its_name() -> None:
    save = put(put(with_mixes(Mix(MixId("z"), "z", parts(DIG))), B, DIG), A, B, SAW)
    assert names(save)[A] == f"{job(DIG)} + {job(SAW)}"
    assert names(put(save, B, WALK))[A] == f"{job(WALK)} + {job(SAW)}"
    assert names(put(save, B, DIG, name="Night"))[A] == f"Night + {job(SAW)}"


def test_two_with_the_same_given_name_are_numbered() -> None:
    save = put(put(with_mixes(Mix(MixId("z"), job(DIG), parts(SAW))), A, DIG), B, DIG)
    assert names(save) == {MixId("z"): job(DIG), A: f"{job(DIG)} 2", B: f"{job(DIG)} 3"}


def test_the_first_mix_of_all_keeps_the_name_it_is_given() -> None:
    save = put(begun(made()), A, DIG)
    assert names(put(save, A, SAW))[A] == "the first"


def test_an_old_saves_given_names_follow_from_then_on() -> None:
    both = f"{job(DIG)} + {job(SAW)}"
    old = with_mixes(Mix(A, both, parts(DIG, SAW)), Mix(B, f"{job(DIG)} 2", parts(DIG)), Mix(MixId("c"), "Night", parts(DIG)),
                     Mix(MixId("d"), job(SAW), parts(SAW, WALK)), Mix(MixId("e"), job(WALK), parts(DIG)),
                     Mix(MixId("f"), f"{both} + {job(WALK)}"[:40].strip(), parts(A, WALK)))
    new = reloaded(old)
    assert {m.id: m.name for m in new.economy.mixes} == {A: "", B: "", "c": "Night", "d": "", "e": job(WALK), "f": ""}
    assert MIX_NAMES in new.story.since and new.economy.days == old.economy.days


def test_the_mend_is_made_once() -> None:
    save = put(with_mixes(Mix(B, "kept", parts(DIG))), A, SAW)
    save = put(save, A, SAW, name=job(SAW))
    again = advance(decode(encode(save)), made(), save.economy.time).save
    assert {m.id: m.name for m in again.economy.mixes}[A] == job(SAW)


def test_many_jobs_of_many_names_are_told_at_once() -> None:
    jobs = [CardId(f"j{n}") for n in range(12)]
    mixes = (Mix(A, " + ".join(f"{j} 29" for j in jobs)[:40].strip() + " 2", parts(*jobs)), Mix(B, "Night", parts(*jobs)))
    assert [m.name for m in unnamed(mixes, lambda card: {f"{card} {n}" for n in range(30)})] == ["", "Night"]
