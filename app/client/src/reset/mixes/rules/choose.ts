// One of the two things a rule picks, as a button that opens a sheet of tiles under headings: what it waits on, or what it runs.
import { el, keyed, setText, tapFeedback } from "../../../ui/dom";
import { Layer } from "../../../ui/back";
import type { Choice } from "../../shell/pick/picker";
import { closes } from "../../sound/press";

/** `note`: why what it picks has stopped. It is dimmed, and picked like any other (908). */
export interface Tile extends Choice { note?: string }
export interface Group { id: string; title: string; choices: readonly Tile[] }
export interface Shown { title: string; close: string; groups: readonly Group[]; value: string; /** What the button reads, offered or not. */ says: string }
export interface Chooser { node: HTMLElement; draw(shown: Shown): void; open(then?: () => void): void; shut(): void }

interface Part { node: HTMLElement; title: HTMLElement; tiles: HTMLElement; rows: Map<string, { node: HTMLElement }> }

/** A tile's name, and under it why what it picks has stopped. */
function tileWords(): HTMLElement {
  const words = el("span", "tile-words");
  words.append(el("span", "tile-name"), el("small", "tile-note"));
  return words;
}

export function chooser(className: string, picked: (value: string) => void): Chooser {
  const node = el("span", "rule-choose");
  const button = el("button", `pick-button ${className}`);
  const sheet = el("dialog", "sheet rule-sheet");
  const title = el("h2", "sheet-name"), lists = el("div"), close = el("button", "quiet-button");
  const actions = el("div", "sheet-actions");
  let parts = new Map<string, Part>();
  let value = "";
  let after: (() => void) | undefined;
  const back = new Layer(() => { sheet.close(); });
  button.type = "button";
  close.type = "button";
  closes(close);
  button.setAttribute("aria-haspopup", "dialog");
  actions.append(close);
  sheet.append(title, lists, actions);
  node.append(button, sheet);
  /** `then` runs once a tile is picked, and not if the sheet is only shut. */
  const open = (then?: () => void): void => {
    after = then;
    button.focus({ preventScroll: true });   // the sheet, shut, gives the focus back to it, and not to what opened it, which may be gone
    sheet.showModal();
    back.set(true);
    lists.querySelector<HTMLElement>('[aria-pressed="true"]')?.focus();
  };
  const shut = (): void => { if (sheet.open) sheet.close(); };
  button.addEventListener("click", () => { tapFeedback(); open(); });
  close.addEventListener("click", () => { tapFeedback(); shut(); });
  sheet.addEventListener("click", (e) => { if (e.target === sheet) shut(); });
  sheet.addEventListener("close", () => { back.set(false); });

  const tile = (c: Tile): { node: HTMLElement } => {
    const b = el("button", "mix-tile");
    b.type = "button";
    b.setAttribute("data-value", c.id);
    b.append(tileWords());
    b.addEventListener("click", () => {
      tapFeedback();
      const next = after;
      after = undefined;
      shut();
      if (c.id !== value) picked(c.id);
      next?.();
    });
    return { node: b };
  };
  const part = (): Part => {
    const box = el("section"), heading = el("h3", "group-title"), tiles = el("div", "mix-tiles");
    box.append(heading, tiles);
    return { node: box, title: heading, tiles, rows: new Map() };
  };

  return {
    node,
    open,
    shut: () => { after = undefined; shut(); },
    draw: (shown) => {
      value = shown.value;
      setText(button, shown.says);
      button.setAttribute("data-value", value);
      button.setAttribute("aria-label", `${shown.title}: ${shown.says}`);
      setText(title, shown.title);
      setText(close, shown.close);
      parts = keyed(lists, shown.groups.filter((g) => g.choices.length > 0), (g) => g.id, parts, part);
      for (const g of shown.groups) {
        const at = parts.get(g.id);
        if (!at) continue;
        setText(at.title, g.title);
        at.rows = keyed(at.tiles, [...g.choices], (c) => c.id, at.rows, tile);
        for (const c of g.choices) {
          const b = at.rows.get(c.id)!.node;
          setText(b.querySelector(".tile-name")!, c.text);
          setText(b.querySelector(".tile-note")!, c.note ?? "");
          b.classList.toggle("stopped", !!c.note);
          b.setAttribute("aria-pressed", String(c.id === value));
        }
      }
    },
  };
}
