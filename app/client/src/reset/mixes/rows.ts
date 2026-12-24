// The jobs of the mix, one row each: its hue and name, minus, the share, plus; idle time has the last row while there is any, so that it
// comes and goes without moving another. The same list shows the cards that make a store, and under it is what could be added.
import { el, keyed, setText } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import { hueOf } from "./bar";
import { percent } from "./facts";
import { heldWait, keyOf, PERCENT, typed, WHOLE, type Ref } from "./shares";

export interface Row { ref: Ref; name: string; share: number; /** Its place on the bar. Null: it isn't in the mix. */ order: number | null; full: string | null; gone: boolean; finished: boolean; /** Nothing can take its share now. */ empty: boolean; /** What it gave in the last edit. */ gave: number }

export interface Hooks {
  /** One press of plus or minus; `going` says that it is the same press as the last. */
  nudge(r: Ref, way: 1 | -1, going: boolean): void;
  set(r: Ref, share: number): void;
  add(r: Ref): void;
}

export interface Rows {
  readonly node: HTMLElement;
  /** `idle` is null where the rows aren't the whole mix. */
  draw(rows: readonly Row[], offers: readonly Row[], idle: number | null, label: string): void;
  /** Puts the keyboard on this one, or else on the first. */
  focus(r: Ref | null): void;
}

interface Made { node: HTMLElement; draw(row: Row): void; focus(): void }

export function shareRows(ctx: ScreenContext, on: Hooks): Rows {
  const node = el("section", "mix-rows");
  const jobs = el("div", "row-list");
  const idle = el("p", "idle-row");
  const idleName = el("span", "row-name"), idleShare = el("b", "idle-share");
  const tiles = el("div", "mix-tiles");
  let made = new Map<string, Made>(), offered = new Map<string, Made>();
  idle.append(idleName, " ", idleShare);
  node.append(jobs, idle, tiles);
  node.setAttribute("role", "group");
  node.addEventListener("keydown", (e) => { step(jobs, e); });

  return {
    node,
    draw: (rows, offers, left, label) => {
      const inMix = rows.filter((r) => r.order !== null), outside = [...rows.filter((r) => r.order === null), ...offers];
      node.setAttribute("aria-label", label);
      made = keyed(jobs, inMix, (r) => keyOf(r.ref), made, (r) => shareRow(ctx, r.ref, on));
      for (const r of inMix) made.get(keyOf(r.ref))!.draw(r);
      offered = keyed(tiles, outside, (r) => keyOf(r.ref), offered, (r) => addTile(r.ref, on));
      for (const r of outside) offered.get(keyOf(r.ref))!.draw(r);
      idle.hidden = left === null || left <= 0;
      setText(idleName, ctx.word("idle"));
      setText(idleShare, `${percent(left ?? 0)}%`);
    },
    focus: (r) => { ((r && made.get(keyOf(r))) ?? [...made.values(), ...offered.values()][0])?.focus(); },
  };
}

/** Up and down go to the same control of the next row, so that many rows aren't as many stops as they have controls. */
function step(jobs: HTMLElement, e: KeyboardEvent): void {
  const way = e.key === "ArrowDown" ? 1 : e.key === "ArrowUp" ? -1 : 0;
  const controls = Array.from(jobs.querySelectorAll<HTMLElement>("button, input"));
  const at = controls.indexOf(e.target as HTMLElement);
  if (way === 0 || at < 0) return;
  e.preventDefault();
  controls[at + way * 3]?.focus();
}

function shareRow(ctx: ScreenContext, ref: Ref, on: Hooks): Made {
  const node = el("div", "mix-row");
  const name = el("span", "row-name"), word = el("span", ""), marks = el("span", "row-marks");
  const less = pressed("\u2212", "row-less", (going) => { on.nudge(ref, -1, going); return share > 0; });
  const more = pressed("+", "row-more", (going) => { on.nudge(ref, 1, going); return share < WHOLE; });
  const field = el("label", "row-field"), number = el("input", "row-share");
  let share = 0;
  number.type = "text";
  number.inputMode = "decimal";
  number.autocomplete = "off";
  number.addEventListener("focus", () => { number.value = exact(share); number.select(); });
  number.addEventListener("change", () => {
    const to = typed(number.value);
    if (to !== null) on.set(ref, to);
  });
  number.addEventListener("blur", () => { number.value = percent(share); });
  number.addEventListener("keydown", (e) => { if (e.key === "Enter") number.blur(); });
  name.append(word, " ", marks);
  field.append(number, el("span", "", "%"));
  node.append(name, less, field, more);
  node.dataset["part"] = keyOf(ref);
  return {
    node,
    focus: () => { more.focus(); },
    draw: (r) => {
      share = r.share;
      node.className = `mix-row ${hueOf(r.order!)}${r.gone ? " gone" : ""}${r.finished && !r.gone ? " finished" : ""}${share === 0 ? " none" : ""}`;
      setText(word, r.name);
      marks.replaceChildren(
        ...(r.gone ? [el("span", "tile-mark", ctx.word("retired"))] : r.finished ? [el("span", "tile-mark", ctx.word(r.empty ? "mix_finished_idle" : "mix_finished"))] : []),
        ...(r.full === null ? [] : [el("span", "tile-mark full", ctx.word("full")), el("span", "heard-only", ` ${r.full}`)]),
        ...(r.gave === 0 ? [] : [" ", el("span", "tile-gave", `\u2212${percent(r.gave)}%`)]));
      less.setAttribute("aria-label", ctx.word("less_share", { card: r.name }));
      more.setAttribute("aria-label", ctx.word("more_share", { card: r.name }));
      number.setAttribute("aria-label", ctx.word("type_share", { card: r.name }));
      less.setAttribute("aria-disabled", String(share === 0));
      more.setAttribute("aria-disabled", String(share === WHOLE));
      if (document.activeElement !== number) number.value = percent(share);
    },
  };
}

/** A press on one that isn't in the mix adds it. */
function addTile(ref: Ref, on: Hooks): Made {
  const button = el("button", "mix-tile");
  const name = el("span", "tile-name");
  button.type = "button";
  button.dataset["part"] = keyOf(ref);
  button.append(el("b", "tile-plus", "+"), " ", name);
  button.addEventListener("click", () => { on.add(ref); });
  return { node: button, draw: (r) => { setText(name, r.name); }, focus: () => { button.focus(); } };
}

const exact = (share: number): string => String(share / PERCENT);

/** A button that goes on while it is held, faster after a while, until `press` says there is no further to go. A click with no press
 * before it is a key's or a screen reader's. */
function pressed(sign: string, className: string, press: (going: boolean) => boolean): HTMLButtonElement {
  const button = el("button", `quiet-button row-nudge ${className}`, sign);
  let timer = 0, times = 0;
  button.type = "button";
  const wait = (): void => { timer = window.setTimeout(again, heldWait(times)); };
  const again = (): void => {
    const further = press(times > 0);
    times += 1;
    if (further) wait();
  };
  const stop = (): void => { window.clearTimeout(timer); };
  button.addEventListener("pointerdown", (e) => { stop(); times = 0; if (e.button === 0) wait(); });
  for (const end of ["pointerup", "pointercancel", "pointerleave"] as const) button.addEventListener(end, stop);
  button.addEventListener("click", (e) => { if (times === 0 || e.detail === 0) press(false); times = 0; });
  button.addEventListener("contextmenu", (e) => { e.preventDefault(); });
  return button;
}
