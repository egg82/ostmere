// A row of "More" and what it opens to: the row is its own button, and what is in it says how it stands while it is shut.
import { el, setText } from "../../../ui/dom";

export interface Row { node: HTMLElement; head: HTMLButtonElement; body: HTMLElement; draw(name: string, state: string): void; set(open: boolean): void }

export function row(className: string, press: () => void): Row {
  const node = el("section", `sm-row ${className}`), head = el("button", "sm-head"), body = el("div", "sm-body");
  const name = el("span"), state = el("span", "sm-state"), chevron = el("span", "sm-chev");
  head.type = "button";
  chevron.setAttribute("aria-hidden", "true");
  head.append(name, state, chevron);
  head.setAttribute("aria-expanded", "false");
  head.addEventListener("click", press);
  body.hidden = true;
  node.append(head, body);
  return {
    node, head, body,
    draw: (says, how) => { setText(name, says); setText(state, how); },
    set: (open) => { node.classList.toggle("open", open); head.setAttribute("aria-expanded", String(open)); body.hidden = !open; },
  };
}

export function button(className: string, press: () => void): HTMLButtonElement {
  const node = el("button", className);
  node.type = "button";
  node.addEventListener("click", press);
  return node;
}
