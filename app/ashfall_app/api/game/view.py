"""Everything on screen."""
from .around import BillCard, Camp, Coming, Felt, Goal, NeedBar, Opened, Road, Screen, Season, Skill, Store
from .base import At, Id, Wire, Words
from .day.days import Day, DayBar, Mix, OrderRows, PartyChoice, RuleNeed
from .next.rows import QueueRow
from .picture import Down, MapSheet, Person, Picture, Place, Press, Sound
from .words import BookMarks, End, Ended, HomeLine, Line, Note, Scene, TalkLine
from .questions import Changeable, Question
from .work import Card


class Word(Wire):
    """One of the page's own words that this view needs, by its id in the sheets. A heading is `heading/<id>`, since
    other words share its id, and the plural of an item is `many/<id>`. The one text that can hold a blank in braces: the
    page fills it from what is beside it in the view."""

    word: Id
    text: Words


class View(Wire):
    """What is on screen now and nothing more. The page draws from this alone and keeps nothing that the next one leaves out."""

    at: At
    actions: int
    """The count that the next action is made against."""
    town: Words
    """The town's name as the story has it by now."""
    goal: Goal | None
    """Null: none holds."""
    season: Season | None
    """Null until the game shows it."""
    home: list[HomeLine]
    """The coming-home scene, played before `scene`, the lines of each part together and the parts in the order of `home_part`. Empty:
    there is none."""
    scene: Scene | None
    end: End | None
    ended: list[Ended]
    top_line: Line | None
    """The last scene's last line, while it came after every job's words. The opening's work page shows it in their place."""
    stood: list[Line]
    """The newest lines that have been in the strip (SC77), oldest first."""
    talk: list[TalkLine]
    """Two at most and a nag or a raid line, all drawn alike and never in front of a scene or a question."""
    notes: list[Note]
    questions: list[Question]
    """Every open one, oldest first."""
    changeable: list[Changeable]
    cards: list[Card]
    others_jobs: list[Id]
    """Those of `cards` that are jobs of others waiting for the player, for the top of Town, in their order (SC72)."""
    stores: list[Store]
    skills: list[Skill]
    bar: DayBar
    days: list[Day]
    """The player's first."""
    mixes: list[Mix]
    spare_mixes: list[Id]
    """Nothing in them and nothing names them: the page drops each once it is neither open nor in draft (803)."""
    queued: list[QueueRow]
    """The player's queue in its order. An entry that names what isn't on screen is left out."""
    queued_on: int | None
    """The place in `queued` of the entry that the hands are on. Null: on none."""
    queued_can: bool
    """An entry of the queue can start now, so Next has a turn coming."""
    queued_next: Words | None
    """The name of what an answer put in Next that has a step before the rules' next round, while something else has the hands. Null: none has."""
    queued_before: Words | None = None
    """The name of the entry of Next that can have the hands now, which the rules under Next wait for. Null: none can, or no rule is under it."""
    orders: list[OrderRows]
    party_order: PartyChoice | None
    bill: BillCard | None
    roads: list[Road]
    camp: Camp | None
    """Null: nothing of the camp is shown yet."""
    coming: Coming | None
    """The countdown to the next new thing. Null: there is no line."""
    felt: list[Felt]
    """The player's own needs, in the order to draw them. Empty: none is on."""
    rule_needs: list[RuleNeed]
    """The needs that a rule can wait on. Empty once the needs are gone."""
    needs: list[NeedBar]
    """What places need, for the Rim screen."""
    picture: Picture | None
    """The town. Null: there is no drawing of it."""
    people: list[Person]
    down: list[Down]
    """Those off their feet now, the player with them."""
    places: list[Place]
    map: list[MapSheet]
    rim_top: list[Words]
    """The Rim screen's own words, over its bars (SC36). They aren't also sent as notes."""
    rim_under: list[Words]
    """And under them."""
    book: BookMarks
    sounds: list[Sound]
    presses: list[Press]
    """The sounds of the page's own buttons (SC87), each once. A card's `press` names one."""
    screens: list[Screen]
    opened: Opened | None
    """Null: the opening is over, and all of it is open."""
    away_on: Id | None
    """The job the player is out on, which the top of Tasks says (SC86). Null: they are in town."""
    stop_lesson: Id | None
    """The mix that has stopped, while the page says what to do with one, as nobody has dealt with one yet (SC43)."""
    own_words: list[Word]
    """Empty where the request names this build in X-Ashfall-Words: the page holds them already."""
