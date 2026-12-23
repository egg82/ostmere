"""EN155: the skill of the last card the player's own hands worked on."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Fact
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.economy.loop import Asks
from ashfall_app.economy.loop import after as spent
from ashfall_app.economy.shares import Worker
from ashfall_app.economy.state import Economy
from ashfall_app.engine.core.ids import CardId, SkillId
from tests.economy.small import OPEN, Played, counted, line, small, through
from tests.economy.towns import holding

HOUR = 3600


def skilled(name: str, skill: str | None) -> Card:
    made = line(name, {name: 1})
    return made if skill is None else replace(made, skill=(Case(ALWAYS, SkillId(skill)),))


BOOK = small(cards=(skilled("chop", "woodcutting"), skilled("dig", "mining"), skilled("sit", None)), counts=("last_work",))


def town(mix: Mapping[str, str], who: PersonId = PLAYER, was: str | None = None) -> Played:
    """`who` with so much of their time on each card, in the mix's order."""
    worker = Worker(((who, Fraction(1)),), ({CardId(c): Fraction(n) for c, n in mix.items()},))
    economy = replace(holding(), last_work=None if was is None else SkillId(was))
    return Played(economy, BOOK, OPEN, Asks(lambda _: (worker,)))


def after(mix: Mapping[str, str], who: PersonId = PLAYER, was: str | None = None) -> object:
    return counted(through(town(mix, who, was), HOUR), "last_work")


def test_the_skill_of_the_card_the_player_worked_is_kept_and_a_card_with_none_leaves_it() -> None:
    assert [after({"chop": "1"}), after({"sit": "1"}, was="woodcutting"), after({"dig": "1"}, was="woodcutting")] == [
        "woodcutting", "woodcutting", "mining"]


def test_with_nothing_worked_yet_there_is_none() -> None:
    assert [after({"sit": "1"}), after({})] == ["", ""]


def test_only_the_players_own_hands_count() -> None:
    both = (Worker(((PLAYER, Fraction(1)),), ({CardId("chop"): Fraction(3, 4), CardId("dig"): Fraction(1, 4)},)),
            Worker(((PersonId("martin"), Fraction(1)),), ({CardId("dig"): Fraction(1)},)))
    assert after({"dig": "1"}, PersonId("martin"), was="woodcutting") == "woodcutting"
    assert counted(through(Played(holding(), BOOK, OPEN, Asks(lambda _: both)), HOUR), "last_work") == "woodcutting"


def test_no_time_passing_is_no_work() -> None:
    at = town({"chop": "1"}).now()
    assert [spent(at, to).last_work for to in (0, 1)] == [None, "woodcutting"]


def test_a_span_cut_anywhere_keeps_the_same_skill_as_the_hands_move_on() -> None:
    made = small(cards=(replace(line("dig", {"dig": 1}, {"ore": 1}), skill=(Case(ALWAYS, SkillId("mining")),)),
                        skilled("chop", "woodcutting")), counts=("last_work",))
    worker = Worker(((PLAYER, Fraction(1)),), ({CardId("dig"): Fraction(1)}, {CardId("chop"): Fraction(1)}))

    def played(stops: list[int]) -> Economy:
        economy = holding(ore=2)
        for stop in stops:
            economy = through(Played(economy, made, OPEN, Asks(lambda _: (worker,))), stop).economy
        return economy
    assert [played([stop]).last_work for stop in (HOUR, 5 * HOUR)] == ["mining", "woodcutting"]
    assert played([1, HOUR, 2 * HOUR, 2 * HOUR + 1, 3 * HOUR, 5 * HOUR]) == played([5 * HOUR])


def test_among_cards_at_once_the_largest_skilled_share_counts_and_of_equal_ones_the_earlier() -> None:
    assert [after({"chop": "0.25", "dig": "0.75"}), after({"dig": "0.75", "chop": "0.25"}), after({"chop": "0.5", "dig": "0.5"}),
            after({"dig": "0.5", "chop": "0.5"}), after({"sit": "0.75", "chop": "0.25"})] == [
        "mining", "mining", "woodcutting", "mining", "woodcutting"]


def test_on_the_real_cards_a_skilled_one_then_one_with_none(made: Catalogue) -> None:
    given = {**OPEN, (Fact.OPENED, "i-1"): True, (Fact.OPENED, "i-4"): True, (Fact.STATE, "season"): "still"}

    def worked(economy: Economy, card: str) -> Played:
        worker = Worker(((PLAYER, Fraction(1)),), ({CardId(card): Fraction(1)},))
        return through(Played(economy, made, given, Asks(lambda _: (worker,))), economy.time + HOUR)
    first = worked(holding(), "cut_wood")
    then = worked(first.economy, "hut_pelts")
    assert first.now().table.each[PLAYER] and then.now().table.each[PLAYER].get(CardId("hut_pelts"))
    assert [counted(first, "last_work"), counted(then, "last_work")] == ["woodcutting", "woodcutting"]
