// "Next": what the player lined up for their hands, in order. A tap on a row shows the places, and a tap on a number moves it
// there; "Next mix" is at the foot. On a wide page it is one line over the cards, which its rows push down.
import { el, keyed, setText, tapFeedback } from "../../ui/dom";
import type { ScreenContext, View } from "../shell/screen";
import { wishes } from "../shell/turn/wishes";
import { Doing } from "../work/doing";
import { priceOf } from "../work/tile";
import { whenText } from "../work/facts";
import { goalWords, keysOf, placedKey, rowName, stays, withoutKey, type Row } from "./entries";
import { canPlan, queuePlan } from "./plan";

const HOUR = 3600;

interface Line { node: HTMLElement; draw(row: Row, at: number, view: View, open: boolean): void }
interface Press { open(at: number): void; out(at: number): void; place(at: number, to: number): void; store(id: string): void }

/** `inline`: under its own line, folded until that is pressed; else it is all there, in what the strip opens. `note` is said on
 * that line in Next's row of the rules. */
export interface QueueList {
  node: HTMLElement;
  draw(view: View, inline: boolean, note?: string): void;
  /** A tap in it is about to open something else: what it stands in gets out of the way. */
  leaving?: () => void;
}

/** `inRules`: Next's row of the Rules tab, whose line has the count, with no way to add to the list (SC75). */
export function queueList(ctx: ScreenContext, inRules = false): QueueList {
  const node = el("section", "tq-queue-list"), head = el("button", "tq-line"), body = el("div", "tq-body");
  const list = el("ol", "tq-rows"), foot = el("div", "tq-foot"), plan = queuePlan(ctx);
  const title = el("b"), first = el("span", "tq-first"), rest = el("span", "tq-n"), chev = el("span", "tq-chev");
  const doing = new Doing(ctx, () => { list.setAttribute("aria-busy", String(doing.busy)); });
  /** The rows whose take-out hasn't been answered: a second tap on one asks no more. */
  const going = new Set<string>();
  const wish = wishes(ctx.actions, doing, () => { going.clear(); });
  /** `keys` name the entries; `ids` their lines, since a row that is only read is built without buttons. */
  let lines = new Map<string, Line>(), keys: string[] = [], ids: string[] = [];
  let unfolded = false, picked: string | null = null, shown: { view: View; inline: boolean; note: string } | null = null;
  head.type = "button";
  head.append(title, " ", first, " ", rest, chev);
  foot.append(plan.node);
  body.append(list, foot);
  node.append(head, body, doing.said);
  const redraw = (): void => { if (shown) draw(shown.view, shown.inline, shown.note); };
  head.addEventListener("click", () => {
    tapFeedback();
    unfolded = !unfolded;
    redraw();
  });

  const press: Press = {
    open: (at) => {
      tapFeedback();
      picked = picked === keys[at] ? null : keys[at]!;
      redraw();
    },
    out: (at) => {
      tapFeedback();
      const key = keys[at]!;
      if (going.has(key)) return;
      going.add(key);
      wish(({ queued }) => withoutKey(queued, key));
    },
    store: (id) => {
      tapFeedback();
      made.leaving?.();
      ctx.goTo({ page: "store", id });
    },
    place: (at, to) => {
      if (!shown) return;
      picked = null;
      lines.get(ids[at]!)!.node.querySelector<HTMLElement>(".tq-pick")!.focus({ preventScroll: true });
      redraw();
      const key = keys[at]!;
      wish(({ queued }) => placedKey(queued, key, to));
    },
  };

  function draw(view: View, inline: boolean, note = ""): void {
    shown = { view, inline, note };
    doing.draw(view);
    plan.draw(view);
    const queued = view.queued;
    node.hidden = queued.length === 0 && !canPlan(view) && !(inRules && view.cards.some((c) => c.queue_as !== null));
    head.hidden = !inline;
    body.hidden = inline && !unfolded;
    foot.hidden = inRules || !canPlan(view);
    head.setAttribute("aria-expanded", String(unfolded));
    chev.classList.toggle("up", unfolded);
    setText(title, ctx.word("heading/queue"));
    setText(first, inRules ? note : unfolded || !queued[0] ? "" : [rowName(ctx, queued[0]), ...(waits(view, queued[0]) ? [ctx.word("full")] : [])].join(" "));
    setText(rest, inRules ? String(queued.length) : unfolded || queued.length < 2 ? "" : `+${queued.length - 1}`);
    const held = list.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
    keys = keysOf(queued);
    ids = queued.map((row, at) => (stays(row) ? `${keys[at]} day` : keys[at]!));
    lines = keyed(list, queued.map((row, at) => ({ row, at })), ({ at }) => ids[at]!, lines, ({ row }) => line(ctx, press, stays(row)));
    queued.forEach((row, at) => { lines.get(ids[at]!)!.draw(row, at, view, keys[at] === picked); });
    if (held?.isConnected && document.activeElement !== held) held.focus({ preventScroll: true });
    else if (held && !held.isConnected) list.querySelector<HTMLElement>("button.tq-pick")?.focus({ preventScroll: true });
  }

  const made: QueueList = { node, draw };
  return made;
}

/** Its job makes only what is full, so it is passed over until there is room. A tap entry is never passed over for that. */
const waits = (view: View, row: Row): boolean => row.kind === "run" && view.cards.some((c) => c.card === row.card && c.no_room);

/** What the row says under its name: that it is under way, then what ends it or how far it is. One that has the whole day says its
 * time left in place of that, as its card does. */
function facts(ctx: ScreenContext, row: Row, on: boolean, view: View): HTMLElement[] {
  const card = row.kind === "tap" ? view.cards.find((c) => c.card === row.card) : undefined;
  const said = on ? [el("span", "tq-on", (stays(row) && card && whenText(ctx, card)) || ctx.word("heading/under_way"))] : [];
  if (row.kind === "mix") said.push(el("span", "tq-until", ctx.word("queue_until", { mix: "", goal: goalWords(ctx, row.until) }).trim()));
  const retired = row.kind === "mix" ? view.mixes.find((m) => m.mix === row.mix)?.retired : null;
  if (retired) said.push(el("span", "tq-stopped", ctx.word("retired_heir", { card: retired.name, new: retired.heir.name })));
  if (row.kind === "run" && row.done_work > 0) said.push(el("span", "tq-done", `${ctx.word("amount", { n: hours(row.done_work, Math.floor), cap: hours(row.work, Math.ceil) })} ${ctx.word("many/hours")}`));
  if (row.kind === "tap" && card && card.stages.length > 1) said.push(el("span", "tq-stage", ctx.word("stage_of", { n: String(row.until_stages), all: String(card.stages.length) })));
  return said;
}

/** `read`: nothing on the row can be pressed, and where "Out" stands the room is left empty. */
function line(ctx: ScreenContext, press: Press, read: boolean): Line {
  const node = el("li", "tq-row"), pick = el(read ? "div" : "button", "tq-pick"), out = el(read ? "span" : "button", "tq-side"), places = el("span", "tq-places"), lacks = el("span", "tq-lacks");
  const number = el("i"), words = el("span", "tq-words"), name = el("span", "tq-name"), full = el("span", "tq-full"), small = el("small");
  let rows: readonly Row[] = [], at = 0, drawn = "";
  let keys = new Map<string, { node: HTMLElement }>(), short = new Map<string, { node: HTMLElement }>();
  for (const b of [pick, out]) if (!read) b.setAttribute("type", "button");
  places.setAttribute("role", "group");
  words.append(name, " ", full, small);
  pick.append(number, words);
  node.append(pick, out, lacks, places);
  if (!read) {
    pick.addEventListener("click", () => { press.open(at); });
    out.addEventListener("click", () => { press.out(at); });
  }

  const key = (to: number): { node: HTMLElement } => {
    const b = el("button", "tq-place", String(to + 1));
    b.type = "button";
    b.addEventListener("click", () => { press.place(at, to); });
    return { node: b };
  };
  const lack = (store: string): { node: HTMLElement } => {
    const b = el("button", "tq-lack");
    b.type = "button";
    b.addEventListener("click", () => { press.store(store); });
    return { node: b };
  };
  return {
    node,
    draw: (row, place, view, open) => {
      rows = view.queued;
      at = place;
      const on = view.queued_on === place, said = rowName(ctx, row);
      node.classList.toggle("on", on);
      node.classList.toggle("open", open && !read);
      if (!read) pick.setAttribute("aria-expanded", String(open));
      setText(number, String(place + 1));
      setText(name, row.name);
      full.hidden = !waits(view, row);
      setText(full, full.hidden ? "" : ctx.word("full"));
      const bits = facts(ctx, row, on, view), what = bits.map((b) => b.textContent).join("\n");
      if (what !== drawn) small.replaceChildren(...bits.flatMap((b) => [b, " "]));
      drawn = what;
      small.hidden = bits.length === 0;
      const lacked = row.kind === "mix" ? [] : row.lacks;
      short = keyed(lacks, lacked, (p) => p.store, short, (p) => lack(p.store));
      for (const p of lacked) short.get(p.store)!.node.replaceChildren(priceOf(ctx, view, p));
      lacks.hidden = lacked.length === 0;
      if (!read) {
        setText(out, ctx.word("queue_out"));
        out.setAttribute("aria-label", `${ctx.word("queue_out")}: ${said}`);
      }
      places.setAttribute("aria-label", said);
      places.hidden = !open || read;
      const taken = rows.findIndex(stays);
      keys = keyed(places, read ? [] : rows.map((_, i) => i).filter((i) => i !== taken), String, keys, (i) => key(i));
      for (const [i, k] of keys) k.node.setAttribute("aria-pressed", String(i === String(place)));
    },
  };
}

const hours = (work: number, round: (n: number) => number): string => String(round((work / HOUR) * 10) / 10);
