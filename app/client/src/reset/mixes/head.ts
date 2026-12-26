// The top line: back, whose day it is, the mix being edited, which opens the list of mixes, which mix is on, and who else uses this one.
import { el, setText } from "../../ui/dom";
import { listed } from "../shell/amounts";
import { picker, type Choice } from "../shell/pick/picker";
import type { ScreenContext, View } from "../shell/screen";
import { timeBar } from "../work/bar";
import { whenText } from "../work/facts";
import type { Drafts } from "./drafts";
import { named } from "./hands";
import { mixList } from "./list/list";

export interface HeadShown { view: View; people: Choice[]; owner: string; name: string; state: string; users: string[] }
export interface HeadHooks { back(): void; person(id: string): void; mix(owner: string, id: string): void }

/** The list hangs under the name on a wide page, and stands on the foot of a phone. */
function hang(head: HTMLElement, button: HTMLElement): (panel: HTMLElement) => void {
  return (panel) => {
    const wide = window.matchMedia("(min-width: 48rem)").matches;
    const by = button.getBoundingClientRect(), over = head.getBoundingClientRect();
    panel.style.top = wide ? `${by.bottom + 4}px` : "auto";
    panel.style.bottom = wide ? "auto" : "0";
    panel.style.left = wide ? `${over.left}px` : "0";
    panel.style.width = wide ? `${over.width}px` : "100%";
    panel.style.maxHeight = wide ? `${window.innerHeight - by.bottom - 8}px` : "calc(100dvh - 2.75rem)";
  };
}

export function mixHead(ctx: ScreenContext, drafts: Drafts, on: HeadHooks): { node: HTMLElement; draw(shown: HeadShown): void; shut(): void } {
  const node = el("header", "mix-head");
  const back = el("button", "quiet-button head-sign", "\u2039");
  const mix = el("button", "quiet-button mt-mix"), name = el("span", "th-name"), state = el("span", "mt-on"), users = el("p", "mt-users");
  back.type = mix.type = "button";
  back.addEventListener("click", on.back);
  mix.append(name, el("span", "tq-chev"));
  const person = personPick(ctx, on.person);
  const list = mixList(ctx, drafts, mix, { edit: on.mix, place: hang(node, mix), className: "tq-up mt-mixlist" });
  const job = theirJob(ctx);
  node.append(back, person.node, list.node, state, users, job.node, list.said);

  return {
    node,
    shut: list.shut,
    draw: (shown) => {
      back.setAttribute("aria-label", ctx.word("back"));
      person.draw(shown.people, shown.owner);
      named(ctx, mix, name, shown.name);
      setText(state, shown.state);
      users.hidden = shown.users.length === 0;
      setText(users, ctx.word("mix_users", { people: listed(shown.users) }));
      list.draw(shown.view, shown.owner);
      job.draw(shown.view, shown.owner);
    },
  };
}

const TICK_MS = 1000;

/** The job that has somebody else, with its time and its bar (SC78). The player's own stands on their strip. */
function theirJob(ctx: ScreenContext): { node: HTMLElement; draw(view: View, owner: string): void } {
  const node = el("div", "mt-job"), name = el("span", "mt-job-name"), when = el("span", "mt-job-when"), bar = timeBar(ctx);
  node.append(name, " ", when, bar.node);
  node.hidden = true;
  let shown: View | null = null, owner = "";
  const draw = (view: View, whose: string): void => {
    shown = view;
    owner = whose;
    const id = owner === view.days[0]?.owner ? null : view.days.find((d) => d.owner === owner)?.job;
    const card = view.cards.find((c) => c.card === id);
    node.hidden = !card;
    if (!card) return;
    setText(name, card.name);
    setText(when, whenText(ctx, card) ?? "");
    bar.draw(card, view);
  };
  const tick = (): void => {
    window.setTimeout(tick, TICK_MS);
    if (node.isConnected && shown) draw(shown, owner);
  };
  window.setTimeout(tick, TICK_MS);
  return { node, draw };
}

/** Whose day it is, and the others to turn to. */
export function personPick(ctx: ScreenContext, pick: (id: string) => void): { node: HTMLElement; draw(people: Choice[], owner: string): void } {
  const { node, draw } = picker("head-pick", pick);
  return { node, draw: (people, owner) => { draw(ctx.word("heading/people"), people, owner); node.hidden = people.length < 2; } };
}
