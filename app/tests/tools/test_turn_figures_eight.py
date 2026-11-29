"""Week eight's turn figures (turn_figures.eight_text) from a route's saved end: a figure that could not be read says
`unknown`, never a number, and each column names the end it came from."""
from dataclasses import dataclass


from ashfall_app.engine import Rules, Save, advance, new_save, value
from tests.daythree.play.content import rules3
from tests.weektwo.turn_figures import items
from tools.turn_figures import eight as tf


@dataclass(frozen=True)
class End:
    rules: Rules
    save: Save


def ended(at_s: int) -> End:
    rules = rules3()
    return End(rules, advance(new_save(rules), rules, at_s))


def table(text: str) -> list[list[str]]:
    return [[c.strip() for c in line.strip("|").split("|")] for line in text.splitlines() if line.startswith("|")]


def test_a_route_with_no_saved_end_is_unknown_in_every_row_and_never_a_number():
    rows = table(tf.text("fortyfour", {"typical": ended(3600), "sharp": None}))
    head = rows[0]
    gone = [i for i, h in enumerate(head) if h.startswith("sharp")]
    kept = [i for i, h in enumerate(head) if h.startswith("typical")]
    assert len(gone) == 2 and len(kept) == 2 and len(rows) > 60, "the table reads almost nothing"
    assert all(r[i] == tf.UNKNOWN for r in rows[2:] for i in gone)
    assert not any(r[i] == tf.UNKNOWN for r in rows[2:] for i in kept)


def test_each_column_names_the_end_it_was_read_from():
    head = table(tf.text("fortyfour", {"typical": ended(3600)}))[0]
    assert head[1:] == ["typical end (1.00 h)", "typical at 1176 h (projected from 1.00 h)"]


def test_an_end_past_the_turn_has_no_projection():
    rows = table(tf.text("fortyfour", {"typical": ended(tf.TURN_S + 3600)}))
    assert all(r[2] == tf.UNKNOWN for r in rows[2:]) and not any(r[1] == tf.UNKNOWN for r in rows[2:])


def test_the_arrivals_count_and_camp_marker_lead_and_every_store_has_a_row():
    p = ended(3600)
    rows = table(tf.text("fortyfour", {"typical": p}))
    assert [r[0] for r in rows[2:4]] == ["arrivals count (`arrivals`)", "camp marker (`camp`)"]
    labels = {r[0] for r in rows}
    assert {f"store {d.id}" for d in p.rules.stores} <= labels
    arrivals = next(d.id for d in p.rules.stores if str(d.id) == "arrivals")
    assert rows[2][1].startswith(items(value(p.save, p.rules, arrivals, p.save.time)))
