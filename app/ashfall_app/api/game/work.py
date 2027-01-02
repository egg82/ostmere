"""The work page's cards and the party board."""
from ...economy.cards import Wait
from ...economy.cardlife.standing import Unfilled
from ...game.work import CardChange, CardGroup, CardTap, JobOrder, Matters, Queueing
from .base import Amount, At, HandSeconds, Id, Motion, Price, Progress, Seconds, Thing, Wire, Words
from .words import Hurt, Link


class Kept(Wire):
    """Somebody who can't go, and why."""

    person: Id
    name: Words
    because: Words | None


class Need(Wire):
    """One need as its two halves, so that the page can set the number off."""

    asked: Words
    """The need's line without what there is."""
    have: int | None
    """What there is towards it: a level, a count of stages or of items. Null: a clock, which counts nothing."""


class Block(Wire):
    """Why something can't be done now. At least one of the three or `unfelt` is given, but on an answer that stands and has nothing to say why."""

    reason: Words | None
    """The written reason."""
    unmet: list[Words]
    """A line for each need a card of the opening still waits for, in the order to draw them. Else empty."""
    halves: list[Need]
    """`unmet`, each apart, in its order."""
    short: list[Amount]
    """What is missing, and how much of it."""
    waits_for: list[Wait]
    """What else a card of the opening waits for. `unmet` says those that have words; where none has, `reason` says only that it can't
    be done now."""
    unfelt: Words | None
    """The name of a need that the card meets and nobody has. `reason` is null then, and the page says this instead."""


class Stage(Wire):
    stage: int
    """From 1."""
    done: bool
    takes: list[Amount]
    waits: list[Words]
    """What the next stage waits for. Empty for every later one."""


class Option(Wire):
    option: Id
    name: Words
    effect: Words | None
    """What choosing it changes. Null: the sheets don't say."""
    cost: list[Price]
    """What the stores give as it is picked."""
    blocked: Block | None


class Setting(Wire):
    setting: Id
    name: Words
    at_place: Thing | None
    """The place whose row it is on, where a card has one for each."""
    option: Id
    """The one in force."""
    options: list[Option]
    counts_from: Words | None
    """When a change takes hold. Null: the sheets don't say."""


class Chance(Wire):
    outcome: Id
    name: Words
    percent: int
    """Never 0 for a chance above nothing and never 100 for one short of certain."""


class Odds(Wire):
    known: bool
    """False: the card says that nobody knows, and `chances` is empty."""
    chances: list[Chance]


class Candidate(Wire):
    """Somebody who isn't in the party."""

    person: Id
    name: Words
    kept: Words | None
    """Why they can't go. Null: they can."""
    odds: Odds | None
    """With them along, or in the one's place on a card that takes one. Null: they can't go, there is no room, or the card has no odds."""


class Bar(Wire):
    """A walker's bar, 0 to 100."""

    person: Id
    name: Words
    percent: int
    adds: int
    """What the walk would put on it. 0: nothing, or it is shown with no walk."""


class Party(Wire):
    """One party on one card, before anybody is sent."""

    card: Id
    going: list[Thing]
    along: list[Words]
    """Those who go along with `going`, by name, each as said in the middle of a sentence."""
    unnamed: int
    """How many leave beside `going` and `along`. They are counted and not named."""
    odds: Odds | None
    others: list[Candidate]
    blocked: Block | None
    """Why this party can't be sent. Null: it can."""
    cannot_go: list[Kept]
    """Which of them can't go."""
    trip: Seconds
    """From leaving to back. 0: it is worked by the hour, and nobody can say."""
    cold: list[Id]
    """The walkers that the night is too much for."""
    coats: list[Id]
    """Who gets the coats there are."""
    food_units: int
    """Engine units of meals."""
    fuel: list[Amount]
    hurts: list[Hurt]
    """Those a hurt keeps from this card, in the party or not. These times say why better than `kept` and `because` do."""
    bars: list[Bar]
    """Of `going` and `others`, each of these as if they went too. Empty: the card's walks put nothing on anybody's."""


class Hour(Wire):
    """What an hour of the player's work takes and makes at any share, or of one who can work it where the player can't; a card's own hour."""

    price: list[Price]
    makes: list[Amount]


class Card(Wire):
    card: Id
    name: Words
    paragraphs: list[Words]
    upside: Words | None
    """What it is good for, in one short line for under its name. Not among `paragraphs`. Null: it has none."""
    at_place: Thing | None
    """Null: its place has no page yet, so no name."""
    group: CardGroup | None
    """Null: it is on its place's page alone."""
    changes: list[CardChange]
    """What is new on it since the player last looked."""
    matters: Matters
    """The one number that a closed card shows."""
    stage: int
    """The one under way or next, from 1."""
    stages: list[Stage]   # empty for a card that goes on for as long as it has a share
    price: list[Price]
    """What that round takes, a stage's or the bar of a line's. Empty too while a job is under way, which paid as it started."""
    price_if_tapped: list[Amount] | None
    """What the next tap would change the price to. Null: it wouldn't."""
    ready_at: At | None
    back_at: At | None
    out: list[Thing]   # the people out on it
    least: int
    most: int
    """People it takes. Both 0: nobody is picked for it."""
    if_empty: Party | None
    """Who goes if the player sends nobody. Null: nobody does."""
    usual: list[Id]
    """Who the party board opens with: those the player last sent on it, less whoever can't go now, or else `if_empty`'s. Empty: nobody."""
    settings: list[Setting]
    count: Words | None
    links: list[Link]
    work: HandSeconds
    """In each stage, or in a round of a card with no stages. 0: it takes none."""
    unfilled: Unfilled | None
    """Why the rule that is to fill it sends nobody, as the page's own words name it."""
    needs_home: bool
    """It needs the player, who is out: it is dimmed, and gives no reason of its own where `away_on` has (SC86)."""
    all_day: bool
    """It has the player's whole day: the strip stands with its time and its bar (SC78)."""
    nobody_on: bool
    """It is under way, and waits only for the player's hands, which aren't on it. The page says so in place of its end time."""
    no_room: bool
    """What it makes is all full, so it waits for room, and Next passes over it. False for one that is worked on into a full store."""
    laid_for: Thing | None   # the started build that takes what it makes while its stores are full: `laid_by` stands in place of `full`
    share_ask: bool
    """The player's mix has no share of this job: its card asks for one, and `start_share` gives it. With `one_tap` a tap starts it at once."""
    tap_takes: int | None   # seconds that the next tap takes the player alone, one step of a build; null: it has the hands, or no tap of it takes them
    rest_takes: int | None   # seconds that all that is left of a build's stage takes the player alone; null: it isn't done in steps, or the player can't work now
    steps: int | None   # the equal steps of a build's stage, each a tap, before it is begun too; null: it isn't done in steps
    step_ends_at: At | None   # when the step or round ends that a tap, Next or a rule has the player's hands on: the running tile's time; `ready_at` stays the stage's end; null: they are on none
    one_tap: CardTap | None   # what Send with nobody named does now, for its button; null: nothing, or somebody has to be picked
    blocked: Block | None
    """Why a tap would be refused now, for a card of the opening: its button is grey, and `one_tap` is null. Null: nothing is in the way,
    or the card says so in `price` and `stages`."""
    unmet_need: Words | None
    """The first unmet need of the next stage, for `matters` "need". Null: none, or none that has words."""
    unmet_link: Link | None
    """To the skill's row, where `unmet_need` asks for a level of one."""
    unmet_halves: Need | None
    """`unmet_need`, apart."""
    cannot_go: list[Kept]
    """Who a card that goes by itself waits for."""
    hurts: list[Hurt]
    """Those of `cannot_go` whom a hurt keeps. These times say why better than `because` does."""
    goes_at: At | None
    """When a card that goes by itself after days next does. Null: it doesn't, its days are over, or the player has stopped it."""
    press: Id | None
    """The one of the view's `presses` that starting it, or putting it in Next, sounds. Null: it has `press`."""
    mixable: bool
    """save_mix takes it as a new part. False: it goes on by itself, or is over; a mix that has it keeps it."""
    rule_takes: bool
    """set_rules takes a rule that names it on any day but the player's, where the row may do it. The player's go by `queue_as`."""
    crews_job: bool
    """A crew has it: "Add job" offers it only on a row whose `may_add` names it."""
    theirs: list[Thing] | None
    """Somebody else's job (SC24). With a `group` it waits for the player: Town has it, with these as who would go. Null: the player's."""
    in_next: int   # how many of it are in Next in all, with the one under way: the tile has its button for them
    job_order: JobOrder | None   # of a job that takes no hand of the player's: `order_job` orders it, or takes back the order that stands; null: neither
    queue_as: Queueing | None   # what set_queue takes it as: `tap`, or `run` for a line of the mix; a rule that taps takes either; null: neither
    cuts_in: bool
    """A tap of it now takes the hands from the job that has them, or would from one tapped just before it: the page says nothing of Next for it."""
    glows: bool
    """The page marks it as the next to tap: at most one card is, and none that was ever done."""
    in_sight: bool
    """Its `paragraphs` stand under its name on the work page, with nothing to open: they say why the goal's work is waiting."""
    may_queue: bool
    """"When ready" is offered: it can't be tapped now, and waits for nothing but stores or the hands. False too while it is being worked on."""
    opens_at: At | None
    """When it could be tapped, where `may_queue`: its price is in the stores, or the task that has the hands is done, as things go now.
    Null: nobody can say when, or it may not be queued."""
    times: int | None
    """How often the player did it, however it was asked for. Null: it doesn't repeat by their hand."""
    progress: Progress | None
    """The bar of a job under way. Null: it has none."""
    work_a_day: HandSeconds | None
    """The work a day that goes into it now, from everybody whose hands are on it, for a card under way that a running mix has: to
    the hour, or to the half hour under two. Null: nobody is on it, no mix has it, it is a party's, or the opening is on."""
    gives: list[Thing]
    """The stores that it makes, had or not. One the town has never had isn't among the view's `stores`."""
    makes: list[Amount]
    """What the round it is on or that is next puts in the stores of `gives`, as things are now, before their room limits it: of a line's bar
    that is begun, what is left to make. A store of `gives` that isn't here has no amount that is sure."""
    makes_whole: list[Id]
    """Those of `makes` that go in whole, past the room if need be. The others stop at it."""
    hour: Hour | None
    """What a line with no round takes and makes in an hour, in place of `price` and `makes`, nothing while it is closed. Null: it has a round."""
    fill: Motion | None
    """An everyday job's bar, 3600000 to a whole fill, over and over. Null: it stands empty, as every other card's does."""
    round_hour: Hour | None
    """What the round of a job that never ends takes and makes in an hour at it, at the pace a mix works it, for "Add job". Null: the job
    ends, has no round (`hour` says it) or is a party's."""
    bars: list[Bar]
    """Of everybody who has one, on the card that shows them. Empty on every other."""
