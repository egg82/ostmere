"""The client's colours keep WCAG contrast (tests/contrast.py reads them from game.css): text 4.5:1, large text, a
control's border and a mix hue 3:1. Testers called the scheme low-contrast; this holds the line for the controls, the
text and the bars."""
from tests.contrast import CSS, Pair, background_of, game_css, hue_pairs, luminance, pairs, parse_color, ratio, rules, tokens

def solid[C](found: tuple[C, float] | None) -> C:
    """The colour of one that is there and lets nothing through."""
    assert found is not None and found[1] == 1
    return found[0]


def failing(found: list[Pair]) -> list[str]:
    return [f"{p.what}: {p.fg} on {p.bg} is {p.ratio:.2f}, needs {p.need}" for p in found
            if p.ratio < p.need]


def test_the_stylesheet_is_actually_read():
    found = pairs(game_css())
    assert len(found) > 80 and any(p.what.endswith("border") for p in found)


def test_text_and_control_borders_meet_wcag():
    assert failing(pairs(game_css())) == []


def test_a_card_that_cant_start_has_the_tile_dimmed_and_its_words_at_full_contrast():
    """SC23, the new game's tile: the same one, on a quieter ground and edge with no light under it."""
    tok = tokens(rules(game_css()))
    work = rules((CSS.parent / "reset" / "css" / "work.css").read_text())
    by = {r.selector: r for r in work}
    tile, dim = by[".work-card > .card-tap"], by[".work-card:is(.unready, .busy) > .card-tap"]
    grounds = [solid(background_of(r, tok)) for r in (tile, dim)]
    assert luminance(grounds[1]) < luminance(grounds[0])
    assert "var(--drop)" in tile.decls["--own"] and "var(--drop)" not in dim.decls["--own"]
    for name in ("--ink", "--ink-hi", "--ink-dim", "--alarm"):
        assert ratio(solid(parse_color(tok[name], tok)), grounds[1]) >= 4.5, name
    words = {"color", "opacity", "filter", "font-weight", "display", "order", "visibility"}
    waiting = [r for r in work if ".unready" in r.selector or ".busy" in r.selector or ".goal .card-title" in r.selector]
    assert waiting and [(r.selector, sorted(words & r.decls.keys())) for r in waiting if words & r.decls.keys()] == []


def test_a_job_of_the_everyday_block_under_way_keeps_the_tiles_ground():
    """The darker ground is the fill's, and these have no fill: on it alone they read as dimmer than one that can't start."""
    work = [r.selector for r in rules((CSS.parent / "reset" / "css" / "work.css").read_text()) if "card-tap" in r.selector and "--track" in r.decls.get("background", "")]
    assert work == [".work-card.running:not(.every-day) > .card-tap"]


def test_the_check_fails_on_a_low_contrast_pair():
    """Control: a planted grey-on-grey rule and a dim hue label are both reported."""
    css = ":root { --bg: #121012; --raise: #19161a; }\n" \
          ".bad { color: #3a3a3a; }\n.hue-1 { --hue: #888888; }\n.ok { color: #ffffff; background: var(--hue); }\n" \
          ".big { color: #777777; font-size: 2rem; }\n"
    out = failing(pairs(css))
    assert any(".bad" in line for line in out) and any(".ok" in line for line in out)
    assert not any(".big" in line for line in out)   # 3.9:1 passes as large text


def test_every_mix_hue_stands_off_what_it_sits_on():
    found = hue_pairs(game_css())
    assert len(found) >= 18, "the six mix hues against three surfaces were not all read"
    assert failing(found) == []


def test_the_hue_check_fails_on_a_dim_hue():
    """Control: a hue too near the page is reported; a bright one is not."""
    css = ":root { --bg: #0f0f14; --track: #0b0b0f; --raise: #16161d; }\n.hue-0 { --hue: #3a3a44; }\n.hue-1 { --hue: #c9a35c; }\n"
    out = failing(hue_pairs(css))
    assert any("#3a3a44" in line for line in out) and not any("#c9a35c" in line for line in out)
