// A choice of one from a list that the page draws itself, since a browser draws a native select's open list its own way. A button
// shows what is picked, under its label; the list takes the keys a select takes, and stays up while the view is drawn again.
import { el, keyed, setText, tapFeedback } from "../../../ui/dom";
import { popup } from "./popup";

export interface Choice { id: string; text: string }

export interface Picker {
  /** The label, the button and the list. It takes no room of its own: the button stands where the picker is put. */
  node: HTMLElement;
  button: HTMLButtonElement;
  draw(label: string, choices: readonly Choice[], value: string): void;
}

/** Letters typed within this of each other are one search. */
const TYPED_MS = 700;
const EDGE = 4;

let made = 0;

/** As wide as its button at least, on the side of it with more room, so upward from the foot, and never past the screen. */
function place(list: HTMLElement, button: HTMLElement): void {
  list.style.left = "0px";   // where it last stood would narrow it as it is measured
  const by = button.getBoundingClientRect(), tall = list.scrollHeight + list.offsetHeight - list.clientHeight;
  const under = window.innerHeight - by.bottom - EDGE, over = by.top - EDGE;
  const down = under >= over;
  const height = Math.min(tall, down ? under : over);
  list.style.minWidth = `${Math.min(by.width, window.innerWidth - 2 * EDGE)}px`;
  list.style.maxHeight = `${height}px`;
  list.style.top = `${down ? by.bottom : by.top - height}px`;
  list.style.left = `${Math.max(EDGE, Math.min(by.left, window.innerWidth - list.getBoundingClientRect().width - EDGE))}px`;
}

/** The picker's elements, named to each other. */
function parts(className: string, says: string) {
  const id = `pick-${++made}`;
  const node = el("span", "own-pick"), label = el("label", says), button = el("button", `pick-button ${className}`);
  const shown = el("span", "pick-value"), list = el("span", "pick-list");
  button.type = "button";
  button.setAttribute("id", id);
  label.setAttribute("id", `${id}-label`);
  label.setAttribute("for", id);
  shown.setAttribute("id", `${id}-value`);
  list.setAttribute("id", `${id}-list`);
  list.setAttribute("role", "listbox");
  list.setAttribute("aria-labelledby", `${id}-label`);
  button.setAttribute("aria-haspopup", "listbox");
  button.setAttribute("aria-controls", `${id}-list`);
  button.setAttribute("aria-labelledby", `${id}-label ${id}-value`);
  button.append(shown);
  node.append(label, button, list);
  return { node, label, button, shown, list };
}

interface Listed {
  /** The names, in the list's order, and where the focus is among them (-1: nowhere). */
  names(): string[];
  current(): number;
  at(i: number): void;
  choose(i: number): void;
  close(): void;
}

/** The keys a select's open list takes, typing the first letters of a name among them. */
function keys(list: HTMLElement, on: Listed): void {
  let typed = "", forget = 0;
  /** The next one from where the search stands whose name starts so. A letter typed again goes on to the next. */
  const search = (letter: string): void => {
    window.clearTimeout(forget);
    forget = window.setTimeout(() => { typed = ""; }, TYPED_MS);
    typed += letter.toLowerCase();
    const names = on.names(), again = [...typed].every((c) => c === typed[0]);
    const from = on.current() + (again ? 1 : 0), want = again ? typed[0]! : typed;
    const found = names.map((_, i) => (from + i) % names.length).find((i) => names[i]!.toLowerCase().startsWith(want));
    if (found !== undefined) on.at(found);
  };
  list.addEventListener("keydown", (e) => {
    const { key, ctrlKey, metaKey, altKey } = e as KeyboardEvent;
    if (ctrlKey || metaKey || altKey) return;
    if (key === "Tab") { on.close(); return; }   // the focus then goes on from the button
    const moves: Record<string, number> = { ArrowDown: on.current() + 1, ArrowUp: on.current() - 1, Home: 0, End: on.names().length - 1 };
    const to = moves[key];
    if (to !== undefined) on.at(to);
    else if (key === "Enter" || (key === " " && typed === "")) on.choose(on.current());
    else if (key.length === 1) search(key);
    else return;
    e.preventDefault();
    e.stopPropagation();
  });
}

export function picker(className: string, picked: (value: string) => void, says = "heard-only"): Picker {
  const { node, label, button, shown, list } = parts(className, says);
  let options = new Map<string, { node: HTMLElement }>();
  let all: readonly Choice[] = [], value = "";
  const over = popup(node, button, list, () => place(list, button));

  const at = (i: number): void => {
    const to = options.get(all[Math.max(0, Math.min(i, all.length - 1))]!.id)!.node;
    to.focus();
    to.scrollIntoView({ block: "nearest" });
  };
  const current = (): number => all.findIndex((c) => options.get(c.id)!.node === document.activeElement);
  const close = (): void => { over.shut(); button.focus(); };
  const choose = (to: string): void => {
    tapFeedback();
    close();
    if (to === value) return;
    show(to);
    picked(to);
  };
  const open = (): void => {
    if (all.length === 0) return;
    over.show();
    at(all.findIndex((c) => c.id === value));
  };
  button.addEventListener("click", () => {
    tapFeedback();
    if (over.open) close();
    else open();
  });
  button.addEventListener("keydown", (e) => {
    const { key } = e as KeyboardEvent;
    if (over.open || (key !== "ArrowDown" && key !== "ArrowUp")) return;
    e.preventDefault();
    open();
  });
  keys(list, { names: () => all.map((c) => c.text), current, at, choose: (i) => { options.get(all[i]!.id)!.node.click(); }, close });

  function show(to: string): void {
    value = to;
    button.setAttribute("data-value", to);
    setText(shown, all.find((c) => c.id === to)?.text ?? "");
    for (const [key, row] of options) row.node.setAttribute("aria-selected", String(key === to));
  }

  function option(c: Choice): { node: HTMLElement } {
    const row = el("span", "pick-option");
    row.setAttribute("role", "option");
    row.setAttribute("tabindex", "-1");
    row.setAttribute("data-value", c.id);
    row.addEventListener("click", () => { choose(c.id); });
    return { node: row };
  }

  return {
    node,
    button,
    draw: (says, choices, to) => {
      const held = current();
      all = choices;
      options = keyed(list, [...choices], (c) => c.id, options, option);
      for (const c of choices) setText(options.get(c.id)!.node, c.text);
      setText(label, says);
      show(to);
      if (!over.open) return;
      if (button.hidden || all.length === 0) over.shut();
      else {
        if (held >= 0 && current() < 0) at(held);
        over.follow();
      }
    },
  };
}
