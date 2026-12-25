"""The rates that don't act yet, each by id."""
from collections.abc import Mapping

from ...design.effects import Effect, PlaceTarget, StoreTarget
from ...design.ids import EffectId, PlaceId
from ...engine.core.ids import StoreId

OWED_RATES: Mapping[str, tuple[str, ...]] = {
    "E3": ("iv-3/r_unpick_arcana",),
    "E5": ("iv-2/r_clerks_bed", "iv-3/r_water_bed", "iv-3/r_bedstones_low", "iv-3/r_bedstones_full"),
    "E10": ("ii-2/r_site_elk_spoils", "i-6/r_ash_beds", "ii-6/r_frost_beds", "iii-5/r_melt_small", "iii-5/r_melt_next",
            "iii-5/r_melt_after"),
    "S1": ("ii-4/r_hers_carts", "ii-2/r_site_road_raids", "ii-4/r_hers_cart", "ii-7/r_gap_worth", "ii-7/r_hedge_worth", "ii-7/r_hedge_grows",
           "ii-7/r_post_bare", "iii-2/r_pins_turn", "iii-8/r_camp_raids", "iii-8/r_watch_raid", "iii-8/r_posts_bend", "iv-1/r_raid_fewer",
           "iv-4/r_line_turns", "iv-4/r_line_turns_both", "iv-4/r_line_dark", "iv-4/r_line_dark_both", "v-3/r_ounce_turned",
           "v-3/r_house_turned"),
    "S2": ("iii-5/r_greens_early", "iii-5/r_greens_tired", "iii-4/r_bank_bare", "iii-4/r_barley_sprout", "iii-7/r_greens_pot",
           "ii-7/r_edward_beds", "iii-4/r_hold_ash", "iii-6/r_thin_source", "iii-7/r_thin_older", "iii-4/r_feed_cost", "iii-5/r_wall_fog",
           "iii-5/r_wall_kept", "iii-5/r_forge_down", "iii-8/r_salt_light"),
    "S3": ("ii-2/r_site_patch_share", "ii-4/r_hers_fire", "iii-4/r_at_post", "iii-5/r_home_regrow", "iii-5/r_post_town", "iii-6/r_relit_town",
           "iv-6/r_pupil_metal", "iv-7/r_crack_lens", "iv-7/r_lodge_stones", "iii-1/r_chitin_pane", "ii-3/r_robert_wood", "iv-4/r_ambrose_wood",
           "ii-2/r_patch_used", "ii-4/first_cart/pays/0", "iii-6/carry_post/pays/0", "iii-1/r_peat_iron", "iv-5/r_jar"),
    "S4": ("iii-4/r_deep_paper", "iii-5/r_sacks_saved", "iii-8/r_first_goods", "iii-8/r_run_oil", "iii-8/r_run_ruddle", "iii-8/r_haul_melt",
           "iii-8/r_haul_dig", "iii-8/r_fed_bed", "iii-8/r_fed_bed_low", "iii-8/r_fed_pans_low", "iv-1/r_sheet_load", "iv-1/r_clerk_load",
           "iv-1/r_run_more", "iv-1/r_run_less", "iv-1/r_run_gut_more", "iv-1/r_run_gut_less", "iv-1/r_run_again",
           "iv-3/r_water_load", "iv-4/r_letter_space", "iv-6/r_deep_trip", "iv-6/r_water_shut", "iv-6/r_cold_shut", "ii-5/r_hair_pelt",
           "ii-5/r_hair_ward", "ii-2/r_fog_food", "iv-1/price_run/pays/0", "iii-1/r_sack_price", "iii-8/r_price_full", "iii-8/r_price_notch",
           "iii-8/r_price_floor", "iii-8/r_price_elder", "iii-8/r_price_split", "iii-8/r_price_ask", "iii-8/r_price_refused",
           "iii-8/r_clay_first", "iii-8/r_clay_next", "iii-8/r_clay_back", "iii-9/r_price_split_clear", "iv-5/r_marian_price"),
    "S5": ("iv-2/r_cold_paper", "iv-3/r_water_cold_paper", "ii-1/r_fish_back", "iv-4/r_lens_crates", "iv-4/r_lens_crate",
           "iv-6/r_cold_burn_wood"),
    "S6": ("iii-8/r_bundles_rot", "v-2/r_gully_cauk", "v-3/r_lit_cauk", "v-5/r_house_far_cauk", "v-5/r_crock_keep",
           "v-5/r_crock_gone", "iii-5/r_ash_next", "iv-7/r_lodge_silver", "v-3/r_piece_cauk", "v-3/r_new_claim", "v-4/r_ward_cauk",
           "v-5/r_partner"),
    "S7": ("after-the-ending/r_lead_roof", "after-the-ending/r_rim_half"),
}
"""Rates that nothing does yet, by the item that brings each, beside those that economy/owners.py counts by kind. An item takes its
own off as it builds them, and none is ever added. Those on raids and on worth came on at once, when they were first counted."""
NOT_THE_TOWNS: Mapping[str, tuple[str, ...]] = {
    "S3": ("iii-5/r_home_pool", "iii-9/r_reserve_kept", "iii-9/r_reserve_margin", "iii-9/r_reserve_grown", "iii-9/r_feast_reserve",
           "iv-7/r_oil_floor", "iv-7/r_oil_floor_raised"),
    "S5": ("iii-6/r_read_wrappers",),
}
"""Rates that read as if they were a town store's, and are of something else: a load, a pool or the reserve, whose two stores
have no cap rule yet, so that nothing fills them. Each with the item whose it is. One whose stores all have `no_cap` acts."""
LATER = frozenset(EffectId(name) for table in (OWED_RATES, NOT_THE_TOWNS) for names in table.values() for name in names)
"""None of these acts."""
POOLS = frozenset({StoreId("game:near_trees"), StoreId("game:chandlery_jars")})
"""What stands somewhere and is only ever carried off. Its rate says how many there were, and none of it is in the town's stores."""
OWN_STORES = {(PlaceId("post"), StoreId("charcoal")), (PlaceId("post"), StoreId("meals"))}
"""A place and what it keeps in a store of its own. Item S3 gives them those stores (EN117); until then their flows and caps
stand still, and never touch the town's."""


def town_stores(effect: Effect) -> tuple[StoreId, ...]:
    """The town's stores an effect reaches."""
    places = [w.place for w in effect.within if isinstance(w, PlaceTarget)]
    return tuple(t.store for t in effect.reaches if isinstance(t, StoreTarget) and t.store not in POOLS
                 and not any((place, t.store) in OWN_STORES for place in places))
