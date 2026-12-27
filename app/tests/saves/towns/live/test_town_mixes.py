"""The town mixes in the live saves (SC41). A save from before them loads with none, and a town where nothing is set in one works as if nobody
had ever touched it: either would go wrong without a word."""
from dataclasses import replace
from pathlib import Path

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import CrewId, PersonId
from ashfall_app.economy.placing.record import NO_TOWN_MIXES
from ashfall_app.economy.state import CardShare
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import Action, NameTownMix, PlacePeople, Refusal, RunMix, SaveMix
from ashfall_app.game.api import act, advance
from ashfall_app.game.save import Save, decode, encode
from tests.design.design_sheets import compiled

LIVE = Path(__file__).parent
LATER = 3_600
FIRST, SECOND, MIX = CrewId("town"), CrewId("town_2"), MixId("probe")


@pytest.fixture(scope="module")
def sheets() -> Catalogue:
    return compiled()


@pytest.mark.parametrize("name", ["bridge-early", "bridge-late", "bridge-done"])
def test_a_save_from_before_has_none_and_comes_back_whole(name: str) -> None:
    text = (LIVE / f"{name}.save").read_text()
    save = decode(text)
    assert '"town_mixes"' not in text and save.economy.town_mixes == NO_TOWN_MIXES
    assert decode(encode(save)) == save


@pytest.fixture(scope="module")
def mixed(sheets: Catalogue) -> tuple[Save, Catalogue, tuple[PersonId, PersonId]]:
    """A town with a saved mix, nothing set in any town mix. Its first action lays out the sheets, which is most of the time here."""
    start, made, two = _with_two_more(sheets)
    return _done(start, made, SaveMix(MIX, (CardShare(CardId("cut_wood"), 10_000),))), made, two


def test_with_nothing_set_the_town_is_as_if_never_touched(mixed: tuple[Save, Catalogue, tuple[PersonId, PersonId]]) -> None:
    never, made, (one, other) = mixed
    apart = (PlacePeople((one, other), None), NameTownMix(SECOND, "Theirs"))
    towns = never, _done(never, made, *apart), _done(never, made, RunMix(FIRST, MIX))
    untouched, same, set_ = [advance(town, made, town.economy.time + LATER).save.economy.stores for town in towns]
    assert same == untouched != set_


def _done(save: Save, made: Catalogue, *actions: Action) -> Save:
    for action in actions:
        got = act(save, made, save.economy.time, action, save.actions)
        assert not isinstance(got, Refusal), got
        save = got.save
    return save


def _with_two_more(made: Catalogue) -> tuple[Save, Catalogue, tuple[PersonId, PersonId]]:
    """No live save has anybody without a crew, so two who aren't there yet are put in town."""
    save = decode((LIVE / "bridge-late.save").read_text())
    in_crews = {getattr(m.who, "person", None) for crew in made.crews for m in crew.members}
    one, other = [who for who, cases in made.people.items() if who not in in_crews and cases != made.people[PersonId("lucy")]][-2:]
    return save, replace(made, people={**made.people, one: made.people[PersonId("lucy")], other: made.people[PersonId("lucy")]}), (one, other)
