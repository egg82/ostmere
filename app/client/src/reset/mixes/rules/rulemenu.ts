// A rule's one handle, and the small menu it opens: move up, move down, delete. One is open at a time; Escape, Back, the handle and a tap elsewhere shut it.
import { Layer } from "../../../ui/back";
import { el, setText, tapFeedback } from "../../../ui/dom";
import type { ScreenContext } from "../../shell/screen";
import type { RuleShown } from "./rulerow";
import { moved, type Rule } from "./ruleset";

export interface RuleMenu { node: HTMLElement; draw(ctx: ScreenContext): void; shut(): void }

/** Under the handle, or above it where there is no room, and never past an edge of the screen. */
function place(menu: HTMLElement, handle: HTMLElement): void {
  const by = handle.getBoundingClientRect(), { width, height } = menu.getBoundingClientRect();
  const top = by.bottom + height <= window.innerHeight ? by.bottom : by.top - height;
  menu.style.top = `${Math.max(0, Math.min(top, window.innerHeight - height))}px`;
  menu.style.left = `${Math.max(0, by.right - width)}px`;
}

/** The menu over the whole page, going with its handle as the page scrolls. */
function overPage(menu: HTMLElement, handle: HTMLElement): { open(): void; shut(): void } {
  const follow = (): void => { place(menu, handle); };
  menu.hidden = true;
  menu.setAttribute("popover", "manual");
  return {
    open: () => {
      menu.hidden = false;
      menu.showPopover();
      follow();
      document.addEventListener("scroll", follow, true);
      window.addEventListener("resize", follow);
    },
    shut: () => {
      menu.hidePopover();
      menu.hidden = true;
      document.removeEventListener("scroll", follow, true);
      window.removeEventListener("resize", follow);
    },
  };
}

export function ruleMenu(shown: () => RuleShown, send: (rules: Rule[], focus?: number, onHandle?: boolean) => void): RuleMenu {
  const node = el("div", "rule-tools");
  const handle = el("button", "quiet-button rule-handle");
  const menu = el("div", "rule-menu");
  const item = (className: string, press: () => Rule[] | null, focus: () => number, onHandle: boolean): HTMLButtonElement => {
    const b = el("button", `quiet-button ${className}`);
    b.type = "button";
    b.addEventListener("click", () => {
      const next = b.getAttribute("aria-disabled") === "true" ? null : press();
      if (!next) return;
      const to = focus();
      tapFeedback();
      shut();
      handle.focus();
      send(next, to, onHandle);
    });
    return b;
  };
  const up = item("rule-up", () => moved(shown().rules, shown().at, -1), () => shown().at - 1, true);
  const down = item("rule-down", () => moved(shown().rules, shown().at, 1), () => shown().at + 1, true);
  const out = item("rule-out", () => shown().rules.filter((_, i) => i !== shown().at), () => shown().at, false);
  const elsewhere = (e: Event): void => {
    const to = e.target as Element;
    if (node.contains(to)) return;
    shut();
    // What takes the focus itself keeps it.
    if (e.type === "click" && !to.closest("button, input, select, a")) handle.focus();
  };
  const back = new Layer(() => { shut(); handle.focus(); });
  const over = overPage(menu, handle);
  function shut(): void {
    if (menu.hidden) return;
    over.shut();
    handle.setAttribute("aria-expanded", "false");
    document.removeEventListener("click", elsewhere, true);
    document.removeEventListener("focusin", elsewhere, true);
    back.set(false);
  }
  handle.type = "button";
  handle.setAttribute("aria-expanded", "false");
  handle.addEventListener("click", () => {
    tapFeedback();
    if (!menu.hidden) { shut(); handle.focus(); return; }
    over.open();
    handle.setAttribute("aria-expanded", "true");
    document.addEventListener("click", elsewhere, true);
    document.addEventListener("focusin", elsewhere, true);
    back.set(true);
    [up, down, out].find((b) => b.getAttribute("aria-disabled") !== "true")!.focus();
  });
  node.addEventListener("keydown", (e) => {
    if ((e as KeyboardEvent).key !== "Escape" || menu.hidden) return;
    e.preventDefault();
    e.stopPropagation();
    shut();
    handle.focus();
  });
  menu.append(up, down, out);
  node.append(handle, menu);

  return {
    node,
    shut,
    draw: (ctx) => {
      const { rules, at, line } = shown();
      handle.setAttribute("aria-label", `${ctx.word("edit")}: ${line}`);
      for (const [b, word, end] of [[up, "rule_up", at === 0], [down, "rule_down", at === rules.length - 1], [out, "delete_rule", false]] as const) {
        setText(b, ctx.word(word));
        b.setAttribute("aria-label", `${ctx.word(word)}: ${line}`);
        b.setAttribute("aria-disabled", String(end));
      }
    },
  };
}
