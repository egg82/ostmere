// The quiet links under the page of the tab that is open. To add one, add its row to LINKS.
import { el, setText } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import type { WordId } from "../shell/words";
import { showSettings } from "./settings/sheet";

interface Link {
  readonly word: WordId;
  /** What a note names it by (talk/things.ts). */
  readonly part?: string;
  open(ctx: ScreenContext): void;
}

const LINKS: readonly Link[] = [{ word: "feedback_open", open: (ctx) => ctx.feedback.show() },
  { word: "devices_open", open: (ctx) => ctx.device.show() },
  { word: "settings", part: "settings", open: (ctx) => showSettings((id, blanks) => ctx.word(id, blanks)) }];

export function footRow(ctx: ScreenContext): { node: HTMLElement; draw(): void } {
  const node = el("div", "foot");
  const links = LINKS.map((link) => {
    const button = el("button", "foot-link");
    button.type = "button";
    if (link.part) button.dataset["part"] = link.part;
    button.addEventListener("click", () => link.open(ctx));
    return { link, button };
  });
  node.append(...links.map((l) => l.button));
  return { node, draw: () => { for (const { link, button } of links) setText(button, ctx.word(link.word)); } };
}
