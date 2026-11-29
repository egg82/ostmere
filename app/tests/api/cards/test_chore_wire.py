"""ChipInfo.chore on the wire (week-four-plan item 4), on tests/rules/fixtures/chips/chorechip.toml merged onto the opening
alone: the season's chip is served as a chore, the opening's own chips are not, and the same chip stops being one once
a card that is no season's standing also makes its store."""
from pathlib import Path

from ashfall_app.api.service import Game
from ashfall_app.rules.schema import OPENING, Opening, load_opening
from ashfall_app.saves.ruleset import ruleset
from tests.shipped_ruleset import ShippedRuleset

FIXTURE = Path(__file__).resolve().parent.parent.parent / "rules" / "fixtures" / "chips" / "chorechip.toml"


def served(o: Opening) -> dict[str, bool]:
    return {c.chip: c.chore for c in Game(o, ruleset(o, "test", 1)).content().chip_infos}


def test_the_seasons_chip_is_served_as_a_chore_and_the_openings_are_not():
    chips = served(load_opening(OPENING, (FIXTURE,)))
    assert chips.pop("t_ashed") is True
    assert chips and not any(chips.values()), "the opening's chips are no season's chores"


def test_a_chip_whose_store_another_card_makes_is_no_chore(tmp_path: Path):
    old = 'inputs = [{ store = "t_film", items = 12 }]\n\n[[chips]]'
    text = FIXTURE.read_text()
    assert text.count(old) == 1
    path = tmp_path / FIXTURE.name
    path.write_text(text.replace(old, old.replace("[[chips]]", '[[cards]]\nid = "t_smear"\npresentation = "action"\n'
                                                   'label_key = "t_c_wash"\nupside_key = "t_up"\nwork_s = 60\n'
                                                   'makes = [{ store = "t_film", items_per_hour = 30 }]\n\n[[chips]]')))
    assert served(load_opening(OPENING, (path,)))["t_ashed"] is False


def test_every_shipped_chip_on_a_seasons_drift_is_served_as_a_chore(shipped_opening: Opening, shipped_ruleset: ShippedRuleset):
    """A chip watching a store only standing actions make, each drawing pools no runner makes (a pool a season or a beat
    filled once), is a chore wherever its standing was opened: the shipped ones are served as chores (the hint dot). A
    standing a season's turn opens to refill its pools within the hour (day_thirty_six.toml's `clear_back`) fills them
    for the season as the turn's own grant would, so it is no runner here."""
    o = shipped_opening
    turns = {u.id for t in o.triggers if t.season for u in t.outcome.unlocks if u.unlock_kind == "action"}
    made = {f.store for a in o.standing if a.id not in turns for f in a.makes} | {f.store for c in o.cards for f in c.makes} \
        | {a.store for c in o.cards for a in c.outcome.stores}

    def drifts(store: str) -> bool:
        makers = [a for a in o.standing if any(f.store == store for f in a.makes)]
        cards = [c for c in o.cards if any(f.store == store for f in c.makes)]
        return bool(makers) and not cards and all(f.store not in made for a in makers for f in a.costs) \
            and all(a.costs for a in makers)

    drifting = {c.id for c in o.chips if c.when.subject_kind == "store" and c.when.id and drifts(c.when.id)}
    assert len(drifting) >= 5, "the probe sees the shipped seasons' chips"
    chips = {c.chip: c.chore for c in shipped_ruleset.game_of(o).content().chip_infos}
    assert {c: chips[c] for c in drifting} == dict.fromkeys(drifting, True)
