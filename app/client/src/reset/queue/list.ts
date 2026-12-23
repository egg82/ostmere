// "Next" on the work page: what the player lined up for their hands, in order. It is there only while something is in it.
import { el, keyed, setText, tapFeedback } from "../../ui/dom";
import type { Action } from "../shell/actions";
import type { ScreenContext, View } from "../shell/screen";
import { Doing } from "../work/doing";
import { moved, rowName, without, type Row } from "./entries";

const HOUR = 3600;

interface Line { node: HTMLElement; draw(row: Row, at: number, view: View): void }

export function queueList(ctx: ScreenContext): { node: HTMLElement; draw(view: View): void } {
  const node = el("section", "queue");
  const title = el("h2", "group-title");
  const list = el("ol", "queue-list");
  const doing = new Doing(ctx, () => { list.setAttribute("aria-busy", String(doing.busy)); });
  let lines = new Map<string, Line>();
  node.append(title, list, doing.said);

  const ask = (action: Action | null): void => {
    if (action === null) return;
    tapFeedback();
    void doing.ask(action);
  };

  return {
    node,
    draw: (view) => {
      doing.draw(view);
      node.hidden = view.queued.length === 0;
      if (node.hidden) return;
      setText(title, ctx.word("heading/queue"));
      const held = list.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
      const keys = keysOf(view.queued);
      lines = keyed(list, view.queued.map((row, at) => ({ row, at })), ({ at }) => keys[at]!, lines, () => line(ctx, ask));
      view.queued.forEach((row, at) => { lines.get(keys[at]!)!.draw(row, at, view); });
      if (held?.isConnected && document.activeElement !== held) held.focus({ preventScroll: true });
    },
  };
}

/** What each entry is, with a count where the same one is in the queue twice. */
function keysOf(rows: readonly Row[]): string[] {
  const seen = new Map<string, number>();
  return rows.map((r) => {
    const what = r.kind === "tap" ? `tap ${r.card} ${r.until_stages}` : r.kind === "run" ? `run ${r.card}` : `mix ${r.mix} ${JSON.stringify(r.until)}`;
    const n = (seen.get(what) ?? 0) + 1;
    seen.set(what, n);
    return `${what} ${n}`;
  });
}

function line(ctx: ScreenContext, ask: (action: Action | null) => void): Line {
  const node = el("li", "queue-row");
  const name = el("span", "queue-name");
  const facts = el("span", "queue-facts");
  const track = el("span", "queue-track");
  const fill = el("span", "queue-fill");
  let rows: readonly Row[] = [], at = 0;
  const button = (className: string, press: () => Action | null): HTMLButtonElement => {
    const b = el("button", `quiet-button ${className}`);
    b.type = "button";
    b.addEventListener("click", () => { if (b.getAttribute("aria-disabled") !== "true") ask(press()); });
    return b;
  };
  const up = button("queue-up", () => moved(rows, at, -1));
  const down = button("queue-down", () => moved(rows, at, 1));
  const out = button("queue-out", () => without(rows, at));
  const tools = el("span", "queue-tools");
  track.setAttribute("aria-hidden", "true");
  track.append(fill);
  tools.append(up, down, out);
  const words = el("span", "queue-words");
  words.append(name, facts);
  node.append(words, tools, track);
  return {
    node,
    draw: (row, place, view) => {
      rows = view.queued;
      at = place;
      const said = rowName(ctx, row);
      const on = view.queued_on === place;
      setText(name, said);
      node.classList.toggle("on", on);
      const bits = on ? [el("span", "queue-on", ctx.word("heading/under_way"))] : [];
      if (row.kind === "run") bits.push(el("span", "queue-done", `${ctx.word("amount", { n: hours(row.done_work, Math.floor), cap: hours(row.work, Math.ceil) })} ${ctx.word("many/hours")}`));
      const card = row.kind === "tap" ? view.cards.find((c) => c.card === row.card) : undefined;
      if (row.kind === "tap" && card && card.stages.length > 1) bits.push(el("span", "queue-stage", ctx.word("stage_of", { n: String(row.until_stages), all: String(card.stages.length) })));
      facts.replaceChildren(...bits.flatMap((b, i) => (i === 0 ? [b] : [" ", b])));
      track.hidden = row.kind !== "run";
      if (row.kind === "run") fill.style.width = `${row.work > 0 ? Math.min(100, (row.done_work / row.work) * 100) : 0}%`;
      setText(out, ctx.word("queue_remove"));
      out.setAttribute("aria-label", `${ctx.word("queue_remove")}: ${said}`);
      tools.classList.toggle("alone", rows.length === 1);
      for (const [b, word, end] of [[up, "queue_up", place === 0], [down, "queue_down", place === rows.length - 1]] as const) {
        b.setAttribute("aria-label", `${ctx.word(word)}: ${said}`);
        b.setAttribute("aria-disabled", String(end));
        b.hidden = rows.length === 1;
      }
    },
  };
}

const hours = (work: number, round: (n: number) => number): string => String(round((work / HOUR) * 10) / 10);
