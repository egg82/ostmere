// The jobs of the mix, one row each. One is open at a time and holds its share, − and +, what it does and the keys; a closed one says
// its share and its first store, and is one button. Idle time has the last row while there is any.
import { el, keyed, setText } from "../../../ui/dom";
import { moveRows, type Moves } from "../../../ui/handle/rows";
import type { ScreenContext } from "../../shell/screen";
import { hueOf } from "../bar";
import { change, type Line } from "./does";
import { partJobs } from "../job";
import { unsaid } from "../facts";
import { nudge } from "../nudge";
import { keyFace, KEYS, OUT, THIRD } from "../keys";
import { takesOut } from "../takeout";
import { keyOf, PERCENT, typed, WHOLE, type Ref } from "../shares";

export interface Row {
  ref: Ref; name: string; /** Its place on the bar. */ order: number; share: number; /** Its share in the whole percents it is said in. */ said: number;
  /** What that was as saved, where its share has changed and that differs. */ was: number | null;
  open: boolean; gone: boolean; finished: boolean; /** Nothing can take its share now. */ empty: boolean;
  /** All of them when open, the first when closed. */ lines: Line[];
  /** What it is short of, where it waits. */ waits: HTMLElement[];
}

export interface Hooks {
  open(r: Ref): void;
  /** One press of plus or minus; `going` says that it is the same press as the last. */
  nudge(r: Ref, way: 1 | -1, going: boolean): void;
  set(r: Ref, share: number): void;
  out(r: Ref): void;
  /** The job `key` takes the place of the job `to`. */
  move(key: string, to: string): void;
}

export interface Rows {
  readonly node: HTMLElement;
  /** The lines of stores that no row makes, which the page puts under what belongs to the rows. */
  readonly rest: HTMLElement;
  /** The jobs that have a part of the day, between the mix's rows and idle time. */
  readonly parts: ReturnType<typeof partJobs>;
  /** `idle` in whole percents. `rest` are lines of stores that no row makes. `town`: `townIdle`. */
  draw(rows: Row[], idle: number, rest: readonly Line[], label: string, town: number | null): void;
  /** Puts the keyboard on this one, or else on the first. */
  focus(r: Ref | null): void;
}

interface Made { node: HTMLElement; draw(row: Row): void; focus(): void }

export function shareRows(ctx: ScreenContext, on: Hooks): Rows {
  const node = el("section", "mix-rows");
  const jobs = el("ul", "mt-list"), after = el("ul", "mt-list"), stores = el("ul", "mt-list mt-falls");
  const idle = el("li", "mt plain idle");
  const idleName = el("span", "mt-tap"), idleShare = el("b");
  const idleRight = el("span", "mt-r"), parts = partJobs(ctx);
  // a town mix's set share that nothing set can take, apart from the part that isn't set
  const stood = el("li", "mt plain idle"), stoodName = el("span", "mt-tap idle-said"), stoodShare = el("b"), stoodRight = el("span", "mt-r");
  let made = new Map<string, Made>();
  idleRight.append(idleShare);
  idle.append(idleName, " ", idleRight);
  stoodRight.append(stoodShare);
  stood.append(stoodName, " ", stoodRight);
  node.append(jobs, parts.node, after);
  node.setAttribute("role", "group");
  const moves = moveRows({
    root: node,
    labels: () => ({ handle: ctx.word("row_handle"), up: ctx.word("rule_up"), down: ctx.word("rule_down") }),
    move: on.move,
    later: (run) => { ctx.press.whenOver(run); },
  });
  // Up and down go to the next row's button, or its plus where that one is open.
  jobs.addEventListener("keydown", (e) => {
    const way = e.key === "ArrowDown" ? 1 : e.key === "ArrowUp" ? -1 : 0;
    if (way === 0 || e.defaultPrevented || !(e.target instanceof HTMLButtonElement)) return;
    e.preventDefault();
    const rows = Array.from(jobs.children);
    const next = rows[rows.indexOf(e.target.closest("li.mt")!) + way];
    if (next instanceof HTMLElement) made.get(next.dataset["part"]!)!.focus();
  });

  const draw: Rows["draw"] = (rows, left, rest, label, town) => {
    if (moves.holds(() => { draw(rows, left, rest, label, town); })) return;
    node.setAttribute("aria-label", label);
    made = keyed(jobs, rows, (r) => keyOf(r.ref), made, (r) => shareRow(ctx, r.ref, on, moves));
    for (const r of rows) made.get(keyOf(r.ref))!.draw(r);
    setText(idleName, ctx.word(town === null ? "idle" : "town_open"));
    setText(idleShare, `${left}%`);
    setText(stoodName, ctx.word("idle"));
    setText(stoodShare, `${town ?? 0}%`);
    // with no mix, a job's line says what part of the day is spoken for, and the rest is the day's own
    const free = left > 0 && (rows.length > 0 || parts.node.childElementCount === 0);
    after.replaceChildren(...(free ? [idle] : []), ...(town ? [stood] : []));
    stores.replaceChildren(...rest.map(plain));
    stores.hidden = rest.length === 0;
    moves.drawn();
  };

  return {
    node,
    rest: stores,
    parts,
    draw,
    focus: (r) => { ((r && made.get(keyOf(r))) ?? [...made.values()][0])?.focus(); },
  };
}

function plain(line: Line): HTMLElement {
  const li = el("li", "mt plain"), left = el("span", "mt-tap"), right = el("span", "mt-r"), small = el("small"), under = el("small");
  small.append(...line.right);
  under.append(...line.under ?? []);
  if (line.name === undefined) left.append(...line.left);
  else left.append(line.name, under);
  right.append(small);
  li.append(left, " ", right);
  return li;
}

/** One thing the open row's job does. */
function said(line: Line): HTMLElement {
  const li = el("li"), a = el("span"), b = el("span");
  a.append(...line.left);
  b.append(...line.right);
  li.append(a, " ", b);
  return li;
}

/** The open row's line of keys, one button to each. */
function keysInto(keys: HTMLElement, ctx: ScreenContext, ref: Ref, on: Hooks): HTMLButtonElement[] {
  return KEYS.map((key) => {
    const b = el("button");
    b.type = "button";
    b.addEventListener("click", () => {
      if (key === OUT) { if (takesOut(ctx.press)) on.out(ref); }
      else on.set(ref, key === 33 ? THIRD : key * PERCENT);
    });
    keys.append(b);
    return b;
  });
}

function shareRow(ctx: ScreenContext, ref: Ref, on: Hooks, moves: Moves): Made {
  const node = el("li", "mt"), grip = moves.grip(node);
  const tap = el("button", "mt-tap"), name = el("span"), under = el("small"), right = el("span", "mt-r"), share = el("span"), rate = el("small"), chev = el("span", "mt-chev");
  const top = el("div", "mt-top"), title = el("span", "mt-name"), word = el("span"), was = el("small");
  const does = el("ul", "mt-does"), waits = el("div", "mt-waits"), keys = el("div", "mt-keys"), over = el("span", "tile-mark"), set = el("div", "mt-set");
  let at = 0, told = 0, open = false;
  const less = nudge("\u2212", "row-less", (going) => { on.nudge(ref, -1, going); return at > 0; });
  const more = nudge("+", "row-more", (going) => { on.nudge(ref, 1, going); return at < WHOLE; });
  const field = el("label", "row-field"), number = el("input", "row-share");
  const chosen = keysInto(keys, ctx, ref, on);
  tap.type = "button";
  tap.setAttribute("aria-expanded", "false");
  tap.addEventListener("click", () => { on.open(ref); });
  number.type = "text";
  number.inputMode = "decimal";
  number.autocomplete = "off";
  number.addEventListener("focus", () => { number.value = exact(at); number.select(); });
  number.addEventListener("change", () => {
    const to = typed(number.value);
    if (to !== null) on.set(ref, to);
  });
  number.addEventListener("blur", () => { number.value = String(told); });
  number.addEventListener("keydown", (e) => { if (e.key === "Enter") number.blur(); });
  chev.setAttribute("aria-hidden", "true");
  keys.setAttribute("role", "group");
  tap.append(name, " ", under);
  right.append(share, " ", rate);
  title.append(word, " ", was);
  field.append(number, el("span", "", "%"));
  set.append(less, field, more);
  top.append(title, set, over);
  node.append(grip.cell, tap, " ", right, chev, top, does, waits, keys, grip.menu);
  node.dataset["part"] = keyOf(ref);
  return {
    node,
    focus: () => { (open ? more : tap).focus(); },
    draw: (r) => {
      [at, told] = [r.share, r.said];
      grip.draw(keyOf(r.ref));
      open = r.open;
      node.className = `mt ${hueOf(r.order)}${r.open ? " open" : ""}${r.gone ? " gone" : ""}${r.finished && !r.gone ? " finished" : ""}${at === 0 ? " none" : ""}${r.waits.length > 0 ? " waits" : ""}`;
      tap.hidden = right.hidden = chev.hidden = r.open;
      top.hidden = does.hidden = keys.hidden = !r.open;
      waits.replaceChildren(...unsaid(r.waits, r.lines));
      const marks = r.gone ? [el("span", "tile-mark", ctx.word("retired"))] : r.finished ? [el("span", "tile-mark", ctx.word(r.empty ? "mix_finished_idle" : "mix_finished"))] : [];
      const before = r.was === null ? null : String(r.was);
      if (r.open) {
        setText(word, r.name);
        was.replaceChildren(...(before === null ? [] : [el("span", "", ctx.word("share_was", { n: before }))]), ...(r.gone ? marks : []));
        over.hidden = r.gone || !r.finished;
        setText(over, over.hidden ? "" : marks[0]!.textContent);
        does.replaceChildren(...r.lines.map(said));
        less.setAttribute("aria-label", ctx.word("less_share", { card: r.name }));
        more.setAttribute("aria-label", ctx.word("more_share", { card: r.name }));
        number.setAttribute("aria-label", ctx.word("type_share", { card: r.name }));
        keys.setAttribute("aria-label", ctx.word("type_share", { card: r.name }));
        less.setAttribute("aria-disabled", String(at === 0));
        more.setAttribute("aria-disabled", String(at === WHOLE));
        if (document.activeElement !== number) number.value = String(told);
        KEYS.forEach((key, i) => {
          keyFace(ctx, key, chosen[i]!);
          chosen[i]!.setAttribute("aria-pressed", String(key === 33 ? Math.abs(at - THIRD) <= 1 : at === key * PERCENT));
        });
      } else {
        const [first] = r.lines;
        setText(name, r.name);
        under.replaceChildren(...marks, ...(first?.left ?? []));
        share.replaceChildren(change(ctx, before, `${told}%`));
        rate.replaceChildren(...(first?.right ?? []));
      }
    },
  };
}

const exact = (share: number): string => String(share / PERCENT);
