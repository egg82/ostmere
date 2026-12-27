"""One small game.screen.View, with things in it that the page must not be told."""
from fractions import Fraction

from ashfall_app.design.ids import BeatId, OutcomeId, PersonId, PlaceId, StateId
from ashfall_app.economy.state import CardShare, Mix, Orders
from ashfall_app.economy.steps import Odds
from ashfall_app.engine.core.ids import AnswerId, CardId, LineKey, MixId, OfferId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.actions import Refusal, Why
from ashfall_app.game.drawn import Light, PersonView, Picture
from ashfall_app.game.screen import DayBar, StoreView, View
from ashfall_app.game.views.choices import AnswerView, CardView, Party, QuestionView
from ashfall_app.game.told import Beside, LinkTo, SceneView, SeasonView, Spoken, Voice
from ashfall_app.game.work import CardGroup, DayKind, DayView, Matters, Named, StageView

SECRETS = ("secret_wait", "secret_name", "secret_state")
ANN, BO, SHED, CARD, STORE = PersonId("p1"), PersonId("p2"), PlaceId("l1"), CardId("c1"), StoreId("s1")
PICTURE = Picture("town", "A shed", 100, 100, Light.DAY, (), (), None)


def spoken(text: str) -> Spoken:
    return Spoken(LineKey("x1"), text, Voice.PERSON, ANN, "Ann", None, False, None, ())


def made_view() -> View:
    odds = Odds(True, ((OutcomeId("o1"), Fraction(1, 50)), (OutcomeId("o2"), Fraction(49, 50))))
    kept = Refusal(Why.LEFT_OUT, people=((BO, StateId("secret_state")),))
    party = Party((ANN,), odds, ((BO, kept),), None, 3600, (), (), 0, ())
    stages = tuple(StageView(i, i < 2, ((STORE, 5),), waits) for i, waits in ((1, ()), (2, ("Two dry days",)), (3, ("secret_wait",))))
    card = CardView(
        card=CARD, lines=("Paint it.",), upside="It stays dry.", stage=2, stages=3, inputs=((STORE, 1, 5),), least=1, most=2, if_empty=party, usual=(ANN,), settings={},
        back_at=None, place=SHED, group=CardGroup.CHANGED, changes=(), matters=Matters.PRICE, ready_at=None, out=(), stage_rows=stages,
        if_tapped=None, setting_rows=(), count=None, links=(), work=3600, one_tap=None, one_place=False, every_job=False, unfilled=None, nobody_on=False, no_room=False, laid_for=None, mixable=True)
    greyed = Refusal(Why.GREYED, line=LineKey("why_1"))
    answers = tuple(AnswerView(AnswerId(a), ("Yes",), r, ((STORE, 5, 1),), 0, ((None, "It is."),), False)
                    for a, r in (("a1", None), ("a2", greyed), ("a3", Refusal(Why.SHORT, short=((STORE, 4),)))))
    question = QuestionView(
        question=OfferId("q1"), lines=("Well?",), answers=answers, told="Noted.", change=False, asks=(ANN,), place=SHED, beside=Beside(LinkTo.PLACE, SHED),
        asked_days=2, new=True, again=False, holds=None, soon=False, links=())
    names = {
        (Named.PERSON, ANN): "Ann", (Named.PERSON, BO): "Bo", (Named.PLACE, SHED): "The shed", (Named.CARD, CARD): "Paint the gate",
        (Named.STORE, STORE): "paint", (Named.OUTCOME, "o1"): "Red", (Named.OUTCOME, "o2"): "Pink", (Named.MIX, "m1"): "Days", (Named.SEASON, "wet"): "The wet weeks",
        (Named.SOURCE, "c1"): "Mixing", (Named.KEEPS, "secret_state"): "In bed.", (Named.CARD, "c9"): "secret_name",
    }
    return View(
        at=9, actions=2, goal="Paint the gate.", season=SeasonView("Dry", (), None, None, "dry", None),
        stores=(StoreView(STORE, None, Segment(9, 1, 0), 10, (("c1", 0),), (CARD,), (), None, None, False),), skills=(), cards=(card,),
        questions=(question,), day=DayBar((), None, 0, ()), mixes=(Mix(MixId("m1"), "Days", (CardShare(CARD, 5000),)),),
        orders=Orders((), (StateId("secret_state"),), (), (), (), {}), bill=None, raids=(), needs=(),
        words={LineKey("why_1"): "Not today."}, town="Example", names=names,
        home=(), scene=SceneView(BeatId("b1"), (spoken("Hello."),), PICTURE, ((STORE, -2),), 9, False), end=None, ended=(), top_line=None, stood=(), talk=(), notes=(),
        book=(), goal_links=(), goal_counts=((1, 3),), picture=PICTURE,
        people=(PersonView(ANN, None, None, SHED, "Painting", None),), places=(), map=(), sounds=(), screens=(),
        days=(DayView("p1", DayKind.PERSON, MixId("m1"), MixId("m1"), (), (), None, (), (), None),), greyed_mixes={})
