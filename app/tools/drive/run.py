"""A play from a new game or a kept save to where it stops, and the replay of its log. The log is `log.jsonl` in the play's folder,
with `end-<stretch>.save` for each stretch that ended, `last.save` where it stopped and `start.save` where it began from one."""
import json
import time
import traceback
from dataclasses import dataclass
from pathlib import Path

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.game.calendar import DAWN_HOUR
from ashfall_app.game.save import Save, encode

from .policy import Policy
from .town import Line, Town, digest
from .visit import Visit

HOUR, DAY = 3_600, 86_400


@dataclass(frozen=True)
class Limits:
    until: str | None = None
    """The stretch whose end stops the play."""
    visits: int = 1_000
    actions: int = 1_000_000
    seconds: float = float("inf")


def next_visit(save: Save, hours: tuple[int, ...], after: int) -> int:
    """The first of the visit hours after `after`, on the town's clock."""
    base = save.calendar.first_dawn - DAWN_HOUR * HOUR
    day = (after - base) // DAY
    return next(at for d in (day, day + 1) for h in sorted(hours) if (at := base + d * DAY + h * HOUR) > after)


def marks(town: Town) -> set[object]:
    """What counts as going on: a card, a goal, a count, a stage, a beat, a question, an end."""
    view, story = town.view(), town.save.story
    return {("goal", view.goal), ("counts", view.goal_counts), *(("card", x.card, x.stage if x.stages else 0) for x in view.cards),
            *(("question", q.question) for q in view.questions), *(("seen", i) for i in story.seen),
            *(("answered", i) for i in story.answered), *(("opened", i) for i in story.opened), *(("ended", i) for i in story.ended)}


def play(catalogue: Catalogue, policy: Policy, out: Path, limits: Limits, start: Path | None = None) -> str:
    """Returns why it stopped."""
    out.mkdir(parents=True, exist_ok=True)
    with (out / "log.jsonl").open("w") as log:
        def write(line: Line) -> None:
            log.write(json.dumps(line, separators=(",", ":")) + "\n")
            log.flush()

        town = Town(catalogue, write)
        try:
            if start is None:
                town.begin(policy.game_seed, policy.second_of_day)
            else:
                text = start.read_text()
                (out / "start.save").write_text(text)
                town.load(text)
            why = _visits(town, policy, out, limits, start is None)
            (out / "last.save").write_text(encode(town.save))
            return why
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            (out / "error.save").write_text(encode(town.save))
            return f"exception after line {town.n}: {out / 'error.txt'}"


def _visits(town: Town, policy: Policy, out: Path, limits: Limits, fresh: bool) -> str:
    began, still, got = time.monotonic(), 0, set[object]()
    ended = set(map(str, town.save.story.ended))
    for visit in range(limits.visits):
        if limits.until in ended:
            return f"reached {limits.until}"
        if town.n >= limits.actions:
            return "action limit"
        if time.monotonic() - began >= limits.seconds:
            return "time limit"
        at = 0 if fresh and visit == 0 else next_visit(town.save, policy.visit_hours, town.save.economy.time)
        Visit(town, policy, at, next_visit(town.save, policy.visit_hours, at)).play()
        now_ended = set(map(str, town.save.story.ended))
        for stretch in sorted(now_ended - ended):
            (out / f"end-{stretch}.save").write_text(encode(town.save))
            print(f"event=drive.stretch stretch={stretch} visit={visit} line={town.n} hash={digest(town.save)}", flush=True)
        ended = now_ended
        here = marks(town)
        still = 0 if here - got else still + 1
        got |= here
        if still >= policy.stuck_after:
            return f"stuck: nothing new in {still} visits"
    return f"reached {limits.until}" if limits.until in ended else "visit limit"


def replay(catalogue: Catalogue, out: Path) -> str | None:
    """Makes each request of the log again. Returns the first line that comes out different, None if all are the same."""
    logged = [json.loads(x) for x in (out / "log.jsonl").read_text().splitlines()]
    made: list[Line] = []
    town = Town(catalogue, made.append)
    for number, line in enumerate(logged, 1):
        try:
            if line["do"] == "load":
                town.load((out / "start.save").read_text())
            else:
                town.again(line)
        except Exception as e:
            return f"line {number}: {type(e).__name__} logged={line.get('hash')}"
        if made[-1] != line:
            differs = sorted(k for k in {*line, *made[-1]} if line.get(k) != made[-1].get(k))
            return f"line {number}: {','.join(differs)} differs; hash logged={line.get('hash')} replayed={made[-1]['hash']}"
    return None
