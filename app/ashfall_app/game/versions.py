"""The save's versions. A change to any type the save holds raises SAVE_FORMAT by one step, once the game is released."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from .. import RELEASED as RELEASED
from ..design.ids import PLAYER
from ..economy.shares import shared_over
from ..engine.core.units import QUANTITY_SCALE
from .codec import Json

@dataclass(frozen=True)
class Step:
    """From one format to the next. A field that is new, moved or changed is named in `touches`; everything else must come through
    as it was, and tests/game/test_kept_saves.py checks that on the file kept from each format."""

    change: Callable[[dict[str, Json]], dict[str, Json]]
    """Takes the whole document and gives the next one, `format` aside. It reads no catalogue and uses no type of today's code,
    because those move on and a step doesn't."""
    touches: tuple[str, ...]
    """Places, as `economy.cards.*.stage`. What is under one is covered by it."""


def _hours_in_turn(doc: dict[str, Json]) -> dict[str, Json]:
    """The hours that an answer costs take turns with the rules (1202): in a save from before, the first turn is theirs."""
    if not (isinstance(economy := doc.get("economy"), dict) and isinstance(orders := economy.get("orders"), dict) and isinstance(queue := orders.get("queue"), list)):
        return doc
    told: list[Json] = [{**e, "rule_first": False} if isinstance(e, dict) and e.get("is") == "queued_hours" else e for e in queue]
    return {**doc, "economy": {**economy, "orders": {**orders, "queue": told}}}


STEPS: Mapping[int, Step] = {1: Step(_hours_in_turn, ("economy.orders.queue",))}
"""By the format each one starts from."""

SAVE_FORMAT = 1 + len(STEPS)

ALONE = frozenset({"drying_wall"})
"""The jobs no hands go to: by themselves then, and now laid a load at a time. A mix could hold one before design's ruling 676, the game
refuses to save such a mix, and a step reads no catalogue."""
GONE = frozenset({"cut_stakes"})
"""The jobs that have left the sheets. A save from before keeps nothing of them."""


STARTED = ("n1", "n1_forage")
"""The crew that the story put on a mix before a day said who set it, and the one job of that mix. A step reads no catalogue."""


def upgraded(doc: dict[str, Json], steps: Mapping[int, Step], newest: int) -> dict[str, Json]:
    """The document in the newest format. Its `format` must be a whole number from 1 to `newest`."""
    at = doc["format"]
    assert isinstance(at, int)
    while at < newest:
        doc = steps[at].change(doc) | {"format": at + 1}
        at += 1
    return doc


def defaulted(doc: dict[str, Json]) -> dict[str, Json]:
    """A save from before a load had a worth has every load whole. A save from before the raid lines took turns counts none of them, and one from before a job was told ahead of its scene has told none so. A save from before the page kept the top of the work page (ruling 559) has neither of its two fields, and one from before the end screen (EN159) says
    nothing of it, or of the talk it hasn't shown (ruling 572a), or of when its unread scenes happened. One from before raids were news (ruling 612) doesn't say when the last came, nor that what ended was a job. One from before people had pages in the Book (SC52) doesn't say who spoke on the days it has, or what was known of anybody. One from before a rule could hold a share (SC75) doesn't say that a level a card is tapped by is an amount. One from before each mark of a rule had its own unit has two amounts, or two shares as `store_shares`. One from before a rule could wait on two things waits on its one. One from before a day said who set its mix is read by `_who_set`. One from before the player could make town mixes (SC41) has none, and no day has a mix of its own that somebody left. One from before the Book kept the order people were met in has none. One from before the working had an order in force (EN113, EN114) has none placed and no feeds paid for. One from before the player could move what a store feeds has moved none. No step: nothing is released, so the format hasn't moved. One from before there was only one rule for jobs with one place has a list of them: the one for every job is kept, and a job's own is dropped. A document of any other wrong shape is left for the codec to refuse."""
    if isinstance(story := doc.get("story"), dict):
        unsaid: dict[str, Json] = {"raid_turns": {}, "raid_waits": None, "worded": []}
        doc = {**doc, "story": unsaid | story}
    if isinstance(economy := doc.get("economy"), dict) and isinstance(raids := economy.get("raids"), dict):
        unknown: dict[str, Json] = {"last": None}
        doc = {**doc, "economy": {**economy, "raids": unknown | raids}}
    if isinstance(economy := doc.get("economy"), dict) and isinstance(orders := economy.get("orders"), dict):
        unset: dict[str, Json] = {"placed": None, "feeds_asked": 0, "feeds_paid": 0, "fed": {}}
        if isinstance(queue := orders.get("queue"), list):   # a run from before a round had a length of its own (854)
            unset["queue"] = _counted(queue, economy)
            orders = {name: value for name, value in orders.items() if name != "queue"}
        doc = {**doc, "economy": {**economy, "orders": unset | orders}}
    if isinstance(economy := doc.get("economy"), dict):
        doc = {**doc, "economy": _hours_listed(economy)}
    if isinstance(economy := doc.get("economy"), dict) and isinstance(orders := economy.get("orders"), dict) and "parties" in orders:
        doc = {**doc, "economy": {**economy, "orders": _one_party(orders)}}
    if isinstance(economy := doc.get("economy"), dict) and isinstance(mixes := economy.get("mixes"), list):
        doc = {**doc, "economy": {**economy, "mixes": [_hands_only(mix) for mix in mixes]}}
    if isinstance(economy := doc.get("economy"), dict) and isinstance(cards := economy.get("cards"), dict):
        doc = {**doc, "economy": {**economy, "cards": {card: state for card, state in cards.items() if card not in GONE}}}
    if isinstance(economy := doc.get("economy"), dict) and isinstance(days := economy.get("days"), dict):
        doc = {**doc, "economy": {**economy, "days": {who: _marks_named(_who_set(who, _left_none(day), economy.get("mixes"))) for who, day in days.items()}}}
    if isinstance(economy := doc.get("economy"), dict):
        whole: dict[str, Json] = {"worths": {}, "town_mixes": {"rows": [], "newest": 1}}
        doc = {**doc, "economy": whole | economy}
    if isinstance(economy := doc.get("economy"), dict) and isinstance(skills := economy.get("skills"), dict):
        unspent: dict[str, Json] = {"spent": False}   # from before a head start
        doc = {**doc, "economy": {**economy, "skills": {name: unspent | had if isinstance(had, dict) else had for name, had in skills.items()}}}
    doc = _lessons_counted(one_oil(one_store(doc)))
    page = doc.get("page")
    if not isinstance(page, dict):
        return doc
    page = dict(page)
    if isinstance(looked := page.get("looked"), dict):
        lacking: dict[str, Json] = {"ends": [], "known": {}, "used": []}
        page["looked"] = lacking | looked
    if isinstance(last := page.get("last"), dict) and isinstance(ended := last.get("ended"), list):
        before: dict[str, Json] = {} if "top_line" in page else {"replaced": False}
        kept: list[Json] = [before | e | {"result": _job(e.get("result"))} if isinstance(e, dict) else e for e in ended]
        page["last"] = {**last, "ended": kept}
    page = {"top_line": None} | page
    page = {"stood": [], "unkept": [], "days": [], "unseen": [], "happened": {}, "spoke": {}, "met_order": None, "had_used": False} | page
    return {**doc, "page": page}


LESSONS = "iii-7/r_letters_day"


def _lessons_counted(doc: dict[str, Json]) -> dict[str, Json]:
    """Lessons that were counted by the days since `first_dawn` alone have no tally. They keep what they showed: a dawn for that day and
    one for each since, up to twelve, or six with the book."""
    economy, story, calendar = doc.get("economy"), doc.get("story"), doc.get("calendar")
    if not (isinstance(economy, dict) and isinstance(story, dict) and isinstance(calendar, dict)):
        return doc
    tallies, seen, states = economy.get("tallies"), story.get("seen"), story.get("states")
    if not (isinstance(tallies, dict) and isinstance(seen, dict) and isinstance(states, dict)) or LESSONS in tallies or "letters_done" in states:
        return doc
    first, today = seen.get("first_dawn"), calendar.get("days")
    if not (isinstance(first, dict) and isinstance(then := first.get("dawn"), int) and isinstance(today, int)):
        return doc
    done = min(today - then + 1, 6 if states.get("o_book") == "give" else 12)
    return {**doc, "economy": {**economy, "tallies": {**tallies, LESSONS: 0}}, "story": {**story, "states": {**states, "letters_done": done}}}


def _one_party(orders: dict[str, Json]) -> dict[str, Json]:
    rows = orders["parties"]
    every = next((r for r in rows if isinstance(r, dict) and r.get("card") is None), None) if isinstance(rows, list) else None
    party: Json = None if every is None else {name: value for name, value in every.items() if name != "card"}
    return {name: value for name, value in orders.items() if name != "parties"} | {"party": party}


def _left_none(day: Json) -> Json:
    return {"own": None} | day if isinstance(day, dict) else day


def _who_set(who: str, day: Json, mixes: Json) -> Json:
    """A day from before it said who set its mix (EN81). The one crew that the story gave a mix is still on it if that mix is its start
    unchanged, whatever its name: they go on working as they did. Every other mix is one that the player made or chose."""
    if not isinstance(day, dict) or "given" in day:
        return day
    crew, card = STARTED
    start: list[Json] = [{"is": "card", "card": card, "share_bp": 10_000}]
    held = next((m for m in mixes if isinstance(m, dict) and m.get("id") == day.get("active")), None) if isinstance(mixes, list) else None
    return {**day, "given": who == crew and held is not None and str(held["id"]).startswith(f"{card}.") and held.get("parts") == start}


def _hours_listed(economy: dict[str, Json]) -> dict[str, Json]:
    """Hours that an answer cost and that are still owed have their entry at the top of Next (SC81). A save from before they had one
    gets it here: the claim of the player's with an answer's words, not yet worked off."""
    claims, orders = economy.get("claims"), economy.get("orders")
    if not isinstance(claims, list) or not isinstance(orders, dict):
        return economy
    queue = orders.get("queue")
    there = list[Json](queue) if isinstance(queue, list) else []
    had = {(e.get("source"), e.get("since")) for e in there if isinstance(e, dict) and e.get("is") == "queued_hours"}
    owed = list[Json]()
    for claim in claims:
        if isinstance(claim, dict) and claim.get("who") == PLAYER and claim.get("words") and claim.get("done_at") is None \
                and isinstance(work := claim.get("work"), dict) and (claim.get("source"), work.get("start")) not in had:
            owed.append({"is": "queued_hours", "source": claim.get("source"), "since": work.get("start"), "to": None, "rule_first": False})
    return {**economy, "orders": {**orders, "queue": [*owed, *there]}} if owed else economy


def _counted(queue: list[Json], economy: dict[str, Json]) -> list[Json]:
    """The queue from before its entries had a count of times (SC75): each is one, and a tap's `until` is dropped. The first of the card that
    has the hands is under way, or its step would count for nothing. None of its times is known to be a tap's: main kept no entry of a tap."""
    days, cards = economy.get("days"), economy.get("cards")
    day = days.get("player") if isinstance(days, dict) else None
    tap = day.get("tap") if isinstance(day, dict) else None
    state = cards.get(tap) if isinstance(cards, dict) and isinstance(tap, str) else None
    stage, out = state.get("stage") if isinstance(state, dict) else None, list[Json]()
    for entry in queue:
        if isinstance(entry, dict) and "done" in entry:
            entry = {"of": 0, "times": 1, "before_rules": False, "rule_first": False, **entry}
        elif isinstance(entry, dict) and "until" in entry and "card" in entry:
            on = stage if entry["card"] == tap else None
            stage = None if on is not None else stage
            entry = {"times": 1, "began": on, "answered": False, "before_rules": False, "rule_first": False} | {name: value for name, value in entry.items() if name != "until"}
        out.append({"taps": 0, **entry} if isinstance(entry, dict) and "card" in entry else entry)
    return out


def one_store(doc: dict[str, Json]) -> dict[str, Json]:
    """A save that kept its ward-stones as a state beside the store (EN162): they go into the store, with the deep stacks' own, less
    those under lamps. Its lenses and silver follow by `deep:stored` (economy/nights/bound.py). A stripped stack is in already."""
    story, economy = doc.get("story"), doc.get("economy")
    if not (isinstance(story, dict) and isinstance(economy, dict)):
        return doc
    states, tallies, cards = story.get("states"), economy.get("tallies"), economy.get("cards")
    if not (isinstance(states, dict) and isinstance(tallies, dict) and isinstance(cards, dict)):
        return doc
    strip, loads = cards.get("deep_strip"), states.get("deep_loads", 0)
    stripped = isinstance(strip, dict) and bool(strip.get("stage"))
    deep = 0 if stripped or "deep:stored" in tallies or not isinstance(loads, int) else min(loads, 6)
    lifts, spent = states.get("ward_stones", 0), tallies.get("lodge:stones_spent", 0)
    if not (deep or "ward_stones" in states or "lodge:stones_spent" in tallies):
        return doc
    assert isinstance(lifts, int) and isinstance(spent, int)
    stores, time = economy.get("stores"), economy.get("time")
    assert isinstance(stores, dict)
    there = stores.get("ward_stones")
    had = there.get("start_value") if isinstance(there, dict) else 0
    assert isinstance(had, int)
    kept: dict[str, Json] = {name: n for name, n in tallies.items() if name not in ("lodge:stones_spent", "lodge:uncounted")}
    if deep:
        kept["deep:stored"] = deep
    amount = max(0, had + (lifts + deep - spent) * QUANTITY_SCALE)
    one: dict[str, Json] = {"start": time, "start_value": amount, "rate": 0, "limit": None}
    into: dict[str, Json] = {**stores, "ward_stones": one}
    held: dict[str, Json] = {name: v for name, v in states.items() if name != "ward_stones"}
    moved: dict[str, Json] = {**economy, "stores": into, "tallies": kept}
    return {**doc, "story": {**story, "states": held}, "economy": moved}


def one_oil(doc: dict[str, Json]) -> dict[str, Json]:
    """A save from when the sheets had two oils (836): what it holds of `oil`, in the store and in a card, is `eel_oil`."""
    if not (isinstance(economy := doc.get("economy"), dict) and isinstance(stores := economy.get("stores"), dict)
            and isinstance(cards := economy.get("cards"), dict)):
        return doc
    if isinstance(old := stores.get("oil"), dict):
        new = stores.get("eel_oil")
        kept = {name: segment for name, segment in stores.items() if name != "oil"}
        kept["eel_oil"] = {**new, "start_value": _count_of(new) + _count_of(old)} if isinstance(new, dict) else old
        economy = {**economy, "stores": kept}
    return {**doc, "economy": {**economy, "cards": {card: _oil_held(state) for card, state in cards.items()}}}


def _oil_held(card: Json) -> Json:
    if not isinstance(card, dict):
        return card
    out = dict(card)
    for key in ("pile", "paid"):
        if isinstance(had := card.get(key), dict) and isinstance(n := had.get("oil"), int):
            there = had.get("eel_oil", 0)
            assert isinstance(there, int)
            out[key] = {name: v for name, v in had.items() if name != "oil"} | {"eel_oil": there + n}
    return out


def _count_of(segment: dict[str, Json]) -> int:
    n = segment["start_value"]
    assert isinstance(n, int)
    return n


def _hands_only(mix: Json) -> Json:
    """The mix without the jobs no hands go to, and those that are gone: their share goes to the rest of it in proportion, or to idle where nothing is left."""
    if not isinstance(mix, dict) or not isinstance(parts := mix.get("parts"), list):
        return mix
    rest = [p for p in parts if isinstance(p, dict) and p.get("card") not in ALONE | GONE]
    if len(rest) == len(parts):
        return mix
    given = shared_over([_share(p) for p in rest], sum(_share(p) for p in parts if isinstance(p, dict)))
    return {**mix, "parts": [{**p, "share_bp": share} for p, share in zip(rest, given, strict=True)]}


def _share(part: dict[str, Json]) -> int:
    share = part.get("share_bp")
    return share if isinstance(share, int) else 0


def _marks_named(day: Json) -> Json:
    if not isinstance(day, dict) or not isinstance(rules := day.get("rules"), list):
        return day
    single: dict[str, Json] = {"and_when": None}
    unlatched: dict[str, Json] = {"and_on": [], "step": None, "slower": 0}   # `step`: from before a tap was one step of a build (898). `slower`: before the town had needs
    return {**unlatched, **day, "rules": [single | marked if isinstance(marked := _marked(rule), dict) else marked for rule in rules]}


def _marked(rule: Json) -> Json:
    if not isinstance(rule, dict) or not isinstance(when := rule.get("when"), dict):
        return rule
    if rule.get("is") == "tap_rule":
        unsaid: dict[str, Json] = {"is": "store"}
        when = unsaid | when
    for kind, keys, mark, held in (("store", ("level", "until"), "amount", "units"), ("store_shares", ("share_bp", "until_bp"), "share", "share_bp")):
        if when.get("is") == kind and all(key in when for key in keys):
            marks: dict[str, Json] = {name: {"is": mark, held: when[key]} for name, key in zip(("at", "until"), keys, strict=True)}
            kept = {name: value for name, value in when.items() if name not in keys}
            return {**rule, "when": kept | {"is": "store"} | marks}
    return {**rule, "when": when}


def _job(result: Json) -> Json:
    job: dict[str, Json] = {"is": "result"}
    return job | result if isinstance(result, dict) else result
