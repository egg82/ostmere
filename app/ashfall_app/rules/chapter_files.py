"""The content files the loader reads, in order (schema.load_opening): the opening, each chapter after it, and the chapters
still in writing. Paths only; schema.py re-exports every name."""
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
OPENING = HERE / "opening.toml"
ORDER = HERE / "days" / "order.toml"
"""The day chapters' order, as data: a new day is a line there and a file, and no Python changes (tests/weektwo/keys.py
keys each chapter's saved end by the days up to it, so an edit here would re-key every chapter)."""
DAYS = tuple(HERE / "days" / f"{name}.toml" for name in tomllib.loads(ORDER.read_text())["days"])
"""The day chapters after the opening, in story order: a new day goes on the end of ORDER."""


def day(name: str) -> Path:
    """The day chapter at `name` under days/ (no suffix), which DAYS must list."""
    found = HERE / "days" / f"{name}.toml"
    if found not in DAYS:
        raise KeyError(f"days/order.toml lists no {name}")
    return found


DAY_ONE = day("week_one/day_one")
DAY_TWO = day("week_one/day_two")
DAY_THREE = day("week_one/day_three")
DAY_FOUR = day("week_one/day_four")
DAY_FIVE = day("week_one/day_five")
B7 = day("week_one/b7")
DAY_SIX = day("week_one/day_six")
DAY_EIGHT = day("week_two/day_eight")
DAY_NINE = day("week_two/day_nine")
DAY_ELEVEN = day("week_two/day_eleven")
DAY_TWELVE = day("week_two/day_twelve")
DAY_FIFTEEN = day("week_three/day_fifteen")
DAY_SIXTEEN = day("week_three/day_sixteen")
DAY_EIGHTEEN = day("week_three/day_eighteen")
DAY_NINETEEN = day("week_three/day_nineteen")
DAY_TWENTY_TWO = day("week_four/day_twenty_two")
DAY_TWENTY_THREE = day("week_four/day_twenty_three")
DAY_TWENTY_FIVE = day("week_four/day_twenty_five")
DAY_TWENTY_SEVEN = day("week_four/day_twenty_seven")
DAY_TWENTY_NINE = day("week_five/day_twenty_nine")
DAY_THIRTY = day("week_five/day_thirty")
DAY_THIRTY_ONE = day("week_five/day_thirty_one")
DAY_THIRTY_THREE = day("week_five/day_thirty_three")
DAY_THIRTY_SIX = day("week_six/day_thirty_six")
DAY_THIRTY_SEVEN = day("week_six/day_thirty_seven")
DAY_THIRTY_EIGHT = day("week_six/day_thirty_eight")
DAY_THIRTY_NINE = day("week_six/day_thirty_nine")
DAY_FORTY_THREE = day("week_seven/day_forty_three")
DAY_FORTY_FOUR = day("week_seven/day_forty_four")
"""The days named before ORDER held the list; a later day is read with `day`, so adding one leaves this file alone."""
PRESTIGE = HERE / "prestige.toml"
PHASE_PAYS = HERE / "phase_pays.toml"
CLOSING = (PRESTIGE, PHASE_PAYS)
"""Prestige and its phase pays come after every day, since the phase pays expand over every skill row the days before
them wrote."""
CHAPTERS = (*DAYS, *CLOSING)
"""The chapters after the opening, merged on in this order (Chapter): what ships."""
IN_WRITING: tuple[Path, ...] = ()
"""Chapters whose structure is in but whose lines are not, merged after CHAPTERS only by tests; each moves into
CHAPTERS once no text of it is UNWRITTEN (tests/rules/content/loading/test_day_two.py) and its pacing holds."""
UNWRITTEN = "[day two: line to write]"
"""The text of a key whose line is still to write; no shipping release holds it."""
