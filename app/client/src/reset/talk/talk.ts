// What is said that is no news (SC48, SC49, ruling 612), in the strip under the picture. A reply comes at once. The nag and the chatter come a
// line at a press, two a visit at most, once the strip's newest line has been read.
// In one column that has no strip they are plain lines at the end of Tasks, and all look alike.
import { el } from "../../ui/dom";
import { phone, wide } from "../frame/scroll";
import { stopStep, type Strip } from "../frame/strip";
import { lineNode } from "../scene/saying";
import type { ScreenContext, View } from "../shell/screen";
import { covered, newestOn, shownWhole } from "./room";

type Line = View["talk"][number];

/** The most of the nag and the chatter in one visit. */
const DAILY = 2;

/** What the page says of a visit's talk, in order: the replies, and as much of the rest as one visit has. */
export function saidOf(view: View): Line[] {
  const daily = view.talk.filter((l) => !l.reply).slice(0, DAILY);
  return view.talk.filter((l) => l.reply || daily.includes(l));
}

export class Talk {
  /** The plain lines. */
  readonly node = el("div", "talk-end");
  /** The first step for a stopped mix, over them. */
  private readonly step = el("p", "stop-lesson");
  private drawn = "";
  private view: View | null = null;
  private telling = false;
  /** Said in the strip and still owed as far as the server has answered, and whether it has stood there in sight. */
  private readonly said = new Map<string, boolean>();
  /** Replies that would have pushed out what came with them, or were pushed out unseen: each waits for a press, as talk does. */
  private readonly late = new Set<string>();
  /** The strip's newest line that has been in sight. */
  private seen: Element | null = null;

  constructor(private readonly ctx: ScreenContext, private readonly strip: Strip) {
    this.node.hidden = true;
    // after what the press did
    document.addEventListener("click", () => { window.setTimeout(() => { this.next(); }, 0); });
    document.addEventListener("visibilitychange", () => { if (this.view && this.node.hidden) this.draw(this.view, this.telling); });
  }

  /** `telling`: a scene is up over the strip. */
  draw(view: View, telling: boolean): void {
    window.setTimeout(() => { this.look(); }, 0);   // once it is in the page
    this.view = view;
    this.telling = telling;
    for (const [id, seen] of this.said) {
      const owed = view.talk.find((l) => l.line === id && l.unheard);
      if (owed && (seen || this.strip.has(id))) continue;
      this.said.delete(id);
      if (owed?.reply) this.late.add(id);
    }
    for (const id of this.late) if (!view.talk.some((l) => l.line === id && l.unheard)) this.late.delete(id);
    const plain = !wide() && !phone() && view.opened === null;
    const step = plain ? stopStep(this.ctx, view) : "";
    this.node.hidden = !plain || (view.talk.length === 0 && step === "");
    if (plain) this.under(view, step);
    else {
      this.reply(view);
      this.report(view);
    }
  }

  private look(): void {
    const { node } = this.strip;
    if (!covered() && shownWhole(node)) this.seen = newestOn(node);
  }

  private reply(view: View): void {
    if (this.telling || !this.strip.standing()) return;
    const now: Line[] = [];
    for (const l of view.talk.filter((l) => l.reply && l.unheard && !this.said.has(l.line))) {
      if (this.late.size === 0 && this.strip.takes([...now, l])) now.push(l);
      else this.late.add(l.line);
    }
    for (const l of now) this.say(l);
  }

  private say(line: Line): void {
    this.strip.add(line);
    this.said.set(line.line, false);
    this.late.delete(line.line);
  }

  private under(view: View, step: string): void {
    const lines = saidOf(view), now = JSON.stringify([step, ...lines.map((l) => ({ ...l, unheard: null }))]);
    if (now !== this.drawn) {   // what the player is reading stays as it is
      this.drawn = now;
      this.step.textContent = step;
      this.node.replaceChildren(...(step ? [this.step] : []), ...lines.map((l) => lineNode(this.ctx, l, false)));
    }
    const first = step ? 1 : 0;
    this.ctx.sight.watch("talk", this.ctx.actions, new Map(lines.map((l, i) => [this.node.children[first + i]!, [l]])));
  }

  private next(): void {
    const { view, ctx, strip, seen } = this;
    this.look();
    if (!view || this.telling || view.scene || ctx.asking.current !== null || document.visibilityState === "hidden" || !strip.read() || covered() || !shownWhole(strip.node) || seen !== newestOn(strip.node)) return;
    const left = saidOf(view).filter((l) => l.unheard && !this.said.has(l.line)), line = left.find((l) => l.reply) ?? left[0];
    if (!line) return;
    this.say(line);
    this.look();
    this.report(view);
    ctx.turned();
  }

  /** Tells the server of those that have stood in the strip in sight, again if that didn't arrive. */
  private report(view: View): void {
    const { sight, actions } = this.ctx, said = view.talk.filter((l) => this.said.has(l.line));
    sight.report(actions, said.filter((l) => this.said.get(l.line)));
    const standing = said.filter((l) => !this.said.get(l.line) && this.strip.has(l.line));
    sight.watch("talk", actions, new Map([[this.strip.node, standing]]), () => { for (const l of standing) this.said.set(l.line, true); });
  }
}
