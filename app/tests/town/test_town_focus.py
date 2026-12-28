"""SC61's focus (ruling 366): whom the newest open question or scene names, else the newest finished build, else the player."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.ids import PersonId
from ashfall_app.economy.loop import NOW, Loop
from ashfall_app.economy.shares import Worker
from ashfall_app.economy.state import CardState, Trip
from ashfall_app.economy.stores import Town
from ashfall_app.engine.core.ids import CardId, OfferId
from ashfall_app.game.drawn import FocusView
from ashfall_app.game.town.now import Now, now_of
from ashfall_app.story.state import Asked, Since, Story
from ashfall_app.story.steps import begin
from tests.economy.small import card, question, small
from tests.economy.towns import facts_of, holding
from tests.town.sheets import look, person, side, spot, town

SPOTS = [spot("fire", 3, (100, 100)), spot("wall", 4, (300, 300)), spot("yard", 4, (500, 500)), spot("gate", 2, (50, 50), where="post")]
PEOPLE = [person("player", side("fire")), person("ann", side("wall")), person("bob", side("yard")), person("cat", side("gate"))]
MADE = town(PEOPLE, SPOTS, jobs={"hut": "yard", "shed": "wall", "far": "gate"})


def names(*people: str) -> tuple[PersonId, ...]:
    return tuple(PersonId(p) for p in people)


def focus(scene: tuple[str, ...] = (), asked: tuple[tuple[str, ...], ...] = (), built: tuple[str, ...] = ()) -> FocusView | None:
    seen = look(MADE, scene=scene, now=Now(asked=tuple(names(*who) for who in asked), built=tuple(CardId(c) for c in built)))
    assert seen is not None
    return seen.focus


def test_the_playing_scene_comes_first_then_the_newest_question() -> None:
    assert focus(scene=("ann",), asked=(("bob",),), built=("hut",)) == FocusView(300, 300)
    assert focus(asked=(("bob",), ("ann",)), built=("shed",)) == FocusView(500, 500)


def test_the_player_is_passed_over_among_those_named() -> None:
    assert focus(scene=("player", "ann")) == FocusView(300, 300)
    assert focus(scene=("player",), asked=(("player", "bob"),)) == FocusView(500, 500)
    assert focus(scene=("player", "cat"), built=("shed",)) == FocusView(300, 300)
    assert focus(scene=("player",)) == FocusView(100, 100)


def test_one_who_names_nobody_in_the_picture_is_passed_over() -> None:
    assert focus(scene=("cat",), asked=((), ("cat", "ann"))) == FocusView(300, 300)


def test_then_the_newest_finished_build_in_the_picture() -> None:
    assert focus(asked=(("cat",),), built=("far", "shed", "hut")) == FocusView(300, 300)


def test_then_where_the_player_is_drawn_and_otherwise_nowhere() -> None:
    assert focus(built=("far",)) == FocusView(100, 100)
    nobody = look(town([], SPOTS))
    assert nobody is not None and nobody.focus is None


def test_the_save_says_who_is_named_what_runs_and_what_was_built() -> None:
    made = small(cards=(replace(card("hut"), stages=1), replace(card("shed"), stages=1), card("dig"), replace(card("gone"), crosses=True)),
                 questions=(replace(question("first"), who=names("ann")), replace(question("later"), who=names("bob"))))
    story: Story = replace(begin(made), asked={OfferId("first"): Asked(Since(1, 1)), OfferId("later"): Asked(Since(2, 2))},
                           since={"hut": Since(5, 5), "shed": Since(3, 3)})
    economy = replace(holding(), cards={
        CardId("hut"): CardState(stage=1), CardId("shed"): CardState(stage=1), CardId("gone"): CardState(trip=Trip((), (), 0, 9, {}))})
    works = Worker(((PersonId("ann"), Fraction(1)),), ({CardId("dig"): Fraction(1, 2), CardId("gone"): Fraction(1, 2)},))
    rests = Worker(((PersonId("bob"), Fraction(1)),), ({},))

    def at_work(town: Town) -> tuple[Worker, ...]:
        return works, rests

    at = Loop(economy, made, facts_of(made, {}), replace(NOW, workers=at_work)).now()
    now = now_of(made, story, at)
    assert (now.asked, now.built) == ((names("bob"), names("ann")), (CardId("hut"), CardId("shed")))
    assert {who: tuple(cards) for who, cards in now.running.items()} == {"ann": (CardId("dig"),)}
    assert now.scene == ()
