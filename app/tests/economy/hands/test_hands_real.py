"""The hands on the real sheets: one check of each thing that tests/economy/test_hands.py says of a small town."""
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import ashfall_app
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.hands.people import in_town, room_now
from ashfall_app.economy.shares import Worker
from ashfall_app.economy.state import CardShare, CardState, Day, Mix
from ashfall_app.engine.core.ids import CardId, MixId
from tests.economy.towns import facts_of, holding

FACTS: dict[Name, Value] = {(Fact.OPENED, "i-1"): True, (Fact.STAGE, "clay_hearth"): 1, (Fact.STAGE, "cook_pot"): 1,
                            (Fact.STATE, "season"): "still"}
ORE = CardId("dig_ore")


def town(made: Catalogue, *parts: str) -> Loop:
    mix = Mix(MixId("own"), "own", tuple(CardShare(CardId(card), 5000) for card in parts))
    economy = replace(holding(roots=50, meat=50, damp_wood=5), mixes=(mix,), days={PLAYER: Day(mix.id)})
    return Loop(economy, made, facts_of(made, FACTS))


def test_nothing_reads_the_readers_number_of_hands() -> None:
    """EN52. The census only lists the fields the sheets may have."""
    root = Path(ashfall_app.__file__).parent
    read = {path: path.read_text(encoding="utf-8") for part in ("design", "economy", "story", "game") for path in (root / part).rglob("*.py")}
    assert len(read) > 50 and [path.name for path, text in read.items() if "hands_per_visit" in text] == ["census.py"]


def test_everybody_in_town_gives_their_whole_day_and_the_player_what_they_set(made: Catalogue) -> None:
    at = town(made, "cut_wood", "cook_pot").now()
    others = [who for who in in_town(at.town) if who != PLAYER]
    assert others and all(sum(at.table.each[who].values()) == 1 for who in others)
    assert at.table.each[PLAYER] == {"cut_wood": Fraction(1, 2), "cook_pot": Fraction(1, 2)}


def test_the_cards_that_run_at_a_share_are_the_players_alone(made: Catalogue) -> None:
    """EN97."""
    alone = [card for card in made.cards.values() if card.at_share]
    assert len(alone) == 8 and all(getattr(card.doer, "come", None) == (PLAYER,) and card.hours_out is None for card in alone)


def test_a_face_holds_two(made: Catalogue) -> None:
    """Of the two there can be, one is open and then both."""
    workers = (Worker(((PersonId("ann"), Fraction(5)),), ({ORE: Fraction(1)},)),)
    loop = town(made)
    for faces in (("first_face",), ("first_face", "sump")):
        stages = {CardId(face): CardState(stage=made.cards[CardId(face)].stages or 0) for face in faces}
        loop.economy = replace(loop.economy, cards=stages)
        assert room_now(loop.now().town, workers) == {ORE: 2 * len(faces)}
