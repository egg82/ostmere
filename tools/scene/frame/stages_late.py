"""The previews' moments from week five on, added to frame/stages.py's STAGES in order, each week on the camp the week
before left."""
from __future__ import annotations

from frame.conditions import State, built


def week_five(s: dict[str, State]) -> None:
    """Week five (app/ashfall_app/rules/days/week_five/day_twenty_nine.toml to day_thirty_three.toml; content/team/designs/week-five.md,
    Art), on the camp as week four left it, its stale night clocks still full: the Drift's grades have to win over them."""
    w5 = s["71_names_night"].then({"feature:drift_two", "action:night_28"}, night_28=20, drift_clock=504, drift_left=336)
    s["84_drift_two"] = w5.then(drift_clock=505)
    s["84_ash_laden"] = w5.then({"chip:ash_laden"}, drift_clock=515)
    s["84_fiddle"] = w5.then(drift_clock=509)
    b22 = w5.then({"feature:run_done", "feature:outpost", "feature:tracker_n5"}, drift_clock=530)
    s["90_pack_yard"] = b22.then({"feature:pack_yard", "action:night_30", "action:dawn_31"}, drift_clock=541, night_30=20, dawn_31=2)
    s["90_dusk_30"] = b22.then({"feature:pack_yard", "action:night_30", "action:dawn_31"}, drift_clock=540, night_30=6)
    s["92_call"] = s["90_pack_yard"].then({"running:call_pack"}, drift_clock=552, dawn_31=12)
    s["92_ward"] = s["92_call"].then({"feature:pack_called", "action:call_clock", "running:ward_gate"},
                                     {"running:call_pack"}, call_clock=1)
    s["92_tracks"] = s["92_ward"].then(drop={"running:ward_gate"}, call_clock=1)
    s["92_tracks_late"] = s["92_tracks"].then(call_clock=4)
    b23 = s["92_tracks"].then(drop={"feature:pack_yard"}, drift_clock=560)
    s["93_larder"] = b23.then({"feature:larder_raided", "running:iron_latch"}, call_clock=7)
    s["93_scrape"] = b23.then({"feature:larder_raided", "feature:hill_walked", "feature:house_found"}, call_clock=15)
    s["96_latch_cat"] = s["93_scrape"].then({"project:iron_latch"} | built("iron_latch", 4), call_clock=30)
    b25 = s["96_latch_cat"].then({"feature:house_woken", "feature:ward_open", "feature:mark_kept", "action:ward_clock",
                                  "action:mark_clock"}, drift_clock=660, ward_clock=50, mark_clock=7)
    s["102_dusk_35"] = b25.then({"action:night_35"}, night_35=6)
    s["102_night_35"] = b25.then({"action:night_35", "feature:week_five_end"}, night_35=20)


def week_six(s: dict[str, State]) -> None:
    """Day thirty-six (app/ashfall_app/rules/days/week_six/day_thirty_six.toml; content/team/week-six/week-six.md, Art),
    on the camp as night 35 left it, its night clocks still full and the Drift's ash run out: the Clear's grade has to win
    over them. The shaft and its build are off the scene, so their stages show what the camp shows meanwhile."""
    x1 = s["102_night_35"].then({"feature:clear_two", "action:clear_back", "action:roofs_clear", "action:track_clear"},
                                drift_left=0, clear_clock=504)
    s["103_clear_two"] = x1
    s["103_fire_wrap"] = x1.then(clear_clock=506)
    s["104_cage"] = x1.then({"feature:cage_found"} | built("lift", 1), clear_clock=508)
    s["105_drum"] = s["104_cage"].then(built("lift", 3), clear_clock=510)
    s["106_lift_woken"] = s["105_drum"].then({"project:lift", "feature:lift_woken", "feature:ward_spent"} | built("lift", 6),
                                             clear_clock=513)
    day_thirty_seven(s)
    day_thirty_eight(s)
    day_thirty_nine(s)


def day_thirty_seven(s: dict[str, State]) -> None:
    """Day thirty-seven (app/ashfall_app/rules/days/week_six/day_thirty_seven.toml), on the camp as B26 left it: the
    galleries, the post and the lift head are off the scene, so its stages show the beds' frost back, night 37 and the
    morning after. X6 comes before the night here, as on the typical route; its stage keeps the plan's number."""
    b26 = s["106_lift_woken"].then({"feature:combat", "action:r3_clock", "action:post_frost"})
    s["107_crawlers"] = b26.then({"feature:crawlers_met"}, clear_clock=518)
    s["109_footprints"] = s["107_crawlers"].then({"chip:frosted", "chip:rimed_post", "feature:prints_found"}, clear_clock=541)
    s["108_dusk_37"] = s["109_footprints"].then({"feature:lamps_down", "action:night_37", "action:colony_lift"},
                                                clear_clock=549, night_37=6)
    s["108_lamps_down"] = s["108_dusk_37"].then(clear_clock=551, night_37=20)
    s["110_names"] = s["108_lamps_down"].then({"feature:names_heard"}, {"chip:frosted"}, clear_clock=559)
    s["111_warm"] = s["110_names"].then({"feature:warm_met", "action:pipe_clock"}, clear_clock=563)


def day_thirty_eight(s: dict[str, State]) -> None:
    """Day thirty-eight (app/ashfall_app/rules/days/week_six/day_thirty_eight.toml), on the camp as B27 left it: P7's trench
    and its stages laid, the pair from the north at the gate and then at the beds, the stone things and the gallery off
    the scene. The pipe's last stages are day thirty-nine's."""
    pipe = s["111_warm"].then({"feature:pipe_found"} | built("forge_pipe", 1), clear_clock=567, pipe_clock=4)
    s["112_glass_pipe"] = pipe
    s["113_keeper"] = pipe.then({"feature:keeper_seen", "project:trench"} | built("forge_pipe", 3), clear_clock=574, pipe_clock=11)
    s["113_steam"] = s["113_keeper"].then({"feature:pipe_10h"}, meals=600)
    s["113_steam_reaping"] = s["113_steam"].then({"answered:o_steam", "answer:o_steam_food", "joined:n27", "joined:n28",
                                                  "running:g_field_reap"}, clear_clock=576, pipe_clock=13)
    s["114_set_down"] = s["113_steam_reaping"].then({"feature:walker_set_down"} | built("forge_pipe", 5), {"running:g_field_reap"},
                                                   clear_clock=588, pipe_clock=25)
    s["115_gallery"] = s["114_set_down"].then({"feature:keepers_met"} | built("forge_pipe", 6), clear_clock=596, pipe_clock=33)


def day_thirty_nine(s: dict[str, State]) -> None:
    """Day thirty-nine (app/ashfall_app/rules/days/week_six/day_thirty_nine.toml), on the camp as B28 left it: the tracker
    laid up and then on the hall's step, P7's last stages and the forge at the trench's end, B29's arrivals and the
    smith (cast on `n3`, as the typical route casts it), the stool, and night 42. The road's fire and the pot are lines
    only, so their stages show the camp meanwhile."""
    laid = s["115_gallery"].then({"chip:laid_up", "action:mending", "action:mend_clock"}, clear_clock=598, mend_clock=2)
    s["116_laid_up"] = laid
    s["116_tracker_up"] = laid.then({"feature:tracker_up"} | built("forge_pipe", 7), clear_clock=620, mend_clock=24)
    s["117_road_fire"] = s["116_tracker_up"].then({"feature:mend_30h", "feature:road_fire"}, clear_clock=626, mend_clock=30)
    s["118_pot"] = s["117_road_fire"].then({"feature:mend_36h", "feature:pot_back"} | built("forge_pipe", 8),
                                           clear_clock=632, mend_clock=36)
    s["119_pipe_laid"] = s["118_pot"].then({"feature:pipe_laid"} | built("forge_pipe", 10), clear_clock=634, mend_clock=38)
    lit = s["119_pipe_laid"].then({"project:bind_forge", "feature:esteem", "feature:forge_lit", "action:forge_clock",
                                   "joined:n26", "joined:n29", "joined:n30", "feature:smith_n3"},
                                  clear_clock=636, mend_clock=40, forge_clock=1)
    s["119_forge_lit"] = lit
    s["119_first_iron"] = lit.then({"feature:forge_2h"}, clear_clock=639, mend_clock=43, forge_clock=4)
    s["120_stool"] = s["119_first_iron"].then({"feature:stool_taken", "answered:o_first_iron"}, {"chip:laid_up"},
                                              clear_clock=644, mend_clock=48, forge_clock=9)
    dusk = s["120_stool"].then({"action:night_42", "feature:week_six_end"}, clear_clock=672, mend_clock=76, forge_clock=36)
    s["121_dusk_42"] = dusk.then(night_42=6)
    s["121_night_42"] = dusk.then(night_42=20)


def week_seven(s: dict[str, State]) -> None:
    """Day forty-three (app/ashfall_app/rules/days/week_seven/day_forty_three.toml; content/team/week-seven/week-seven.md,
    Art), on the camp as night 42 left it, its night clocks still full: the Still's grade has to win over them, and the
    night's stars and fire end at the turn. The lamp line and the gallery are off the scene, so their stages show the
    camp meanwhile."""
    w1 = s["121_night_42"].then({"feature:still_three", "action:still_back", "action:frost_ends", "action:post_frost_ends"},
                                still_clock=504, mend_clock=82, forge_clock=42)
    s["122_still_three"] = w1
    s["123_lamp_line"] = w1.then({"feature:way_begun"} | built("lamp_way", 1), still_clock=507, mend_clock=85, forge_clock=45)
    s["124_lamp_moved"] = s["123_lamp_line"].then(built("lamp_way", 3), still_clock=510, mend_clock=88, forge_clock=48)
    s["125_chamber"] = s["124_lamp_moved"].then({"project:lamp_way", "project:go_in_alone", "feature:still_8h",
                                                 "feature:chamber_seen"} | built("lamp_way", 6),
                                                still_clock=513, mend_clock=91, forge_clock=51)
    deep = s["125_chamber"].then({"action:deep_clock", "action:seam_damp", "feature:forge_asked", "project:walk_deep",
                                  "feature:salamanders_met"},
                                 still_clock=520, mend_clock=98, forge_clock=58, deep_clock=7, deep_trips=1)
    s["126_salamanders"] = deep
    s["127_iron_red"] = deep.then({"project:try_hold", "feature:iron_red"}, still_clock=522, mend_clock=100, forge_clock=60,
                                  deep_clock=9)
    s["128_snap_back"] = s["127_iron_red"].then(still_clock=526, mend_clock=104, forge_clock=64, deep_clock=13)
    s["129_lesson"] = s["128_snap_back"].then({"feature:meals_700", "answered:o_hammer", "answer:o_hammer_food",
                                               "joined:n34", "joined:n35", "joined:n36", "joined:n37",
                                               "project:ask_old_man", "feature:holding_told"},
                                              still_clock=564, mend_clock=142, forge_clock=102, deep_clock=51, meals=700)
    w8 = s["129_lesson"].then({"action:hold_clock", "feature:books_came", "joined:n31", "joined:n32", "joined:n33"},
                              still_clock=568, mend_clock=146, forge_clock=106, deep_clock=55, hold_clock=4)
    s["130_scribes"] = w8
    s["131_floor_hot"] = w8.then({"feature:floor_hot", "feature:hold_6h"} | built("scriptorium", 2), still_clock=576,
                                 mend_clock=154, forge_clock=114, deep_clock=63, hold_clock=12)
    s["132_crack"] = s["131_floor_hot"].then(still_clock=582, mend_clock=160, forge_clock=120, deep_clock=69, hold_clock=20)
    s["133_held"] = s["132_crack"].then({"feature:seam_held"}, still_clock=584, mend_clock=162, forge_clock=122,
                                        deep_clock=71, hold_clock=22)
    week_seven_end(s)


def week_seven_end(s: dict[str, State]) -> None:
    """Day forty-six (app/ashfall_app/rules/days/week_seven/day_forty_six.toml) on `cold_clock` from B32, P8's stages and
    `read_clock` from B33, then dusk 49 on the calendar: the post and the road are off the scene, so W11 to W13 and
    W15 show the camp meanwhile."""
    cold = s["133_held"].then({"action:cold_clock", "action:post_freeze", "feature:post_smoke"}, still_clock=596,
                              mend_clock=174, forge_clock=134, deep_clock=83, hold_clock=34, cold_clock=12)
    s["134_post_smoke"] = cold
    s["135_page_wrist"] = cold.then({"feature:cold_18h", "feature:page_by_wrist"} | built("scriptorium", 5), still_clock=602,
                                    cold_clock=18, hold_clock=40)
    s["136_frozen_sacks"] = s["135_page_wrist"].then({"feature:sacks_frozen", "action:sacks_lost"}, still_clock=614,
                                                     cold_clock=30, hold_clock=52)
    s["137_burning"] = s["136_frozen_sacks"].then({"feature:post_cold", "left:n25"} | built("scriptorium", 9),
                                                  still_clock=628, cold_clock=44, hold_clock=66)
    s["138_seal"] = s["137_burning"].then({"project:scriptorium", "feature:books_housed", "project:read_the_mark",
                                           "feature:self_actualization", "feature:script_read", "action:read_clock"}
                                          | built("scriptorium", 10), still_clock=632, cold_clock=48, hold_clock=70)
    s["139_fog_call"] = s["138_seal"].then({"joined:n38", "joined:n39", "joined:n40", "answered:o_fog", "answer:o_fog_food",
                                            "joined:n41", "joined:n42", "feature:fog_call"}, still_clock=638, cold_clock=54,
                                           hold_clock=76, read_clock=6)
    dusk = s["139_fog_call"].then({"action:night_49", "feature:week_seven_end"}, still_clock=666, cold_clock=82,
                                  hold_clock=104, read_clock=34)
    s["140_owl"] = dusk
    s["140_night_49"] = dusk.then(night_49=20)


def week_eight(s: dict[str, State]) -> None:
    """Day fifty (app/ashfall_app/rules/days/week_eight/day_fifty.toml) on `drift_clock`, which has run since week two: the
    turn's morning ends night 49's grade, V2 tears the snares out, `snare_line` lays them again, A53 walks the line at first
    light and B34 lands at its finish."""
    turned = s["140_night_49"].then({"feature:drift_three", "action:drift_back", "action:still_left_ends",
                                     "action:damp_left_ends", "action:fish_rising_ends", "chip:ash_laden"},
                                    drift_clock=1009, drift_left=336)
    s["141_drift_three"] = turned
    s["142_snares_torn"] = turned.then({"feature:snares_torn"}, {"chip:ash_laden"}, drift_clock=1011, drift_left=332)
    s["143_stick_tracks"] = s["142_snares_torn"].then({"running:snare_line"} | built("snare_line", 2), drift_clock=1013,
                                                      drift_left=328)
    s["144_walking"] = s["143_stick_tracks"].then({"running:walk_the_line"} | built("snare_line", 4),
                                                  {"running:snare_line"}, drift_clock=1016, drift_left=322)
    s["144_the_knot"] = s["144_walking"].then({"project:walk_the_line", "feature:knot_known", "joined:n43"},
                                              {"running:walk_the_line"}, drift_clock=1017, drift_left=320)
    week_eight_camp(s)


def week_eight_camp(s: dict[str, State]) -> None:
    """Day fifty-one (app/ashfall_app/rules/days/week_eight/day_fifty_one.toml) on `knot_clock` from B34: V5 lays the camp
    out and n44 joins, P9's third stage starts the raid before V6, its sixth brings V7, and B35 lands at A54's finish. The
    camp is off the scene, so the stages past V5 show the town meanwhile."""
    laid = s["144_the_knot"].then({"action:knot_clock", "feature:camp_laid", "joined:n44"}, drift_clock=1023, drift_left=308,
                                  knot_clock=6)
    s["145_camp_laid"] = laid
    s["146_raid_dark"] = laid.then({"feature:camp_half", "feature:combat", "action:raid_camp", "feature:raiders_seen"},
                                   drift_clock=1031, drift_left=292, knot_clock=14)
    s["147_elder_word"] = s["146_raid_dark"].then({"feature:camp_built", "feature:elder_word"}, drift_clock=1037,
                                                  drift_left=280, knot_clock=20)
    s["148_the_trade"] = s["147_elder_word"].then({"project:go_to_elder", "feature:warm_trade", "action:vent_breath",
                                                   "action:camp_clock"}, drift_clock=1041, drift_left=272, knot_clock=24)
    week_eight_dig(s)


def week_eight_dig(s: dict[str, State]) -> None:
    """Day fifty-two (app/ashfall_app/rules/days/week_eight/day_fifty_two.toml) on `camp_clock` from B35: V9 marks the hall
    and shows the dig, O-split asks at the gate and is answered, `dig_hall`'s second stage brings V10, V11 shows the road
    and Lucy's ladder is lashed, the fifth stage brings V12, and B36 lands at A55's finish on the morning of day 53."""
    marked = s["148_the_trade"].then({"feature:split_back", "feature:hall_marked"}, drift_clock=1051, drift_left=252,
                                     camp_clock=10)
    s["149_hall_stood_here"] = marked
    s["149_split_asks"] = marked.then(built("dig_hall", 1), drift_clock=1055, drift_left=244, camp_clock=14)
    s["150_first_floor"] = s["149_split_asks"].then({"answered:o_split", "answer:o_split_food", "joined:n45", "joined:n46",
                                                     "feature:first_floor"} | built("dig_hall", 2), drift_clock=1059,
                                                    drift_left=236, camp_clock=18)
    s["151_flats"] = s["150_first_floor"].then({"feature:road_shown", "project:dig_ladder"} | built("dig_hall", 3),
                                               drift_clock=1063, drift_left=228, camp_clock=22)
    s["152_second_floor"] = s["151_flats"].then({"chip:camp_choked"} | built("dig_hall", 5), drift_clock=1073, drift_left=208,
                                                camp_clock=32)
    s["153_layers"] = s["152_second_floor"].then({"feature:dig_done", "project:into_the_dig", "feature:layers_seen",
                                                  "action:layers_clock"} | built("dig_hall", 6), drift_clock=1089,
                                                 drift_left=176, camp_clock=48)
    week_eight_road(s)


def week_eight_road(s: dict[str, State]) -> None:
    """Day fifty-three (app/ashfall_app/rules/days/week_eight/day_fifty_three.toml) on `layers_clock` from B36 and
    `camp_clock`: the causeway's third stage brings V13, its ninth V14, SB-face comes on `camp_clock`, B37 lands at A56's
    finish, V15 six hours on `r4_clock`, and V16 at dusk 56, which night 56 follows."""
    s["154_first_paces"] = s["153_layers"].then({"feature:causeway_third", "feature:paces_held"} | built("causeway", 3),
                                                drift_clock=1093, drift_left=168, camp_clock=52, layers_clock=4)
    s["155_sunk"] = s["154_first_paces"].then({"feature:stones_sunk", "project:flats_poles"} | built("causeway", 9),
                                              drift_clock=1115, drift_left=124, camp_clock=74, layers_clock=26)
    s["156_no_face"] = s["155_sunk"].then({"feature:face_told"}, drift_clock=1138, drift_left=78, camp_clock=97,
                                          layers_clock=49)
    s["157_far_side"] = s["156_no_face"].then({"feature:causeway_laid", "project:far_end", "feature:far_side",
                                               "feature:n13_stays", "action:r4_clock"} | built("causeway", 12),
                                              drift_clock=1141, drift_left=72, camp_clock=100, layers_clock=52)
    s["158_far_lights"] = s["157_far_side"].then({"feature:far_lights"}, drift_clock=1147, drift_left=60, camp_clock=106,
                                                 layers_clock=58, r4_clock=6)
    s["159_wasp"] = s["158_far_lights"].then({"action:night_56", "feature:week_eight_end"}, drift_clock=1170, drift_left=14,
                                             camp_clock=129, layers_clock=81, r4_clock=29)
    s["159_night_56"] = s["159_wasp"].then(drift_clock=1171, drift_left=12, camp_clock=130, layers_clock=82, r4_clock=30,
                                           night_56=20)
