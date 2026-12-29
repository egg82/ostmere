"""EN47: something can always come of a card for any party that can be sent on it. One pass over the real cards, nothing played."""
from collections.abc import Iterator, Mapping
from dataclasses import replace
from itertools import combinations, product

from ashfall_app.design.cards import ByParty, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Condition, Fact, Name, Not, Value
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.evaluate import holds, reads
from ashfall_app.engine.core.ids import CardId

type Said = Mapping[Name, Value | frozenset[str]]

KNOWN = {"nest_again"}
"""It can be sent before its setting is set, and while that says to leave it be. The sheets owe either an outcome or a first value."""


def could_be(when: Condition, given: Said) -> bool:
    """False only if it can't hold, whatever the names that aren't given are."""
    if isinstance(when, Atom):
        return (when.fact, when.name) not in given or holds(when, given.__getitem__)
    if isinstance(when, Not):
        return not must_be(when.part, given)
    return (all if when.every else any)(could_be(part, given) for part in when.parts)


def must_be(when: Condition, given: Said) -> bool:
    if isinstance(when, Atom):
        return (when.fact, when.name) in given and holds(when, given.__getitem__)
    if isinstance(when, Not):
        return not could_be(when.part, given)
    return (all if when.every else any)(must_be(part, given) for part in when.parts)


def against(when: Condition) -> Iterator[Atom]:
    if isinstance(when, Atom):
        yield when
    else:
        for part in (when.part,) if isinstance(when, Not) else when.parts:
            yield from against(part)


def could_say(made: Catalogue, card: Card, name: Name) -> tuple[Value, ...]:
    """Everything a condition of this card could tell apart."""
    named = {a.against for when in (card.when, *(o.when for o in card.outcomes)) for a in against(when) if (a.fact, a.name) == name}
    if name[0] is not Fact.STATE:
        return (0, 1, 2, 3) if name[0] in (Fact.STAGE, Fact.DAYS, Fact.VISITED) else (True, False)
    values = next((s.values for s in made.states.values() if s.id == name[1]), ())
    other = next((v for v in values if v not in named), None)
    return tuple(dict.fromkeys((None, *(v for v in named if v is not None), *((other,) if values else (True,)))))


def parties(card: Card) -> list[tuple[str, ...]]:
    if not isinstance(card.doer, ByParty):
        return [()]
    could, most = dict.fromkeys((*card.doer.come, *card.doer.if_empty)), max(case.value for case in card.doer.slots)
    return [who for n in range(max(1, card.doer.least), most + 1) for who in combinations(map(str, could), n)]


def with_none(made: Catalogue, card: Card) -> list[Said]:
    """Every way things can stand in which a party can go and nothing can come of it."""
    mine = {(Fact.SENT, str(card.id)), (Fact.PARTY, str(card.id))}
    names = sorted({n for o in card.outcomes for w in (o.when, *(c.when for c in o.odds)) for n in reads(w)} - mine, key=str)
    if any(o.when == ALWAYS and o.odds[-1].when == ALWAYS and all(c.value for c in o.odds) for o in card.outcomes):
        return []
    out = list[Said]()
    for who in parties(card):
        for values in product(*(could_say(made, card, n) for n in names)):
            said: Said = {**dict(zip(names, values, strict=True)), (Fact.SENT, str(card.id)): frozenset(who), (Fact.PARTY, str(card.id)): len(who)}
            kept_off = isinstance(card.doer, ByParty) and any(
                isinstance(m.who, PersonTarget) and m.who.person in who and must_be(m.when, said) for m in card.doer.leaves_out)
            there = said.__getitem__
            come = any(holds(o.when, there) and next((c.value for c in o.odds if holds(c.when, there)), 0) for o in card.outcomes)
            if not come and not kept_off and could_be(card.when, said):
                out.append(said)
    return out


def test_something_can_come_of_every_card_that_can_be_sent(made: Catalogue) -> None:
    cards = [card for card in made.cards.values() if card.outcomes]
    assert len(cards) > 50
    assert {str(c.id) for c in cards if with_none(made, c)} == KNOWN


def test_the_pass_sees_a_card_that_loses_an_outcome(made: Catalogue) -> None:
    card = made.cards[CardId("night_stakes")]
    assert with_none(made, replace(card, outcomes=tuple(o for o in card.outcomes if o.id != "chased off")))
