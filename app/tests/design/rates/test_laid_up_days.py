"""Ruling 475: how long somebody is laid up is told by a rate that is only shown, and ended by a condition on the days since. The two
agree. The pairs are found in the records: the rate's `when`, or the rule of the flag it names, leads to what ends the hurt."""
from collections.abc import Iterator

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Condition, Fact, Join, Not, Op
from ashfall_app.design.effects import Effect, On
from ashfall_app.design.ids import StateId
from ashfall_app.design.cards import SetTo

PLAYERS = StateId("player_is")
"""A rate that is paired by what its outcomes set (ii-3/r_list_hurt) says in its words that the player isn't meant, who has days of their
own there. No field says it."""


def parts(when: Condition) -> list[Condition]:
    if isinstance(when, Join) and when.every:
        return [p for part in when.parts for p in parts(part)]
    return [] if isinstance(when, Atom) and when.fact is Fact.OPENED else [when]


def inside(when: Condition) -> Iterator[Atom]:
    match when:
        case Atom():
            yield when
        case Not(part):
            yield from inside(part)
        case Join(_, among):
            for part in among:
                yield from inside(part)


def days(when: list[Condition]) -> set[object]:
    return {a.against for part in when for a in inside(part) if a.fact is Fact.DAYS and a.op is Op.AT_LEAST}


def hurt_while(made: Catalogue, rate: Effect) -> list[Condition]:
    """The rate's `when`, with a flag's own rule in its place."""
    out = list[Condition]()
    for part in parts(rate.when):
        rule = made.states[StateId(part.name)].rule if isinstance(part, Atom) and part.fact is Fact.STATE and part.op is Op.TRUE else ()
        out += [p for case in rule or () for p in parts(case.when)] or [part]
    return out


def ends(made: Catalogue, rate: Effect) -> dict[str, set[object]]:
    """The days in what ends the hurt, by where they stand: the flag's own rule, or each scene that waits some days on the same hurt and
    puts somebody back in the town."""
    hurt = hurt_while(made, rate)
    if own := days(hurt):
        return {"its own rule": own}
    over = {a.name for part in hurt if isinstance(part, Not) for a in inside(part) if a.fact is Fact.SEEN}
    wants = [part for part in hurt if not isinstance(part, Not)]
    up = [b for b in made.beats.values() if days(parts(b.when)) and SetTo("town") in b.sets.values() and (not over or b.id in over)]
    named = [b for b in up if all(part in parts(b.when) for part in wants)]
    noted = set_beside(made, hurt)
    return {str(b.id): days(parts(b.when)) for b in named or [b for b in up if noted & states_in(parts(b.when)) and set(b.sets) != {PLAYERS}]}


def states_in(when: list[Condition]) -> set[tuple[str, object]]:
    return {(a.name, a.against) for part in when for a in inside(part) if a.fact is Fact.STATE and a.op is Op.IS}


def set_beside(made: Catalogue, hurt: list[Condition]) -> set[tuple[str, object]]:
    """What the outcomes that set this hurt set with it, such as who it was."""
    reads = states_in(hurt)
    puts = [{(str(s), to.value) for s, to in o.sets.items() if isinstance(to, SetTo)} for c in made.cards.values() for o in c.outcomes]
    return {pair for put in puts if put & reads for pair in put - reads}


def test_the_days_a_hurt_is_said_to_last_are_the_days_until_it_ends(made: Catalogue) -> None:
    told = [e for e in made.effects.values() if e.on is On.SHOWN and e.of == "hurt"]
    assert told, "no rate says how long a hurt lasts"
    found = {e.id: ends(made, e) for e in told}
    assert not [i for i, where in found.items() if not where], "nothing found that ends the hurt"
    assert not {e.id: found[e.id] for e in told if any(n != {e.amount} for n in found[e.id].values())}
    assert all(e.unit == "days" for e in told)
