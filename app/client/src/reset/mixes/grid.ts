// The cards of the mix as tiles, all of them on a phone's screen at once; one is chosen, and the dock sets its share. The same tiles
// show the cards that make a store, and those that could be added. One tab stop, and the arrows go from tile to tile.
import { el, keyed } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import { hueOf } from "./bar";
import { percent } from "./facts";
import { keyOf, type Ref } from "./shares";

export interface Tile { ref: Ref; name: string; share: number; /** Its place on the bar. Null: it isn't in the mix. */ order: number | null; full: string | null; gone: boolean; /** What it gave to the card just added. */ gave: number }

export interface Grid {
  readonly node: HTMLElement;
  draw(tiles: readonly Tile[], chosen: string | null, label: string): void;
  focus(): void;
}

/** A press on a tile that isn't in the mix adds it; the arrows only choose. */
export function tileGrid(ctx: ScreenContext, choose: (r: Ref) => void, add: (r: Ref) => void): Grid {
  const node = el("div", "mix-tiles");
  node.setAttribute("role", "radiogroup");
  let rows = new Map<string, { node: HTMLElement }>();
  let shown: readonly Tile[] = [];
  let at: string | null = null;

  node.addEventListener("keydown", (e) => {
    const way = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 0;
    if (way === 0 || shown.length === 0) return;
    e.preventDefault();
    const i = shown.findIndex((t) => keyOf(t.ref) === at);
    choose(shown[(i + way + shown.length) % shown.length]!.ref);
    focus();
  });

  function make(t: Tile): { node: HTMLElement } {
    const button = el("button", "mix-tile");
    button.type = "button";
    button.setAttribute("role", "radio");
    button.dataset["part"] = keyOf(t.ref);
    button.addEventListener("click", () => {
      const now = shown.find((s) => keyOf(s.ref) === keyOf(t.ref));
      (now?.order === null ? add : choose)(t.ref);
    });
    return { node: button };
  }

  function draw(tiles: readonly Tile[], chosen: string | null, label: string): void {
    shown = tiles;
    at = tiles.some((t) => keyOf(t.ref) === chosen) ? chosen : null;
    node.setAttribute("aria-label", label);
    rows = keyed(node, [...tiles], (t) => keyOf(t.ref), rows, make);
    tiles.forEach((t, i) => {
      const button = rows.get(keyOf(t.ref))!.node;
      const on = keyOf(t.ref) === at;
      button.className = `mix-tile ${t.order === null ? "outside" : hueOf(t.order)}${t.gone ? " gone" : ""}${t.share === 0 ? " none" : ""}`;
      button.setAttribute("aria-checked", String(on));
      button.tabIndex = on || (at === null && i === 0) ? 0 : -1;
      button.replaceChildren(
        el("b", "tile-share", t.order === null ? "+" : `${percent(t.share)}%`), " ",
        ...(t.gave === 0 ? [] : [el("span", "tile-gave", `\u2212${percent(t.gave)}%`), " "]), el("span", "tile-name", t.name),
        ...(t.gone ? [" ", el("span", "tile-mark", ctx.word("retired"))] : []),
        ...(t.full === null ? [] : [" ", el("span", "tile-mark full", ctx.word("full")), el("span", "heard-only", ` ${t.full}`)]));
    });
  }
  const focus = (): void => { if (at) rows.get(at)?.node.focus(); };
  return { node, draw, focus };
}
