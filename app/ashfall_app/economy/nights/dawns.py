"""What a dawn can bring."""
from enum import Enum


class Dawn(Enum):
    """What falls due with a dawn, besides the night itself. A dawn can be several."""

    VISITED = "visited"
    """The player looked in the day before, so dangers may roll."""
    SEEN_WEEK = "seen_week"
    """The player has looked in within the last seven days, so a raid may fall due (EN69)."""
    FIRST_DAYS = "first_days"
    """It ends one of the days up to the season's tenth, which are one paid period (EN140). Every later one is a week."""
    TURN = "turn"
    """After the ending. Before it a season turns on a visit: SeasonTurned."""
    TENTH_DAY = "tenth_day"
    WEEK = "week"
    """Seven days after the season's tenth day, or after another of these. Neither comes for a week nobody looked in."""
