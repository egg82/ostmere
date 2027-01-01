"""The story's entry points, called by game/ alone. Each gives a new story, what was said, and what it asks of the economy as
`Ask` values, which game/ hands on. The story never moves a store itself."""
from collections.abc import Callable, Container, Iterable, Mapping, Sequence, Set
from dataclasses import dataclass, replace

from ..design.cards import Sets
from ..design.catalogue import Catalogue
from ..design.conditions import Fact, Facts, Name
from ..design.facts import KeptFacts
from ..design.ids import BeatId, PlaceId
from ..design.records import Beat, OnInstant
from ..design.saying.sums import Numbers, no_numbers
from ..design.scenes.landing import last_stage, stage_name
from ..design.scenes.moves import Held
from ..engine.core.ids import AnswerId, LineKey, OfferId, StoreId
from . import questions, results, returns, scenes, seasons, talk
from .marks import Went, done
from .reading import Rest, Working
from .scenes import Ask
from .state import Finish, Progress, Result, Said, Scene, Season, SeasonClock, Since, Story


@dataclass(frozen=True)
class Told:
    """One step of the story. The game applies `asks`, then calls again until `more` is False: a scene's takes must be
    in the stores before the next scene's versions are picked."""

    story: Story
    scenes: tuple[Scene, ...]
    lines: tuple[Said, ...]
    """Replies and talk, in the order they play. Journal pages are in the story's own journal."""
    asks: tuple[Ask, ...]
    changed: frozenset[Name]
    more: bool = False
    results: tuple[Result, ...] = ()
    """Each says which scene it plays after, if any (EN22)."""
    progress: Progress | None = None
    """From `arrive` alone: what the next call in this visit takes."""
    home: tuple[Said, ...] = ()
    """The coming-home scene, before anything else (EN24)."""
    notes: tuple[Said, ...] = ()
    """Screen notes that came true, for the page to keep until dismissed."""


@dataclass(frozen=True)
class Arrival:
    """What the calendar says of this visit."""

    now: Since
    long_away: bool
    """Long enough for the coming-home scene."""
    just_back: bool
    light: Container[BeatId]
    """The scenes that land at light and may play on this visit: every one on the first visit after a night, and on another those that
    only the player's being out kept back at a light (ruling 1216)."""
    raids: tuple[tuple[PlaceId, StoreId | None, int], ...]
    """The economy's RaidState.untold, one line for them all (EN68). `game` sends RaidsTold once the line has been on screen."""
    last: int
    """When the player last looked in, in seconds since the save began. What finished since is what coming home names."""
    began: bool = True
    """False: the last visit goes on and a card has finished in it. Its scene plays now, and what waits keeps to the next visit
    (section 13, 3)."""


class _Nothing:
    """What the rest of a save answers before there is one."""

    def value(self, name: Name) -> None:
        return None

    def busy(self, person: str) -> None:
        return None


def begin(catalogue: Catalogue) -> Story:
    """`start` is before any day looked in, so the first day counts towards `visited:start`, as the sheets' reader has it."""
    start = Since(0, 0)
    story = Story(states={}, fixed={}, seen={}, unshown=(), owed=(), asked={}, answered={}, since={"start": start}, stages={}, said=frozenset(),
                  journal=(), season=SeasonClock(start, None, Season.HELD, 0, 0), last_return=None)
    work = Working(story, catalogue, _Nothing(), start)
    work.settle()
    return work.story


def settle(story: Story, catalogue: Catalogue, rest: Rest, now: Since, facts: KeptFacts | None = None) -> Told:
    """After anything outside the story has changed: rules that stop and stretches that open (EN1, EN9). `facts` as `Working` has them."""
    work = Working(story, catalogue, rest, now, facts=facts)
    work.settle()
    return _told(work)


def card_done(story: Story, catalogue: Catalogue, facts: Facts, finish: Finish, now: Since, went: Went) -> Told:
    """The outcome's sets, then the marks in order, then the card's pays as `asks`. `finish` joins `Story.owed`, and its scene and
    result line wait for somebody to look in. `facts` has the card's stage as done, and `went` is economy/went.py's."""
    card, work = catalogue.cards[finish.card], Working(story, catalogue, facts, now)
    owed = tuple(f for f in story.owed if card.stages is not None or f.card != card.id or f.outcome != finish.outcome)
    since = {**story.since, card.id: now} if last_stage(card, finish.stage) and story.since.get(card.id) != now else story.since
    dated, stages = finish.stage in catalogue.dated.get(card.id, ()), story.stages
    if dated:
        stages = {**stages, stage_name(card.id, finish.stage): now}
    names = [(fact, str(card.id)) for fact in (Fact.BEGUN, Fact.STAGE, Fact.DONE, Fact.SENT, Fact.PARTY, Fact.DAYS, Fact.VISITED)]
    work.change(replace(story, owed=(*owed, finish), since=since, stages=stages),
                (*names, *((Fact.DAYS, name) for name in stages if dated)))
    pays = done(work, card, finish, went)
    return replace(_told(work), asks=pays)


def turn(story: Story, catalogue: Catalogue, facts: Facts, now: Since, visited: bool) -> Told:
    """A dawn's share of the story: the day that has ended counts for the season if somebody `visited` on it, and what a new day settles
    is settled. The turns after the ending are the calendar's."""
    work = Working(seasons.looked_in(story, now) if visited else story, catalogue, facts, now)
    work.settle()
    return _told(work)


def arrive(story: Story, catalogue: Catalogue, facts: Facts, arrival: Arrival,
           progress: Progress | None, store: Callable[[StoreId], Held], numbers: Numbers = no_numbers) -> Told:
    """A visit's next step, None being its first: coming home with what was left and what finished jobs say before their scenes, then a scene
    a step with what is said after it, those that have landed first and `at_once` ones last, then talk and new questions. A picked scene whose `when` has ended by its turn goes on waiting,
    and nothing takes its place (ruling 319). `store` is the stores as they are now."""
    work = Working(story, catalogue, facts, arrival.now, numbers)
    if progress is None:
        return _opening(work, arrival)
    if (landed := scenes.telling(work)) is not None:
        scenes.tell(work, landed)
        return replace(_told(work), scenes=(landed,), more=True, progress=replace(progress, played=(*progress.played, landed.beat)))
    for n, name in enumerate(progress.picks):
        beat = catalogue.beats[name]
        if name not in work.story.dropped and work.facts.holds(beat.when) and not scenes.kept_away(beat, work):
            return _scene(work, beat, store, replace(progress, picks=progress.picks[n + 1:], played=(*progress.played, name)), arrival)
    opened = scenes.at_once(work, arrival.light, progress.played)
    if opened is not None:
        return _scene(work, opened, store, replace(progress, picks=(), played=(*progress.played, opened.id)), arrival)
    told, _ = results.after(work, progress.late, frozenset())
    said = talk.talk(work, arrival.raids, arrival.began, bool(progress.played))
    questions.asked(work)
    return replace(_told(work), lines=said.lines, notes=said.notes, results=told)


def _opening(work: Working, arrival: Arrival) -> Told:
    """Scenes are picked before anything here is said, so they are those that could play as the visit began."""
    if not arrival.began:
        picks = scenes.brought_since(work, arrival.last)
        told, late = _finishes(work, picks, arrival)
        return replace(_told(work), results=told, more=True, progress=Progress(picks, late=late))
    picks = scenes.picks(work, arrival.light, arrival.just_back)
    home = returns.coming_home(work, arrival.last) if arrival.long_away else ()
    left = questions.passed_over(work, arrival.just_back)
    told, late = _finishes(work, picks, arrival)
    return replace(_told(work), home=home, lines=left.lines, asks=left.asks, results=told, more=True, progress=Progress(picks, late=late))


def _finishes(work: Working, picks: tuple[BeatId, ...], arrival: Arrival) -> tuple[tuple[Result, ...], tuple[Finish, ...]]:
    return results.begin(work, scenes.to_play(work, arrival.light, Progress(picks)))


def _scene(work: Working, beat: Beat, store: Callable[[StoreId], Held], progress: Progress, arrival: Arrival) -> Told:
    played = scenes.play(work, beat, store)
    told, late = results.after(played.work, progress.late, scenes.to_play(played.work, arrival.light, progress))
    told = (*told, *results.finished_by(played.work, beat.id, progress.played))
    return replace(_told(played.work), scenes=(played.scene,), asks=played.asks, results=told, more=True, progress=replace(progress, late=late))


def kept_back(story: Story, catalogue: Catalogue, facts: Facts, now: Since) -> frozenset[BeatId]:
    """On the first visit after a night, before its scenes: those that only the player's being out keeps from landing."""
    return scenes.kept_back(Working(story, catalogue, facts, now))


def still_kept(story: Story, catalogue: Catalogue, facts: Facts, now: Since, kept: Set[BeatId]) -> frozenset[BeatId]:
    """Those of them that wait on, after the visit's scenes."""
    return scenes.still_kept(Working(story, catalogue, facts, now), kept)


def landing(story: Story, catalogue: Catalogue, facts: Facts, now: Since) -> tuple[Beat, ...]:
    """The scenes to `land` at this instant, each in turn. What they do may bring more, for the next call."""
    return scenes.landing(Working(story, catalogue, facts, now))


def land(story: Story, catalogue: Catalogue, facts: Facts, beat: Beat, now: Since, store: Callable[[StoreId], Held],
         numbers: Numbers) -> Told:
    """The scene plays with nobody there: it is kept in `Story.landed` until a visit tells it (ruling 460)."""
    played = scenes.play(Working(story, catalogue, facts, now, numbers), beat, store)
    return replace(_told(played.work), scenes=(played.scene,), asks=played.asks)


def piled(told: Told, into: Mapping[StoreId, int]) -> Told:
    """The scene of this step, with the part of its gifts that the economy put into the open builds' piles."""
    scene = replace(told.scenes[0], piled=into)
    unshown, landed = (tuple(scene if s is told.scenes[0] else s for s in kept) for kept in (told.story.unshown, told.story.landed))
    return replace(told, scenes=(scene,), story=replace(told.story, unshown=unshown, landed=landed))


def _told(work: Working) -> Told:
    return Told(seasons.clocked(work), (), (), (), work.changed)


def answer(story: Story, catalogue: Catalogue, facts: Facts, question: OfferId, choice: AnswerId, now: Since,
           numbers: Numbers = no_numbers) -> Told:
    """A first answer, a second asking's, or a change. game/ has already checked that it can be given and paid for."""
    work = Working(story, catalogue, facts, now, numbers)
    done = questions.answer(work, catalogue.questions[question], choice)
    return replace(_told(work), lines=done.lines, asks=done.asks)


def shown(story: Story, catalogue: Catalogue, facts: Facts, beat: BeatId, now: Since) -> Told:
    """The scene's last line has been on screen: it leaves `unshown`, and `seen` is stamped again with this day
    (SC7), but for one that landed at its instant (ruling 460). Its sets and its asks went when it was picked."""
    work = Working(story, catalogue, facts, now)
    scene = next((s for s in story.unshown if s.beat == beat), None)
    if scene is not None:
        work.change(replace(story, unshown=tuple(s for s in story.unshown if s is not scene)))
        known = catalogue.beats.get(beat)
        work.play(beat, scene.first and not (known is not None and isinstance(known.lands, OnInstant)))
    return _told(work)


def unsaid(story: Story, catalogue: Catalogue, lines: Set[LineKey]) -> Story:
    """The page never showed these lines of talk."""
    return talk.unsaid(story, catalogue, lines)


def shown_sets(catalogue: Catalogue, lines: Sequence[LineKey]) -> tuple[Sets, ...]:
    """What those lines of talk set, once the page has shown them."""
    return talk.shown_sets(catalogue, lines)


def once(story: Story, catalogue: Catalogue, facts: Facts, key: LineKey, words: str, now: Since) -> tuple[Story, Said]:
    """`words` as a line of its own, which `key` keeps from being said again."""
    work = Working(story, catalogue, facts, now)
    line = results.once(work, key, words)
    return work.story, line


def kept_said(story: Story, key: LineKey) -> Story:
    """With `key` among what has been said, which is never said again."""
    return replace(story, said=story.said | {key})


def raid_heard(story: Story, lines: Set[LineKey]) -> tuple[Story, int]:
    """The raid line has had its turn if it is among `lines`, and how many raids it told."""
    return talk.raid_heard(story, lines)


def raid_lines(catalogue: Catalogue) -> frozenset[LineKey]:
    return talk.raid_lines(catalogue)


def kept_lines(catalogue: Catalogue) -> frozenset[LineKey]:
    return talk.kept_lines(catalogue)


def cards_seen(story: Story, asked: Iterable[OfferId], now: Since) -> Story:
    """The page has shown these questions. No condition reads it, so nothing settles."""
    return questions.seen(story, asked, now)


def put(story: Story, catalogue: Catalogue, facts: Facts, sets: Sets, now: Since) -> Told:
    """States something outside the story set: a card's setting or a payment's."""
    work = Working(story, catalogue, facts, now)
    work.put(sets)
    return _told(work)
