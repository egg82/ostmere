"""A question, its answers, and an answer that can still be changed."""
from .base import HandSeconds, Id, Price, Thing, Wire, Words
from .words import Beside, Link
from .work import Block


class Section(Wire):
    heading: Words | None
    """Null for text with no headings. Answers with headings can be read side by side, a row for each."""
    text: Words


class Starts(Wire):
    """A job that starts by itself once the answer is given. Being short of what it takes keeps no answer from being picked."""

    cost: list[Price]
    """What one stage of it takes."""
    stages_left: int | None
    """How many such stages are still to do. Null: it has no last one."""


class Answer(Wire):
    """One that can't be picked and has no reason to show isn't sent at all."""

    answer: Id
    button: Words
    sections: list[Section]
    cost: list[Price]
    cost_work: HandSeconds
    work_name: Words | None
    """What to call those hours, after their number. Null: it costs none."""
    work_one: Words | None
    """`work_name` after a number that reads 1. Null as `work_name` is, or with no word of its own."""
    blocked: Block | None
    """Null: it can be picked."""
    stands: bool
    """How things stand now, for a question that can be changed or is asked again."""
    picks_job: bool
    """It picks a job, which goes to the top of Next (SC81)."""
    hours_next: bool
    """It costs hours of the player's own, which go to the top of Next. Hours that others owe don't (SC81)."""
    starts: Starts | None
    """Null: no job that takes something from the stores starts by itself."""


class Question(Wire):
    """Nothing is paid until the player confirms an answer."""

    question: Id
    asks: list[Thing]
    """The people who ask."""
    place: Id
    paragraphs: list[Words]
    answers: list[Answer]
    told: Words | None
    """What follows from answering. Null: nothing is said of it."""
    asked_days: int
    """Days since it was asked, 0 on the day itself."""
    new: bool
    again: bool
    """It was answered once and is asked again."""
    holds: Words | None
    """What waits on it. Null: it can be left, and the page says in its own words that going past it settles it."""
    soon: bool
    """Going past it settles it at once, not a day later. False where `holds` or `again` is given: those are never settled so."""
    links: list[Link]


class Changeable(Wire):
    """An answer that can still be changed. Its row is on what it changes or else with whoever asked, never with the open questions."""

    question: Id
    place: Id
    beside: Beside
    """Where its row stands (SC85): a store, a card, a place or a person."""
    asks: list[Thing]
    """The people who asked, of those the player has met."""
    paragraphs: list[Words]
    answers: list[Answer]
    told: Words | None
    row_line: Words
    """The question in one line, for the closed row (SC20)."""
    in_full: list[Words]
    """The opened row's question: its own lines, or `told` where it has none."""
