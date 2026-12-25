// A minus or plus that goes on while it is held.
import { el } from "../../ui/dom";
import { heldWait } from "./shares";

/** Faster after a while (`going`: it is the same press as the last), until `press` says there is no further to go. A click with no press before it is a key's or a screen reader's. */
export function nudge(sign: string, className: string, press: (going: boolean) => boolean): HTMLButtonElement {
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
