// What an open card is made of, in the order it is drawn. A part is made once for each card the player opens and drawn for every
// view, so one that holds a control keeps the control's node. To add one, write it in a file of its own and add its row to PARTS.
import { el } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { boardPart } from "../party/board";
import { settingsPart } from "../party/settings";
import type { Card } from "./facts";
import type { Change } from "./looked";
import { stagesPart } from "./stages";
import { tapPart } from "./tap";
import { whoPart } from "./who";

export interface Drawn { card: Card; view: View; changes: ReadonlySet<Change> }

export interface Part {
  readonly node: HTMLElement;
  draw(drawn: Drawn): void;
}

function wordsPart(): Part {
  const node = el("div", "card-words");
  return { node, draw: ({ card }) => { node.replaceChildren(...card.paragraphs.map((p) => el("p", "", p))); } };
}

/** Settings and the party board go before the button (SC27 to SC30). */
export const PARTS: readonly ((ctx: ScreenContext) => Part)[] = [wordsPart, stagesPart, whoPart, settingsPart, boardPart, tapPart];
