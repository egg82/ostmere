"""The list of people (SC72, ruling 522): whoever is met and in town or at a place with a page (SC32), the player left out."""
from collections.abc import Container, Mapping

from ....design.cards import ByParty
from ....design.catalogue import Catalogue
from ....design.ids import PLAYER, PersonId, PlaceId, StateId
from ....design.sides import TOWN as TOWN_PICTURES, words
from ....economy.cardlife.hurts import in_bed
from ....economy.cardlife.own_jobs import firsts
from ....economy.cardlife.parties import busy_with
from ....economy.cardlife.theirs import theirs
from ....economy.cards import Wait, waits
from ....economy.hands.bar import day_off, stands_idle
from ....economy.hands.people import crews_by, folk_of, hands_now, one_named
from ....economy.placing.on_crew import in_town
from ....engine.core.ids import CardId
from ...actions import Refusal, Why
from ...drawn import Light, PersonView
from ...town import town_light
from ...town.figures import Stand, face_of, standing, whereabouts
from ...town.now import now_of
from ...work import Named
from ..desk import TOWN, Desk
from ..kept import kept_words
from ..names import card_name
from ..places import opened_pages
from ..names import claim_word
from ..said import called
from ..placing.groups import Places, group_of


def townsfolk(d: Desk) -> tuple[PersonView, ...]:
    """`doing` is the whole sentence. It names a card only where that card is on screen: of those they have hands on, the job that names them
    alone, else the newest, and `card` is that one, or else the job they are out on. `crew` is one with a word of its own and more than one named person, so that the
    list has a row to put them under."""
    hands = now_of(d.catalogue, d.save.story, d.at).running
    shown = [card.id for card in reversed(d.cards)]
    template = d.words.own.get("state:doing", "")
    crews, sole = crews_by(d.at.town), one_named(d.at.town)
    claiming, folk = _claiming(d), folk_of(d.at.town)
    places = Places(d, folk)
    out = list[PersonView]()
    where = _where(d)
    short = _short(d, d.met & where.keys() - {PLAYER})
    for who, place in where.items():
        if who == PLAYER or who not in d.met:
            continue
        on = [c for c in shown if c in hands.get(who, ())]
        at = next(iter((*firsts(d.at.town, who, tuple(c for c in folk.own(who) if c in on)), *on)), None)
        job = card_name(d, at) if at else ""
        kept, out_on = _kept(d, who), busy_with(d.at.town.economy, d.catalogue, who)
        off = who in day_off(d.at.town)
        if off:
            job = d.words.own.get("state:off_short", "")
        elif not job and kept is None:
            busy = hands.get(who) or who in claiming or out_on
            job = claiming.get(who) or d.words.own.get("state:at_work" if busy else "state:idle", "")
        doing = template.replace("{person}", called(d, who, d.facts)).replace("{job}", job) if job else ""
        crew = crews.get(who)
        if who in in_bed(d.at.town) and not out_on:
            kept = None   # `down` says that they are hurt, and for how long
        row = crew if f"crew:{crew}" in d.words.own and crew not in sole else None
        out.append(PersonView(who, face_of(who, d.words.looks.get(who, ()), d.words.drawn, d.facts), row, place, doing or None, kept,
                              at or (out_on if out_on in shown else None), stands_idle(d.at.town, d.at.workers, d.at.table, who), short.get(who, ()),
                              group_of(d.at.town, folk, who), places.of(who), places.why(who), job or None, places.bent(who), off))
    return tuple(out)


def _short(d: Desk, listed: Container[PersonId]) -> Mapping[PersonId, tuple[CardId, ...]]:
    """The jobs of others that go by themselves and are short of a store (934), in the sheets' order, each on the first listed of
    those it sends by itself. One that waits for a tap is on Town's list of jobs instead (SC72)."""
    others, out = theirs(d.at.town), dict[PersonId, tuple[CardId, ...]]()
    for card in d.cards:
        if card.id not in others or not isinstance(card.doer, ByParty):
            continue
        why = waits(d.at.town, card)
        who = next((p for p in card.doer.if_empty if p in listed), None)
        if who and Wait.PILE in why and Wait.TAP not in why:
            out[who] = (*out.get(who, ()), card.id)
    return out


def _claiming(d: Desk) -> Mapping[PersonId, str]:
    """Who is on a claim, with the word of the first of theirs that has one (702), or nothing."""
    out = dict[PersonId, str]()
    for worker in hands_now(d.at.town):
        if worker.claims:
            said = next((w for part in worker.claims if (w := claim_word(d, part.source))), "")
            out |= {who: said for who, _ in worker.people}
    return out


def _where(d: Desk) -> Mapping[PersonId, PlaceId]:
    """Where each is: those in town, at the place of the job they work by the hour or else in town, and then those a record draws
    at another place that has opened. A party that takes time and not hands is on the way, and at neither end."""
    economy, catalogue = d.at.town.economy, d.catalogue
    pages = opened_pages(d)
    out = dict[PersonId, PlaceId]()
    for who in in_town(d.at.town):
        job = busy_with(economy, catalogue, who)
        place = catalogue.cards[job].place if job else TOWN
        out[who] = place if place in pages else TOWN
    for who, place in _drawn_at(d, catalogue, pages).items():
        if who not in out and busy_with(economy, catalogue, who) is None:
            out[who] = place
    return out


def _drawn_at(d: Desk, catalogue: Catalogue, pages: Container[PlaceId]) -> Mapping[PersonId, PlaceId]:
    """Whose record puts them, at this hour, at a spot in a picture of one of `pages`, outside the town."""
    by_picture = {case.value: PlaceId(s.id) for s in d.words.pages if PlaceId(s.id) in pages for case in words(s.fields.get("picture"))}
    records = {kind: [s for s in catalogue.screens if s.kind == kind] for kind in ("people", "spots", "poses")}
    light = town_light(catalogue, d.facts, d.save.calendar, d.save.economy.time)
    stand = standing(whereabouts(catalogue), d.facts, "night" if light is Light.NIGHT else "day", records["people"], records["spots"],
                     records["poses"], {})
    pictures = {s.id: s.fields["picture"] for s in records["spots"]}
    return {who: by_picture[picture] for who, got in stand.items() if isinstance(got, Stand) and not got.beside
            and (picture := str(pictures[got.spot])) not in TOWN_PICTURES and picture in by_picture}


def _kept(d: Desk, who: PersonId) -> str | None:
    """Why no card can take them now, in the party board's words. A card that keeps them is never in their sentence: no hands are on it."""
    job = busy_with(d.at.town.economy, d.catalogue, who)
    if job is not None:
        why, by = Why.BUSY, job
    elif who in in_bed(d.at.town):
        why, by = Why.HURT, StateId(Why.HURT.value)
    else:
        return None
    return kept_words(d, (Refusal(why, people=((who, by),)),)).get((Named.KEEPS, by))
