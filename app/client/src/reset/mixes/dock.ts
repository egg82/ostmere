// The one place a share is set: minus, the number, plus, and a slider, under the thumb and beside what the edit does.
import { el, setText } from "../../ui/dom";
import type { ScreenContext } from "../shell/screen";
import { percent } from "./facts";
import { nudged, STEP, typed } from "./shares";

const HOLD_MS = 450, AGAIN_MS = 90;

export interface DockShown { name: string; share: number; idle: number }

/** `set` gets a share in basis points; `going` says it is the same press or drag as the last. */
export function shareDock(ctx: ScreenContext, set: (share: number, going: boolean) => void): { node: HTMLElement; draw(shown: DockShown | null): void } {
  const node = el("section", "mix-dock");
  const top = el("p", "dock-top");
  const name = el("span", "dock-name");
  const idle = el("span", "dock-idle");
  const row = el("div", "dock-row");
  const field = el("label", "dock-field");
  const number = el("input", "dock-number");
  const slider = el("input", "dock-slider");
  let shown: DockShown | null = null;
  let sliding = false;
  const nudge = (way: 1 | -1, going: boolean): void => { if (shown) set(nudged(shown.share, way), going); };
  const less = pressed("\u2212", (going) => { nudge(-1, going); });
  const more = pressed("+", (going) => { nudge(1, going); });
  number.type = "text";
  number.inputMode = "decimal";
  number.autocomplete = "off";
  slider.type = "range";
  slider.min = "0";
  slider.max = "100";
  slider.step = "1";
  number.addEventListener("focus", () => { number.select(); });
  number.addEventListener("change", () => {
    const share = typed(number.value);
    if (share !== null) set(share, false);
    if (shown) number.value = exact(shown.share);
  });
  number.addEventListener("keydown", (e) => { if (e.key === "Enter") number.blur(); });
  slider.addEventListener("input", () => { set(Number(slider.value) * STEP, sliding); sliding = true; });
  slider.addEventListener("change", () => { sliding = false; });
  field.append(number, el("span", "", "%"));
  top.append(name, " ", idle);
  row.append(less, field, more, slider);
  node.append(top, row);

  function draw(next: DockShown | null): void {
    shown = next;
    node.hidden = next === null;
    if (!next) return;
    setText(name, next.name);
    setText(idle, `${ctx.word("idle")} ${percent(next.idle)}%`);
    less.setAttribute("aria-label", ctx.word("less_share", { card: next.name }));
    more.setAttribute("aria-label", ctx.word("more_share", { card: next.name }));
    less.setAttribute("aria-disabled", String(next.share === 0));
    more.setAttribute("aria-disabled", String(next.idle === 0));
    for (const input of [number, slider]) input.setAttribute("aria-label", ctx.word("type_share", { card: next.name }));
    if (document.activeElement !== number) number.value = exact(next.share);
    slider.value = String(Math.round(next.share / STEP));
    slider.setAttribute("aria-valuetext", `${exact(next.share)}%`);
    slider.style.setProperty("--at", `${next.share / STEP}%`);
    slider.style.setProperty("--most", `${(next.share + next.idle) / STEP}%`);
  }
  return { node, draw };
}

const exact = (share: number): string => String(share / STEP);

/** A button that goes on while it is held. A click with no press before it is a key's or a screen reader's. */
function pressed(sign: string, press: (going: boolean) => void): HTMLButtonElement {
  const button = el("button", "quiet-button dock-nudge", sign);
  let timer = 0, held = false;
  button.type = "button";
  const again = (): void => { press(held); held = true; timer = window.setTimeout(again, AGAIN_MS); };
  const stop = (): void => { window.clearTimeout(timer); };
  button.addEventListener("pointerdown", () => { held = false; timer = window.setTimeout(again, HOLD_MS); });
  for (const end of ["pointerup", "pointercancel", "pointerleave"] as const) button.addEventListener(end, stop);
  button.addEventListener("click", (e) => { if (!held || e.detail === 0) press(false); held = false; });
  button.addEventListener("contextmenu", (e) => { e.preventDefault(); });
  return button;
}
