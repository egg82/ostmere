// "Next": what the player lined up for their hands, in order. A row is moved by its ≡ (ui/handle); "Next mix" is at the foot. On a wide page it is one line over the cards, which its rows push down.
import { bringIntoView, el, keyed, setText, tapFeedback } from "../../ui/dom";
import { moveRows, type Moves } from "../../ui/handle/rows";
import type { ScreenContext, View } from "../shell/screen";
import { wishes } from "../shell/turn/wishes";
import { reasonOf } from "../shell/refusal";
import { hurtNow } from "../party/hurt";
import { Doing } from "../work/doing";
import { counted, tileTime } from "../shell/clock";
import { priceOf } from "../work/tile";
import { begun, byLoad, whenText } from "../work/facts";
import { afterRound, afterRule, fixedRows, goalWords, ruleAhead, keysOf, movedKey, oneOff, onlyRead, rowName, stays, steppedKey, waiting, waitingIn, type Row } from "./entries";
import { bareNext, nextStands } from "./plan";
import { opens } from "../sound/press";


interface Line { node: HTMLElement; draw(row: Row, at: number, view: View, key: string): void }
/** A double click's usual longest: a second press so soon after a row went is still meant for that row, not for the one that took its place. */
const TWICE_MS = 500;
interface Press { out(at: number): void; go(page: "store" | "card", id: string): void }

const HOUR = 3600;

/** `inline`: under its own line, folded until that is pressed; else it is all there, in what the strip opens. `note` is said on
 * that line in Next's row of the rules. */
export interface QueueList {
  node: HTMLElement;
  /** Unfolds at that job's first entry, which gets the keyboard. */
  bring(card: string): void;
  draw(view: View, inline: boolean, note?: string): void;
  /** A tap in it is about to open something else: what it stands in gets out of the way. */
  leaving?: () => void;
}

/** `inRules`: Next's row of the Rules tab, whose line has the count (SC75). */
export function queueList(ctx: ScreenContext, inRules = false): QueueList {
  const node = el("section", "tq-queue-list"), head = el("button", "tq-line"), body = el("div", "tq-body");
  const list = el("ol", "tq-rows");
  const title = el("b"), first = el("span", "tq-first"), rest = el("span", "tq-n"), chev = el("span", "tq-chev");
  const doing = new Doing(ctx, () => { list.setAttribute("aria-busy", String(doing.busy)); });
  const wish = wishes(ctx.actions, doing);
  /** The row that a press took the last of, and when. */
  let gone = { at: -1, key: "", when: -Infinity };
  /** `keys` name the entries; `ids` their lines, since a row that is only read is built without buttons. */
  let lines = new Map<string, Line>(), keys: string[] = [], ids: string[] = [];
  let unfolded = false, shown: { view: View; inline: boolean; note: string } | null = null;
  head.type = "button";
  head.append(title, " ", first, " ", rest, chev);
  body.append(list);
  node.append(head, body, doing.said);
  const redraw = (): void => { if (shown) draw(shown.view, shown.inline, shown.note); };
  head.addEventListener("click", () => {
    tapFeedback();
    unfolded = !unfolded;
    redraw();
  });

  const moves = moveRows({
    root: node,
    labels: () => ({ handle: ctx.word("row_handle"), up: ctx.word("rule_up"), down: ctx.word("rule_down") }),
    move: (key, to) => { wish(({ queued, queued_on }) => movedKey(queued, queued_on, key, to)); },
    step: (key, way) => { wish(({ queued, queued_on }) => steppedKey(queued, queued_on, key, way)); },
    later: (run) => { ctx.press.whenOver(run); },
  });

  const press: Press = {
    out: (at) => {
      tapFeedback();
      const key = keys[at]!, row = shown!.view.queued[at]!, left = waiting(row, shown!.view.queued_on === at);
      if (left <= 0 || at === gone.at && key !== gone.key && ctx.press.now() - gone.when < TWICE_MS) return;
      if (left === 1) gone = { at, key, when: ctx.press.now() };
      wish(({ queued, queued_on }) => oneOff(queued, queued_on, key));
    },
    go: (page, id) => {
      tapFeedback();
      made.leaving?.();
      ctx.goTo({ page, id, open: page === "card" });
    },
  };

  function draw(view: View, inline: boolean, note = ""): void {
    shown = { view, inline, note };
    if (moves.holds(redraw)) return;
    doing.draw();
    const queued = view.queued;
    node.hidden = !nextStands(view);
    const bare = bareNext(view);
    unfolded &&= !bare;
    head.hidden = !inline;
    body.hidden = inline && !unfolded;
    head.setAttribute("aria-expanded", String(unfolded));
    chev.classList.toggle("up", unfolded);
    chev.hidden = bare;
    setText(title, ctx.word("heading/queue"));
    const words = inRules ? [note, String(waitingIn(view) || "")] : closedLine(ctx, view, unfolded);
    [first, rest].forEach((part, i) => { setText(part, words[i]!); });
    const held = list.contains(document.activeElement) ? document.activeElement as HTMLElement : null;
    keys = keysOf(queued);
    const fixed = fixedRows(queued, view.queued_on), read = queued.map((row, at) => onlyRead(row, view.queued_on === at));
    ids = queued.map((_, at) => `${keys[at]}${read[at] ? " read" : ""}${fixed.has(at) ? " stays" : ""}${isReady(queued[at]!) ? " ready" : ""}`);
    lines = keyed(list, queued.map((row, at) => ({ row, at })), ({ at }) => ids[at]!, lines, ({ at }) => line(ctx, press, moves, read[at]!, fixed.has(at), isReady(queued[at]!)));
    queued.forEach((row, at) => { lines.get(ids[at]!)!.draw(row, at, view, keys[at]!); });
    moves.drawn();
    if (held?.isConnected && document.activeElement !== held) held.focus({ preventScroll: true });
    else if (held && !held.isConnected) list.querySelector<HTMLElement>("button.tq-side")?.focus({ preventScroll: true });
  }

  const bring = (card: string): void => { unfolded = true; redraw(); reach(lines.get(ids[shown?.view.queued.findIndex((row) => "card" in row && row.card === card) ?? -1] ?? "")?.node); };
  const made: QueueList = { node, draw, bring };
  return made;
}

/** The row is brought on screen and has the keyboard. */
function reach(row: HTMLElement | undefined): void {
  if (!row) return;
  row.tabIndex = -1;
  row.focus({ preventScroll: true });
  bringIntoView(document, row);
}

/** The closed line: the first entry that waits, and how much else does. */
function closedLine(ctx: ScreenContext, view: View, open: boolean): [string, string] {
  const queued = view.queued, at = queued.findIndex((row, i) => !(row.kind === "mix" && view.queued_on === i) && waiting(row, view.queued_on === i) > 0);
  const next = queued[at], on = view.queued_on === at;
  if (open || !next) return ["", ""];
  const others = waitingIn(view) - waiting(next, on);
  return [[rowName(ctx, next, on), ...(waits(view, next) ? [ctx.word("full")] : []), ...unfelt(ctx, view, next, on), ...after(ctx, view, next, at)].join(" "), others ? `+${others}` : ""];
}

/** Its job makes only what is full, so it is passed over until there is room. A tap entry that takes hands is never passed over for that. */
const waits = (view: View, row: Row): boolean => "card" in row && view.cards.some((c) => c.card === row.card && c.no_room && (row.kind === "run" || byLoad(c)));

/** Its job meets a need that nobody has: the reason its tile gives. Not of the one under way. */
function unfelt(ctx: ScreenContext, view: View, row: Row, on: boolean): string[] {
  const job = row.kind === "mix" ? row.job : row.kind === "hours" ? null : row.card;
  const block = on ? null : view.cards.find((c) => c.card === job)?.blocked;
  const said = block?.unfelt ? reasonOf(ctx, block) : null;
  return said ? [said] : [];
}

/** The one before the rules goes after the round in hand, so it says whose that is (914). While a rule has the hands, the first of the
 *  others names the rule, which they all wait behind (1023). A load needs no hands and waits behind none. */
function after(ctx: ScreenContext, view: View, row: Row, at: number): string[] {
  if (hurtNow(ctx, view, "player") !== null) return [];
  const job = afterRound(row), rule = ruleAhead(view.days[0]);
  if (job !== null || rule === null) return job === null ? [] : [ctx.word("rule_after", { job })];
  const first = view.queued.findIndex((r, i) => i !== view.queued_on && afterRound(r) === null && !loads(view, r) && waiting(r, false) > 0);
  return view.queued_can && at === first ? [afterRule(ctx, rule)] : [];
}

/** A trip of the player's own that has all it takes and waits for their press. */
const isReady = (row: Row): boolean => row.kind === "tap" && row.ready;

const loads = (view: View, row: Row): boolean => "card" in row && view.cards.some((c) => c.card === row.card && byLoad(c));

/** Nobody works on it: the player is out, on a job that isn't this row's. The server still holds its place. */
const left = (view: View, row: Row): boolean => view.away_on !== null && !("card" in row && row.card === view.away_on);

/** What the row says under its name: that it is under way, then what ends it or how far it is. One that has the whole day, or whose
 * load lies there, says its time left in place of that, as its card does. An answer's hours say how many are left (SC81). */
function facts(ctx: ScreenContext, row: Row, on: boolean, view: View, at: number): HTMLElement[] {
  const card = row.kind === "tap" ? view.cards.find((c) => c.card === row.card) : undefined;
  const load = row.kind === "tap" && row.left_s !== null ? tileTime(row.left_s) : null;
  const said = on && !left(view, row) || load ? [el("span", "tq-on", load ?? ((stays(row) && card && whenText(ctx, card)) || ctx.word("heading/under_way")))] : [];
  said.push(...after(ctx, view, row, at).map((words) => el("span", "tq-after", words)));
  if ((row.kind === "hours" ? row.done_work === 0 : row.kind === "tap" && row.answered && !(card && begun(view, card))) && !on) said.push(el("span", "tq-picked", ctx.word("picked_row")));
  if (isReady(row)) said.push(el("span", "tq-on", ctx.word("queue_ready")));
  if (row.kind === "tap" && row.starts_at !== null && row.back_at !== null) {
    said.push(el("span", "tq-on", ctx.word("starts_in", { t: counted(row.starts_at - ctx.now()) })), el("span", "tq-done", ctx.word("out_until", { t: counted(row.back_at - ctx.now()) })));
  }
  if (row.kind === "mix") said.push(el("span", "tq-until", ctx.word("queue_until", { mix: "", goal: goalWords(ctx, row.until) }).trim()));
  if (row.kind === "hours") said.push(el("span", "tq-done", ctx.word("hands_left", { t: tileTime(row.work - row.done_work) })));
  const retired = row.kind === "mix" ? view.mixes.find((m) => m.mix === row.mix)?.retired : null;
  if (retired) said.push(el("span", "tq-stopped", ctx.word("retired_heir", { card: retired.name, new: retired.heir.name })));
  if ("held" in row && row.held !== null) said.push(el("span", "tq-stopped", row.held));
  said.push(...unfelt(ctx, view, row, on).map((words) => el("span", "tq-stopped", words)));
  const gone = row.kind === "run" && (on || row.done_work > 0) ? howFar(ctx, row) : null;
  if (gone) said.push(el("span", "tq-done", gone));
  if (row.kind === "tap" && card && card.stages.length > 1) said.push(el("span", "tq-stage", ctx.word("stage_of", { n: String(card.stage), all: String(card.stages.length) })));
  return said;
}

/** A round of minutes says what is left of it as a time, and the name how many more there are (SC23, SC81); one of many hours, its hours of work. */
function howFar(ctx: ScreenContext, row: Extract<Row, { kind: "run" }>): string | null {
  if (row.work > HOUR) return `${ctx.word("amount", { n: hours(row.done_work, Math.floor), cap: hours(row.work, Math.ceil) })} ${ctx.word("many/hours")}`;
  return row.left_s === null ? null : tileTime(row.left_s);
}

/** `read`: nothing of it can be taken out, and where "Remove" stands the room is left empty. `fixed`: it has no handle. `ready`: a press of it opens its card. */
function line(ctx: ScreenContext, press: Press, moves: Moves, read: boolean, fixed: boolean, ready: boolean): Line {
  const node = el("li", "tq-row"), pick = el("div", "tq-pick"), out = el(read ? "span" : "button", "tq-side"), lacks = el("span", "tq-lacks"), grip = moves.grip(node);
  const words = el(ready ? "button" : "span", "tq-words"), name = el("span", "tq-name"), full = el("span", "tq-full"), small = el("small");
  let at = 0, card = "", drawn = "";
  let short = new Map<string, { node: HTMLElement }>();
  words.append(name, " ", full, small);
  pick.append(words);
  node.append(grip.cell, pick, out, lacks, grip.menu);
  if (!read) {
    out.setAttribute("type", "button");
    out.addEventListener("click", () => { press.out(at); });
  }

  if (ready) {
    words.setAttribute("type", "button");
    opens(words);
    words.addEventListener("click", () => { press.go("card", card); });
  }

  const lack = (store: string): { node: HTMLElement } => {
    const b = el("button", "tq-lack");
    b.type = "button";
    opens(b);
    b.addEventListener("click", () => { press.go("store", store); });
    return { node: b };
  };
  return {
    node,
    draw: (row, place, view, key) => {
      at = place;
      if (row.kind === "tap") card = row.card;
      grip.draw(fixed ? null : key);
      const on = view.queued_on === place, said = rowName(ctx, row, on);
      node.classList.toggle("on", on && !left(view, row));
      setText(name, row.kind === "mix" ? row.name : said);
      full.hidden = !waits(view, row);
      setText(full, full.hidden ? "" : ctx.word("full"));
      const bits = facts(ctx, row, on, view, place), what = bits.map((b) => b.textContent).join("\n");
      if (what !== drawn) small.replaceChildren(...bits.flatMap((b) => [b, " "]));
      drawn = what;
      small.hidden = bits.length === 0;
      node.classList.toggle("stopped", row.kind === "mix" && row.cant_start || bits.some((b) => b.className === "tq-stopped"));
      const why = shortOf(ctx, view, row);
      short = keyed(lacks, why, (p) => p.store, short, (p) => lack(p.store));
      for (const p of why) short.get(p.store)!.node.replaceChildren(p.says());
      lacks.hidden = why.length === 0;
      if (!read) {
        setText(out, ctx.word("queue_out"));
        out.setAttribute("aria-label", `${ctx.word("queue_out")}: ${said}`);
      }
    },
  };
}

/** What the row lacks, as its card prints it, or else each store that is kept for an entry above it (SC23). */
function shortOf(ctx: ScreenContext, view: View, row: Row): { store: string; says(): Node }[] {
  if (row.kind === "hours") return [];
  const kept = row.kind === "mix" ? [] : row.kept_stores.map((k) => ({ store: k.kept_store.id, says: () => el("span", "tq-kept", ctx.word("kept_for", { store: k.kept_store.name, card: k.kept_for.name })) }));
  return [...row.lacks.map((p) => ({ store: p.store, says: () => priceOf(ctx, view, p) })), ...kept];
}

const hours = (work: number, round: (n: number) => number): string => String(round((work / HOUR) * 10) / 10);
