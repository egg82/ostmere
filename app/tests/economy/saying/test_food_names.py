"""What is in the pot, what the cellar's sacks have given, and what is in the cold store."""
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save
from tests.economy.saying.asking import asked, said, stocked, tallied


def test_the_pot_holds_its_whole_meals(made: Catalogue) -> None:
    save = new_save(made, 7, 20 * 3600)
    assert asked(stocked(save, meals=31), made, "pot_portions") == 31
    empty = stocked(save, meals=0)
    assert asked(empty, made, "pot_portions") == 0
    assert said(empty, made, "pot_bare.3.v3").startswith("That's no portions")


def test_the_hoard_drawn_is_what_the_rate_has_moved(made: Catalogue) -> None:
    """Six sacks of 48 are 288, so 96 drawn leave four on the shelf, and none drawn leave six."""
    save = new_save(made, 7, 20 * 3600)
    assert asked(save, made, "hoard_drawn") == 0 and "six of them" in said(save, made, "six_sacks.1")
    drawn = tallied(save, **{"pool:iii-7/r_hoard_draw": units(96)})
    assert asked(drawn, made, "hoard_drawn") == 96 and "four of them" in said(drawn, made, "six_sacks.1")


def test_the_cold_store_before_the_loss_is_the_meat_as_the_scene_starts(made: Catalogue) -> None:
    save = new_save(made, 7, 20 * 3600)
    full = stocked(save, meat=12)
    assert asked(full, made, "meat_sides_before") == 12
    assert said(full, made, "cold_gone.2") == "That's six sides of meat. There were twelve."
    assert said(stocked(save, meat=0), made, "cold_gone.2").endswith("There were none.")
