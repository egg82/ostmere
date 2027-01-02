"""Every field of every record is carried by a type or dropped for a reason. A field on neither list fails the compile."""
from collections.abc import Iterator
from functools import cache
from typing import Any

from .source import Json, Row, is_list, is_record

NOTE = "words for people"
FROM = "where the design took it from"
CASES = "when"
LEAVES = frozenset({str, int, float, bool, type(None)})
"""Values with no field inside."""
CARRIED = {
    "stretch": "id opens ends closes[].when closes[].offers closes[].cards closes[].talk drops_waiting second_day light[].when light[].light",
    "states": "id kind values start rule[].when rule[].value fixed odd hushes nightly.when nightly.stones on_board mark_of goes_out[].when goes_out[].rates ash.* waits waits_word",
    "thresholds": "state measures of set level ends",
    "needs": "need fill.rate fill.card fill.amount fill.times[].when fill.times[].by slows.state slows.when slows.hands "
             "told.state told.opens told.tone told.rate",
    "town-needs": "id on[].when on[].out on[].of on[].empty on[].worked on[].slows met_by",
    "opens": "id kind when",
    "carried": "keeps id to amount back leaves until values.* stands",
    "beats": "id late when lands light who place backdrop backdrop[].when backdrop[].picture sets.* gives[].when gives[].what gives[].each gives[].amount "
             "takes[].when takes[].what takes[].each takes[].amount takes[].leaves takes[].part.of takes[].part.share says repeats at_once light_only waits_for leaves_out[].person leaves_out[].when "
             "reopens[].when reopens[].card clears[].when clears[].scene clears[].states bill_from seats heard stands.*",
    "offers": "id late when who place told holds pick again answers[].* change.until change.on.* change.answers[].* left.sets.* left.soon "
              "left.cost.* left.cost[].when left.cost[].cost.* left.gives[].when left.gives[].what left.gives[].each left.gives[].amount",
    "answer": "id card when counts sets.* cost.* cost[].when cost[].cost.* grey grey[].when grey[].line gives[].when "
              "gives[].what gives[].each gives[].amount claimed_by queues",
    "play": "id late when kind stages place inputs.* inputs[].when inputs[].inputs.* work_hh work_hh[].when work_hh[].work_hh skill "
            "skill[].when skill[].skill hours_out hours_out[].when hours_out[].hours needs[].stage needs[].until pays[].when "
            "pays[].stage pays[].amount pays[].acts.* brings.* marks[].when marks[].sets.* outcomes[].id outcomes[].when "
            "outcomes[].odds outcomes[].odds[].when outcomes[].odds[].odds outcomes[].sets.* outcomes[].worst outcomes[].harms odds_known setting.* setting[].* "
            "makes[].what makes[].amount takes[].what takes[].amount by_itself load thins.* says_left.when says_left.word retired_by out_of pool until again lands crosses home_between bars "
            "street heat at_once lesson crew.left passes glows practice_hh on_tasks takes_over[].when takes_over[].card who crew.kind crew.of crew.slots crew.per crew.with "
            "crew.with[].person crew.with[].when who.slots who.slots[].when who.slots[].slots who.least who.from who.if_empty "
            "who.waits who.leaves_out[].person who.leaves_out[].when who.with who.with[].person who.with[].when who.alone "
            "who.party_of who.held who.fill at_once at_share share_to share_to[].when share_to[].card "
            "spot spot[].when spot[].spot meets.need meets.gives[].lit meets.gives[].when meets.gives[].hours",
    "lines": "id late in seq who when text sets.* silent tap tap.name tap.spot struck after_scene fills.* leads leads.* mark",
    "rates": "id when but cards amount takes_over instead_of cuts cart_days sized_hh same_pace upto days as_they_leave no_cap past_floor draws hurt clears head_start in_place_of first_waits_for acts.on acts.of acts.op acts.per acts.scope acts.unit acts.for "
             "acts.in acts.every acts.person from pool after.rate after.card after.days load.rate load.worth out_as claim_as shown_as.card shown_as.person shown_as.word",
    "crews": "crew when lead members members[].person members[].when size hold works open",
    "people": "person when day.pose day.spot day.spot[].when day.spot[].spot night.pose night.spot night.spot[].when "
              "night.spot[].spot day.before.spot day.before.pose "
              "night.before.spot night.before.pose day night piece name day.with.* day.idle night.with.* night.idle guest",
    "scene": "id when until day night piece spot spot[].when spot[].spot takes_over fire_of with.* idle small_view",
    "screen": "id when hour fire_of leads leads.* lines tells.* page beside.card beside.store beside.skill beside.part plays at piece asset same_as ends keeps caption caption[].when caption[].caption on_line far_line off_line.line off_line.how",
    "presses": "on asset",
    "bill": "id price joins leaves seasons pays order unpaid unpaid.sets.* unpaid.off unpaid.on unpaid.holds unpaid.lowers back sets.* after",
    "handover": "name kind at_b4", "pages": "place name name[].when name[].name opens picture picture[].when picture[].picture "
             "reached[].when reached[].text became became[].when became[].text", "pictures": "picture name size views[].when views[].size states ash ash_over seats day_step",
    "pieces": "id kind from pack file box cut credit by[].name by[].licence parts[].pack parts[].file parts[].box parts[].cut",
    "spots": "id picture at for holds footprint.w footprint.h box door closed row day_seats rows.of rows.step shares instead[].when instead[].spot", "sums": "stretch from source as source[].when "
    "source[].source", "sum-names": "name since.state since.stage since.cards.*", "ui-words": "id kind text plural comes_by rounds unit when fills.* link_words link", "poses": "person pose state abed fit",
    "scenes": "record piece foot day_foot hall_foot layer over day day[].when day[].state morning[].when morning[].state night night[].when night[].state unlit.* lies.spot lies.at lies.past fit", "files": "piece state file frames ms flames size",
    "targets": "field phrase kind ids rates on as unit upto", "acts-vocabulary": "field value",
    "maps": "id title when shows[].when shows[].shows marks[].place marks[].when marks[].until marks[].at marks[].at[].when marks[].at[].at "
            "names[].text names[].when names[].until names[].at names[].at[].when names[].at[].at ground[].id ground[].when ground[].until "
            "ground[].at ground[].at[].when ground[].at[].at ground[].line ground[].line[].when ground[].line[].line ground[].box "
            "lamps.when lamps.line rim_from rim_dunes rim[].id rim[].when rim[].to rim[].at rim[].at[].when rim[].at[].at "
            "rim[].line rim[].line[].when rim[].line[].line",
    "effect-fields": "word rates walkers_less walkers_at_most.* stages leaves",
    "abilities": "person cant slow good when",
}
DROPPED = {
    "stretch": {"title": NOTE, "hands_per_visit": "the sheet tools' walk", "hands_source": FROM, "visits": "the sheet tools' walk",
                "limit": NOTE, "tinker": NOTE, "starts_with": NOTE},
    "states": {"about": NOTE, "read_later": "the sheet tools' check of unread states"},
    "thresholds": {"source": FROM},
    "needs": {"source": FROM},
    "town-needs": {"source": FROM},
    "opens": {"source": FROM},
    "beats": {"where": NOTE, "picture": NOTE, "serves": FROM, "takes[].source": FROM},
    "offers": {"where": NOTE, "serves": FROM},
    "play": {"source": FROM, "who_words": NOTE, "pays[].what": "`acts` says it", "pays[].from": NOTE,
             "by_tap": "not built: a job of others that waits for the player's tap"},
    "lines": {"from": FROM},
    "rates": {"what": "`acts` says it", "source": FROM, "alone": "not built: odds that count only for the player with nobody along"},
    "crews": {"source": FROM},
    "people": {"day.at": NOTE, "night.at": NOTE, "job": NOTE, "sprite": "`piece` names it"},
    "scene": {"at": "`spot` says it", "art": "`piece` names it"}, "screen": {"why": NOTE, "sound": "`piece` names it"},
    "presses": {"why": NOTE, "sound": NOTE, "piece": "the sheet tools' check of pieces"},
    "handover": {"from": FROM}, "pages": {"why": NOTE}, "pictures": {"shows": NOTE, "art": NOTE},
    "pieces": {"shows": NOTE, "how": "how the piece was made"}, "sum-names": {"means": NOTE},
    "poses": {"wants": "the drawing that would fit better, for the art tools"},
    "scenes": {"wants": "the drawing that would fit better, for the art tools"},
    "spots": {"when": NOTE, "during": NOTE},
    "maps": {"drawn": NOTE, "ground[].what": NOTE, "why": NOTE},
    "ui-words": {"where": NOTE, "serves": FROM, "from": FROM}, "targets": {"sure": "how sure the mapping was"},
    "acts-vocabulary": {"what": NOTE}, "effect-fields": {"why": NOTE},
}


def _paths(value: Any, at: str, found: dict[str, None]) -> None:
    """Every field's path in `value`, into `found` in the order first met."""
    if is_record(value):
        for key, inner in value.items():
            path = f"{at}.{key}" if at else key
            if type(inner) in LEAVES:
                found[path] = None
            else:
                _paths(inner, path, found)
        return
    listed = value if is_list(value) else []
    if any(isinstance(v, dict) for v in listed):
        for inner in listed:
            _paths(inner, f"{at}[]" if isinstance(inner, dict) else at, found)
    else:
        found[at] = None


def census(rows: dict[str, list[Row]]) -> Iterator[str]:
    for kind, listed in rows.items():
        if kind not in CARRIED:
            yield f"{kind}: no such kind of file"
            continue
        for at, r in listed:
            for path in _unknown(kind, r):
                yield f"{at}/{kind}: field {path} is neither carried nor dropped"
            change: Json = r.get("change") or {"answers": []}
            answers: list[Json] = [*r["answers"], *change["answers"]] if kind == "offers" else []
            for answer in answers:
                yield from (f"{at}/{r['id']}: answer's field {p} is neither carried nor dropped" for p in _unknown("answer", answer))


@cache
def _known(kind: str) -> frozenset[str]:
    return frozenset(CARRIED[kind].split()) | frozenset(DROPPED.get(kind, ()))


def _unknown(kind: str, record: Json) -> list[str]:
    known = _known(kind)
    found: dict[str, None] = {}
    _paths(record, "", found)
    return [p for p in found if p not in known and not p.startswith(_open(kind)) and not _empty(p, known)]


@cache
def _open(kind: str) -> tuple[str, ...]:
    """What a field's path starts with when any name under it is carried."""
    return tuple(k[:-1] for k in _known(kind) if k.endswith(".*"))


def _empty(path: str, known: frozenset[str]) -> bool:
    """A null or an empty list where the field has parts: the parts are known."""
    return any(k.startswith((f"{path}.", f"{path}[].")) for k in known)
