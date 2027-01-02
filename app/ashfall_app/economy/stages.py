"""Where a card stands, from its record and its share of the save alone."""
from collections.abc import Mapping
from fractions import Fraction

from ..design.cards import Again, ByCrew, ByParty, Card
from ..design.catalogue import Catalogue
from ..design.conditions import ALWAYS, Fact, Facts
from ..design.effects import Per, PersonTarget
from ..design.evaluate import first
from ..design.ids import OPENING, PLAYER, PersonId, PlaceId
from ..engine.core.ids import CardId, StoreId
from .state import UNTOUCHED, CardState, Economy, QueuedTap

TOWN = PlaceId("town")
OWN_DAYS = StoreId("own_days")
"""An input that is no store: days of the player's whole share. The stage lasts that long (EN105)."""


def under_way(state: CardState) -> bool:
    return state.work is not None


def finished(state: CardState, card: Card) -> bool:
    return card.stages is not None and card.between is None and state.stage >= card.stages


def takes_settings(state: CardState, card: Card, facts: Facts) -> bool:
    """Its settings can be changed. A round still out outlasts this: a card stays open for it after its `when` has stopped holding."""
    return not finished(state, card) and facts.holds(card.when)


def goes_again(state: CardState, card: Card) -> bool:
    """It has had its first, and goes by itself from then on (EN89)."""
    return card.between is not None and state.stage >= (card.stages or 0)


def goes_round(card: Card) -> bool:
    """Its people go out on it again by themselves."""
    return card.stages is None or card.between is not None


def next_goers(card: Card, state: CardState) -> tuple[PersonId, ...] | None:
    """Whoever was picked goes again on an unlimited card (EN38), but never the player by themselves, whom it takes away (SC81)."""
    if card.stages is None and card.between is None and state.trip and state.next_party and PLAYER in state.trip.people:
        return ()
    return state.next_party


def mixable(state: CardState, card: Card) -> bool:
    """A mix can take it in: hands do it, and it isn't over. One that is over stays in a mix that has it."""
    alone = card.standing is not None and bool(card.standing.by_itself)
    return not card.passes and not alone and not finished(state, card)


def rule_takes(state: CardState, card: Card, facts: Facts) -> bool:
    """A rule on anybody's day but the player's can name it: a line that a mix could take in, and no load."""
    return card.standing is not None and card.standing.load is None and mixable(state, card) and facts.holds(card.when)


def reached(state: CardState, card: Card) -> int:
    """The stages it has been through, as its face counts them. A standing card's 1 says only that it stands."""
    return 0 if card.standing else state.stage


def between(state: CardState, card: Card) -> bool:
    return not under_way(state) and not finished(state, card)


def stays_put(card: Card, facts: Facts) -> bool:
    """Nobody goes unsent: its `waits` holds, or its own party has the player in it, whom nothing but their press, their rule or their entry in
    Next sends out (SC81)."""
    doer = card.doer
    return isinstance(doer, ByParty) and (PLAYER in doer.if_empty or facts.holds(doer.waits))


def sent_by_next(economy: Economy, card: Card) -> bool:
    """An answer was the party's start (SC81): it goes with nobody picked, as its entry of Next can begin. Once the player picks somebody it is theirs."""
    return (isinstance(card.doer, ByParty) and economy.cards.get(card.id, UNTOUCHED).next_party == ()
            and any(isinstance(entry, QueuedTap) and entry.answered and entry.card == card.id for entry in economy.orders.queue))


def own_trip(card: Card, facts: Facts) -> bool:
    """It takes the player alone away and has a price, so only their own press sends it, and Next gathers for it until then (SC81)."""
    doer = card.doer
    return isinstance(doer, ByParty) and not card.at_share and {*doer.come, *doer.if_empty} == {PLAYER} and any(price(card, facts).values())


def goes_on(card: Card) -> bool:
    """It has no last time: a line of the mix, or a card that is done as often as there are hours for it."""
    return card.standing is not None or card.stages is None


def needs_met(state: CardState, card: Card, facts: Facts) -> bool:
    """What the next stage `needs` holds (EN37)."""
    return facts.holds(card.needs.get(state.stage + 1, ALWAYS))


def price(card: Card, facts: Facts) -> Mapping[StoreId, Fraction]:
    """What the next stage takes from the stores."""
    return {store: n for store, n in (first(card.inputs, facts.holds) or {}).items() if store != OWN_DAYS}


def own_days(card: Card, facts: Facts) -> Fraction:
    return (first(card.inputs, facts.holds) or {}).get(OWN_DAYS, Fraction(0))


def passes_in(card: Card, facts: Facts) -> int:
    """Seconds of a stage that passes by itself."""
    return int((card.work(facts.holds) or 0) * 3_600)


def players_start(card: Card) -> bool:
    """A job with stages that anyone may do, or any of whose stages takes something from the stores. Only the player starts one, whoever
    does it, and once for all its stages (SC81)."""
    if card.stages is None or not isinstance(card.doer, ByCrew) or card.passes or card.at_dawn or card.stretch == OPENING:
        return False
    return card.doer.crew is None or any(n for case in card.inputs for store, n in case.value.items() if store != OWN_DAYS)


def of_every_day(card: Card) -> bool:
    """One in the town with no last time that is anybody's or the player's by name, has no setting, and pays nothing per time or per thing."""
    if card.place != TOWN or not goes_on(card) or card.on_tasks or card.hours_out is not None or not isinstance(card.doer, ByCrew):
        return False
    return card.doer.crew in (None, PersonTarget(PLAYER)) and not card.settings and not any(e.per in (Per.ONCE, Per.EACH) for e, _ in card.pays)


def runs_by_tap(card: Card) -> bool:
    """An everyday job of a later stretch, a line of the mix or not, whose one round a tap gives all of the player's hands (854). The
    opening's own go by their records."""
    if card.stretch == OPENING or not of_every_day(card):
        return False
    return not card.standing.by_itself and bool(card.standing.makes or card.standing.meets) if card.standing else any(case.value for case in card.work_hh)


def takes_to_begin(card: Card) -> bool:
    """An everyday job that is no line and takes something as its round starts. The player's tap begins it, or a share that somebody has
    on it (857 b)."""
    return card.standing is None and any(case.value for case in card.inputs) and runs_by_tap(card)


def taps(card: Card, facts: Facts) -> bool:
    """A job whose start is the player's (SC81), a card with stages that the player does, and one whose outcome a crew brings, wait to be sent
    (ruling 339). A party's own is whoever picks it."""
    if card.passes or card.again is Again.TAP:
        return card.again is Again.TAP
    mine = card.stages is not None and isinstance(card.doer, ByCrew) and card.doer.crew == PersonTarget(PLAYER)
    rolls = bool(card.outcomes) and isinstance(card.doer, ByCrew) and not card.at_once
    return not card.at_dawn and (players_start(card) or mine or rolls or bool(own_days(card, facts)))


def takes_hands(card: Card, facts: Facts) -> bool:
    """A tap of it has all of the player's hands until its bar is full: a job that is the player's by name, or anybody's with work in it."""
    if runs_by_tap(card):
        return card.standing is None
    if not taps(card, facts) or not isinstance(card.doer, ByCrew) or card.passes or own_days(card, facts):
        return False
    return card.doer.crew == PersonTarget(PLAYER) or card.doer.crew is None and bool(first(card.work_hh, facts.holds))


def only_takes(card: Card, facts: Facts) -> bool:
    """The player's to start, it takes something from the stores and has no work of its own. Next starts it beside whatever has the hands (1101)."""
    return (card.stretch != OPENING and isinstance(card.doer, ByCrew) and card.standing is None and taps(card, facts) and not takes_hands(card, facts)
            and not any(case.value for case in card.work_hh) and not own_days(card, facts) and any(n for case in card.inputs for n in case.value.values()))


def counts_taps(card: Card, facts: Facts) -> bool:
    """A tap of it takes the player's hands or their whole day, and is an entry of Next. A line is one too, as a run."""
    return isinstance(card.doer, ByCrew) and card.standing is None and (takes_hands(card, facts) or taps(card, facts) and bool(own_days(card, facts)))


def started_once(card: Card) -> bool:
    """One start is for all its stages (SC81), so `tapped` says that it is started, and `Day.tap` alone that it has the hands."""
    return card.stretch != OPENING and card.stages is not None and card.again is not Again.TAP


def unlisted(card: Card) -> bool:
    """It passes by itself and waits for no tap, so there is nothing in it for the player to see or do."""
    return card.passes and card.again is not Again.TAP


def by_level(card: Card) -> bool:
    """It passes by itself, and teaches the player a skill whose level makes it faster, so its end isn't known as it starts."""
    return card.passes and any(case.value for case in card.skill)


def goes(card: Card) -> bool:
    """False for a card with no end that asks no work, no price and no time away. It is only there to be read and set, whoever it is of: a
    party on it would be back as it left, and go again at that instant. One that waits for light comes once a morning."""
    asks = any(case.value for case in card.inputs) or any(case.value for case in card.work_hh) or card.hours_out is not None
    return card.standing is None and (card.stages is not None or asks or card.at_dawn)


def only_read(card: Card) -> bool:
    """Neither a job nor a line of the mix. Nobody is sent on it or taken off it."""
    return card.standing is None and not goes(card)


def held_word(catalogue: Catalogue, facts: Facts, card: CardId) -> str | None:
    """The word of a flag that holds the card back now (`waits`). None: none does."""
    return next((s.waits_word for s in catalogue.flags_that_hold if card in s.waits and facts.value((Fact.STATE, s.id))), None)


def had_them(made: Catalogue, facts: Facts, card: Card) -> bool:
    """A job that outlives its stretch has had what it needed of it, once the next is open: the hand-over forgets that stretch's jobs."""
    if card.id not in made.heirs:
        return False
    after = next(n for n, s in enumerate(made.stretches, 1) if s.id == card.stretch)
    return bool(facts.value((Fact.OPENED, made.stretches[after].id)))
