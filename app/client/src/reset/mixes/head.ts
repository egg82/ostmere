// The top line: back, whose day it is, the mix being edited, which opens the list of mixes, which mix is on, and who else uses this one.
import { el, setText } from "../../ui/dom";
import { idleSaid } from "../places/idle";
import { listed } from "../shell/amounts";
import { picker, type Choice } from "../shell/pick/picker";
import type { ScreenContext, View } from "../shell/screen";
import type { Drafts } from "./drafts";
import { named } from "./hands";
import { MOST } from "../work/who";
import { face } from "../scene/face";
import { shared } from "./facts";
import { wholeJob } from "./job";
import { NEW_TOWN } from "./editor/town";
import { mixList } from "./list/list";
import { closes } from "../sound/press";

export interface HeadShown { view: View; people: Choice[]; owner: string; mix: string; name: string; state: string; users: string[] }
export interface HeadHooks { back(): void; person(id: string): void; crew(id: string): void; mix(owner: string, id: string): void; town(owner: string): void }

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
  const mix = el("button", "quiet-button mt-mix"), name = el("span", "th-name"), state = el("span", "mt-on"), users = el("p", "mt-users"), idle = el("p", "mt-idle idle-said"), has = el("span", "mt-r mt-has");
  const crowd = dayFaces(ctx);
  back.type = mix.type = "button";
  closes(back);
  back.addEventListener("click", on.back);
  mix.append(name, el("span", "tq-chev"));
  const person = personPick(ctx, on.person);
  const list = mixList(ctx, drafts, mix, { edit: on.mix, town: on.town, place: hang(node, mix), className: "tq-up mt-mixlist" });
  const job = wholeJob(ctx);
  const crew = el("button", "quiet-button mt-crew");
  let crews = "";
  crew.type = "button";
  crew.addEventListener("click", () => { on.crew(crews); });
  node.append(back, person.node, list.node, crowd.node, has, crew, state, idle, users, job.node, list.said);

  return {
    node,
    shut: list.shut,
    draw: (shown) => {
      back.setAttribute("aria-label", ctx.word("back"));
      person.draw(shown.people, shown.owner);
      named(ctx, mix, name, shown.name);
      setText(state, shown.state);
      const day = shown.view.days.find((d) => d.owner === shown.owner);
      idle.hidden = !((day?.stands_idle || day?.day_off) && day.running === shown.mix);
      idle.classList.toggle("idle-said", !day?.day_off);
      setText(idle, idle.hidden ? "" : day?.day_off ? ctx.word("off_short") : idleSaid(ctx, shown.view, day));
      const stopped = shown.view.mixes.some((m) => m.mix === shown.mix && m.retired !== null);
      const part = day?.running === shown.mix && day.job === null && !stopped ? day.mix_has : null;   // "after {job}" is no 0%
      has.hidden = part === null;
      setText(has, part === null ? "" : `${shared(part)}%`);
      const by = shown.view.days.find((d) => d.owner === day?.crew_has);
      crews = by?.owner ?? "";
      crew.hidden = !by;
      setText(crew, by ? ctx.word("with_crew", { crew: by.name }) : "");
      users.hidden = shown.users.length === 0;
      setText(users, ctx.word("mix_users", { people: listed(shown.users) }));
      list.node.hidden = shown.owner === NEW_TOWN;   // a town mix that isn't made has no other mix to turn to
      list.draw(shown.view, shown.owner);
      crowd.draw(shown.view, day?.kind === "town_mix" ? day : undefined);
      job.draw(shown.view, shown.owner);
    },
  };
}

/** A day's people under its name (SC84): a few faces and then how many more. */
export function dayFaces(ctx: ScreenContext): { node: HTMLElement; draw(view: View, day: View["days"][number] | undefined): void } {
  const node = el("p", "mt-faces");
  let drawn = "";
  return {
    node,
    draw: (view, day) => {
      const on = day?.person_ids.flatMap((id) => view.people.find((p) => p.person === id) ?? []) ?? [];
      node.hidden = on.length === 0;
      const what = JSON.stringify(on.map((p) => [p.person, p.face, p.name]));
      if (what === drawn) return;
      drawn = what;
      const shown = on.slice(0, MOST), more = on.length - shown.length;
      node.replaceChildren(...shown.map((p) => face(ctx.art, p.person, p.face, p.name)), el("span", "heard-only", shown.map((p) => p.name).join(", ")));
      if (more === 0) return;
      const sign = el("span", "", `+${more}`);
      sign.setAttribute("aria-hidden", "true");
      node.append(sign, el("span", "heard-only", `${ctx.word("more")}: ${more}`));
    },
  };
}

/** Whose day it is, and the others to turn to. */
export function personPick(ctx: ScreenContext, pick: (id: string) => void): { node: HTMLElement; draw(people: Choice[], owner: string): void } {
  const { node, draw } = picker("head-pick", pick);
  return { node, draw: (people, owner) => { draw(ctx.word("heading/people"), people, owner); node.hidden = people.length < 2; } };
}
