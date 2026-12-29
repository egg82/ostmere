"""The lines of the opening that are not main's: design's edits of the first two days (issue 949, the content reset, design session 84).
Every word of the opening is otherwise main's, whole and in order, with the capitals of ruling S13 (design 95). These ids,
and no others, leave that comparison."""
import re

CUT = frozenset({"l_cooking_open", "l_camp_8"})
"""Said no more. Their card and their level of the camp stay."""
GOES = frozenset(f"l_walk_out{n}.v2" for n in ("", "_2", "_3", "_4"))
"""What is said on the walk when the player is the one who went. Main's four are said when she goes."""
REWRITTEN = GOES | frozenset("""
    l_fire_lit l_snare_3 l_tired l_camp_3 l_camp_7 up_smoked up_smoked_smoke_roots l_b3_4 l_her_row l_her_first l_her_rule l_offer_1
    l_offer_2 l_b4_4 l_b4_h2 l_b4_h3 n_day_b2 j_coat_first j_knap_first j_snares_first j_prints_first n_day_b3 j_give_stool_first
    j_thick_birch_first j_screen_first j_flagged_floor_first n_day_b4 n_day_b4_t_b4_she_went l_camp_6 l_night_2b""".split())
"""New words under the same id, and the new versions above."""


def capitals(text: str) -> str:
    """Main's words as the page writes them: a capital at the start of each sentence, and on a person's name."""
    started = re.sub(r"(^|[.?!] )([a-z])", lambda m: m[1] + m[2].upper(), text)
    return re.sub(r"\blucy\b", "Lucy", started)
