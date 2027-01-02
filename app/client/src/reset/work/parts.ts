// What an open card is made of, in the order it is drawn. A part is made once for each card the player opens and drawn for every
// view, so one that holds a control keeps the control's node. To add one, write it in a file of its own and add its row to PARTS.
import { el } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { barsPart } from "../party/bars";
import { boardPart } from "../party/board";
import { changeablePart } from "../questions/changeable";
import { askPart } from "./ask";
import { fill } from "../places/townsrow";
import { ledTo, prose } from "../talk/leads";
import { settingsPart } from "../party/settings";
import type { Card } from "./facts";
import type { Change } from "./looked";
import { stagesPart } from "./opened/stages";
import { takeBackPart } from "./opened/takeback";
import { tapPart } from "./tap";
import { whoPart } from "./who";

/** `here`: the place whose page the card is on. Null: the work page. */
export interface Drawn { card: Card; view: View; changes: ReadonlySet<Change>; here: string | null }

export interface Part {
  readonly node: HTMLElement;
  /** Its line for why what was asked wasn't done. The card shows it while closed, if it hadn't come by then. */
  readonly said?: HTMLElement;
  draw(drawn: Drawn): void;
}

function wordsPart(ctx: ScreenContext): Part {
  const node = el("div", "card-words");
  return {
    node,
    draw: ({ card, view, here }) => {
      fill(node, [card.paragraphs, ledTo(view, card.links), here], () => prose(ctx, view, card.paragraphs, card.links, here));
    },
  };
}

/** Settings and the party board go before the button (SC27 to SC30). */
export const PARTS: readonly ((ctx: ScreenContext) => Part)[] = [wordsPart, barsPart, stagesPart, whoPart, settingsPart, changeablePart, boardPart, askPart, tapPart, takeBackPart];
