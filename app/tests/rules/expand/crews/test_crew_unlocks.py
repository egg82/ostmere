"""A crew's copy of a town card unlocks with the card's person copies (rules/groups.py, with_crew_unlocks), not at the
next join: an outcome that unlocks a person's copy of a town card also unlocks every crew copy of it that exists in its
chapter, and a join hands a crew no copy before its person copies are unlocked."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from ashfall_app.rules.entries.entries import OutcomeEntry
from ashfall_app.rules.groups import crew_copies
from ashfall_app.rules.refs import outcomes
from ashfall_app.engine.savefile.codec import rules_digest
from ashfall_app.rules.schema import CHAPTERS, OPENING, Opening, chapter_ends, load_opening, to_rules


def cards_of(out: OutcomeEntry) -> set[str]:
    return {u.id for u in out.unlocks if u.unlock_kind == "card"}


@pytest.fixture(scope="module")
def chapter_states() -> list[Opening]:
    return chapter_ends(load_opening(OPENING, ()), CHAPTERS)


def arrivals(states: list[Opening]) -> list[tuple[int, Opening, str, OutcomeEntry]]:
    """Each outcome with the chapter index it first appears in, and that chapter's end state."""
    seen: set[str] = set()
    out: list[tuple[int, Opening, str, OutcomeEntry]] = []
    for k, state in enumerate(states):
        for where, o in outcomes(state):
            if where not in seen:
                seen.add(where)
                out.append((k, state, where, o))
    return out


def test_an_outcome_unlocking_a_person_copy_unlocks_the_crew_copies_that_exist(chapter_states: list[Opening]):
    missing: dict[tuple[str, str], list[str]] = {}
    seen: set[str] = set()
    made: set[str] = set()
    for _, state, where, o in arrivals(chapter_states):
        by_person = crew_copies(state)
        made |= {c for v in by_person.values() for c in v}
        got = cards_of(o)
        for person in got & by_person.keys():
            seen.add(person)
            if set(by_person[person]) - got:
                missing[where, person] = sorted(set(by_person[person]) - got)
    assert seen and {"g_field_fog_fish", "g_hearth_wash_meat"} <= made
    assert not missing, missing


def test_a_join_hands_a_crew_no_copy_before_its_person_copies_unlock(chapter_states: list[Opening],
                                                                     shipped_opening: Opening):
    by_person = crew_copies(shipped_opening)
    person_of: dict[str, list[str]] = {}
    for p, crews in by_person.items():
        for c in crews:
            person_of.setdefault(c, []).append(p)
    first_person: dict[str, int] = {}
    chapter_of: dict[str, int] = {}
    for k, _, where, o in arrivals(chapter_states):
        chapter_of[where] = k
        for p in cards_of(o) & by_person.keys():
            first_person[p] = min(k, first_person.get(p, k))
    early: dict[str, list[str]] = {}
    for where, out in outcomes(shipped_opening):
        if where not in chapter_of or not (out.joins or out.marks):
            continue
        for c in cards_of(out) & set(person_of):
            firsts = [first_person[p] for p in person_of[c] if p in first_person]
            if firsts and min(firsts) > chapter_of[where]:
                early.setdefault(where, []).append(c)
    assert chapter_of and not early, early


def test_a_join_hands_a_crew_the_copies_whose_person_copies_unlocked_before_it_was_declared(
    chapter_states: list[Opening], shipped_opening: Opening,
):
    """Person copy unlocked in chapter A, crew joined in B > A, another person's copy unlocked in C > B: the crew copy
    is unlocked at B's join too, not left to C's outcome. A card naming a store some outcome unlocks waits for its own
    outcome, which is gated on that store."""
    by_person = crew_copies(shipped_opening)
    stores = {u.id for _, o in outcomes(shipped_opening) for u in o.unlocks if u.unlock_kind == "store"}
    ungated = {c.id for c in shipped_opening.cards if not {f.store for f in [*c.inputs, *c.drains, *c.costs]} & stores}
    group_of = {x.id: x.group for x in shipped_opening.lanes if x.group is not None}
    lane_of = {c.id: c.lane for c in shipped_opening.cards}
    at: dict[str, int] = {}
    unlocking: dict[str, list[int]] = {}
    for k, _, where, o in arrivals(chapter_states):
        at[where] = k
        for p in cards_of(o) & by_person.keys():
            unlocking.setdefault(p, []).append(k)
    when: dict[str, list[int]] = {}
    for p, crews in by_person.items():
        for c in crews:
            when.setdefault(c, []).extend(unlocking.get(p, []))
    checked = 0
    missing: dict[str, list[str]] = {}
    for where, out in outcomes(shipped_opening):
        lanes = [j.lane for j in out.joins if not j.own_split] + [m.lane for m in out.marks if not m.own_split]
        if where not in at or not lanes:
            continue
        groups = {group_of[x] for x in lanes if x in group_of}
        for c, ks in when.items():
            if ks and lane_of[c] in groups and c in ungated and min(ks) < at[where] < max(ks):
                checked += 1
                if c not in cards_of(out):
                    missing.setdefault(where, []).append(c)
    assert checked and not missing, missing


SCRIPT = ("from ashfall_app.engine.savefile.codec import rules_digest\n"
          "from ashfall_app.rules.schema import load_opening, to_rules\n"
          "print(rules_digest(to_rules(load_opening())))")


@pytest.fixture(scope="module")
def digest_under_another_seed() -> str:
    """The shipped rules' digest from a cold process under another hash seed: setup, timed as a shared fixture."""
    app = Path(__file__).resolve().parents[4]
    seed = "2" if os.environ.get("PYTHONHASHSEED") == "1" else "1"
    return subprocess.run([sys.executable, "-c", SCRIPT], cwd=app, capture_output=True, text=True, timeout=120,
                          env=dict(os.environ, PYTHONHASHSEED=seed, PYTHONPATH=str(app))).stdout.strip()


def test_the_loaded_rules_digest_is_the_same_under_any_hash_seed(shipped_opening: Opening, digest_under_another_seed: str):
    """A pod's rules digest and a chapter's save key must not depend on set order: the derived unlocks keep a listed order."""
    assert digest_under_another_seed == rules_digest(to_rules(shipped_opening)), digest_under_another_seed
