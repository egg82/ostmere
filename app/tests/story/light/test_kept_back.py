"""A scene that lands at light and that only the player's being out kept back then (ruling 1216), from the rule's words."""
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.design.records import Beat
from ashfall_app.game.save import Save
from tests.story.small import World, beat, catalogue, flag, look, names, new, seen, state, with_states

ANN = PersonId("ann")
OUT = World(out={PLAYER: "hunt"})


def at_light(name: str, when: str = "", after: str = "") -> Beat:
    return beat(name, flag(when) if when else seen(after), light=True, who=(PLAYER, ANN), waits_for=(ANN,))


def book(*beats: Beat) -> Catalogue:
    return catalogue(beats, states=(state("due"),))


def begun(made: Catalogue, due: bool) -> Save:
    """With the first light behind it."""
    return with_states(look(new(made), made, 1).save, due=due)


def test_due_but_for_being_out_it_lands_on_the_first_visit_at_home_and_once() -> None:
    made = book(at_light("a", "due"))
    light = look(begun(made, True), made, 1, OUT)
    still_out = look(light.save, made, world=OUT)
    home = look(still_out.save, made)
    assert [names(got) for got in (light, still_out, home, look(home.save, made, 1))] == [[], [], ["a"], []]
    assert not any(name.startswith("light:") for name in home.save.economy.tallies)


def test_not_due_at_the_light_it_waits_for_the_next() -> None:
    """Its `when` came later, or somebody else was out as well."""
    made = book(at_light("a", "due"))
    late = look(with_states(look(begun(made, False), made, 1, OUT).save, due=True), made)
    both = look(look(begun(made, True), made, 1, World(out={PLAYER: "hunt", ANN: "hunt"})).save, made)
    assert [names(got) for got in (late, look(late.save, made, 1), both)] == [[], ["a"], []]


def test_two_of_a_chain_still_take_two_lights() -> None:
    made = book(at_light("a", "due"), at_light("b", after="a"))
    home = look(look(begun(made, True), made, 3, OUT).save, made)
    again = look(home.save, made)
    assert [names(got) for got in (home, again, look(look(again.save, made, 1, OUT).save, made))] == [["a"], [], ["b"]]


def test_with_its_when_ended_by_the_first_visit_at_home_it_waits_for_the_next_light() -> None:
    made = book(at_light("a", "due"))
    home = look(with_states(look(begun(made, True), made, 1, OUT).save, due=False), made)
    later = look(with_states(home.save, due=True), made)
    assert [names(got) for got in (home, later, look(later.save, made, 1))] == [[], [], ["a"]]
