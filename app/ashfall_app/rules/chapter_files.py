"""The content files the loader reads, in order (schema.load_opening): the opening, each chapter after it, and the chapters
still in writing. Paths only; schema.py re-exports every name."""
from pathlib import Path

OPENING = Path(__file__).resolve().parent / "opening.toml"
DAY_ONE = Path(__file__).resolve().parent / "days" / "week_one" / "day_one.toml"
DAY_TWO = Path(__file__).resolve().parent / "days" / "week_one" / "day_two.toml"
DAY_THREE = Path(__file__).resolve().parent / "days" / "week_one" / "day_three.toml"
DAY_FOUR = Path(__file__).resolve().parent / "days" / "week_one" / "day_four.toml"
DAY_FIVE = Path(__file__).resolve().parent / "days" / "week_one" / "day_five.toml"
B7 = Path(__file__).resolve().parent / "days" / "week_one" / "b7.toml"
DAY_SIX = Path(__file__).resolve().parent / "days" / "week_one" / "day_six.toml"
DAY_EIGHT = Path(__file__).resolve().parent / "days" / "week_two" / "day_eight.toml"
DAY_NINE = Path(__file__).resolve().parent / "days" / "week_two" / "day_nine.toml"
DAY_ELEVEN = Path(__file__).resolve().parent / "days" / "week_two" / "day_eleven.toml"
DAY_TWELVE = Path(__file__).resolve().parent / "days" / "week_two" / "day_twelve.toml"
DAY_FIFTEEN = Path(__file__).resolve().parent / "days" / "week_three" / "day_fifteen.toml"
DAY_SIXTEEN = Path(__file__).resolve().parent / "days" / "week_three" / "day_sixteen.toml"
DAY_EIGHTEEN = Path(__file__).resolve().parent / "days" / "week_three" / "day_eighteen.toml"
DAY_NINETEEN = Path(__file__).resolve().parent / "days" / "week_three" / "day_nineteen.toml"
DAY_TWENTY_TWO = Path(__file__).resolve().parent / "days" / "week_four" / "day_twenty_two.toml"
DAY_TWENTY_THREE = Path(__file__).resolve().parent / "days" / "week_four" / "day_twenty_three.toml"
DAY_TWENTY_FIVE = Path(__file__).resolve().parent / "days" / "week_four" / "day_twenty_five.toml"
DAY_TWENTY_SEVEN = Path(__file__).resolve().parent / "days" / "week_four" / "day_twenty_seven.toml"
DAY_TWENTY_NINE = Path(__file__).resolve().parent / "days" / "week_five" / "day_twenty_nine.toml"
DAY_THIRTY = Path(__file__).resolve().parent / "days" / "week_five" / "day_thirty.toml"
DAY_THIRTY_ONE = Path(__file__).resolve().parent / "days" / "week_five" / "day_thirty_one.toml"
DAY_THIRTY_THREE = Path(__file__).resolve().parent / "days" / "week_five" / "day_thirty_three.toml"
DAY_THIRTY_SIX = Path(__file__).resolve().parent / "days" / "week_six" / "day_thirty_six.toml"
DAY_THIRTY_SEVEN = Path(__file__).resolve().parent / "days" / "week_six" / "day_thirty_seven.toml"
DAY_THIRTY_EIGHT = Path(__file__).resolve().parent / "days" / "week_six" / "day_thirty_eight.toml"
DAY_THIRTY_NINE = Path(__file__).resolve().parent / "days" / "week_six" / "day_thirty_nine.toml"
DAY_FORTY_THREE = Path(__file__).resolve().parent / "days" / "week_seven" / "day_forty_three.toml"
DAY_FORTY_FOUR = Path(__file__).resolve().parent / "days" / "week_seven" / "day_forty_four.toml"
DAY_FORTY_FIVE = Path(__file__).resolve().parent / "days" / "week_seven" / "day_forty_five.toml"
DAY_FORTY_SIX = Path(__file__).resolve().parent / "days" / "week_seven" / "day_forty_six.toml"
DAY_FIFTY = Path(__file__).resolve().parent / "days" / "week_eight" / "day_fifty.toml"
DAY_FIFTY_ONE = Path(__file__).resolve().parent / "days" / "week_eight" / "day_fifty_one.toml"
DAY_FIFTY_TWO = Path(__file__).resolve().parent / "days" / "week_eight" / "day_fifty_two.toml"
DAY_FIFTY_THREE = Path(__file__).resolve().parent / "days" / "week_eight" / "day_fifty_three.toml"
PRESTIGE = Path(__file__).resolve().parent / "prestige.toml"
PHASE_PAYS = Path(__file__).resolve().parent / "phase_pays.toml"
DAYS = (DAY_ONE, DAY_TWO, DAY_THREE, DAY_FOUR, DAY_FIVE, B7, DAY_SIX, DAY_EIGHT, DAY_NINE, DAY_ELEVEN,
            DAY_TWELVE, DAY_FIFTEEN, DAY_SIXTEEN, DAY_EIGHTEEN, DAY_NINETEEN, DAY_TWENTY_TWO,
            DAY_TWENTY_THREE, DAY_TWENTY_FIVE, DAY_TWENTY_SEVEN, DAY_TWENTY_NINE, DAY_THIRTY,
            DAY_THIRTY_ONE, DAY_THIRTY_THREE, DAY_THIRTY_SIX, DAY_THIRTY_SEVEN, DAY_THIRTY_EIGHT,
            DAY_THIRTY_NINE, DAY_FORTY_THREE, DAY_FORTY_FOUR, DAY_FORTY_FIVE,
            DAY_FORTY_SIX, DAY_FIFTY, DAY_FIFTY_ONE, DAY_FIFTY_TWO, DAY_FIFTY_THREE)
"""The day chapters after the opening, in story order: a new day goes on the end."""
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
