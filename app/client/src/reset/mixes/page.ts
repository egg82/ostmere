// The mix page (SC37 to SC43): one person's day, the cards in their mix, and what an edit does, on one phone screen.
import { el } from "../../ui/dom";
import type { Wire } from "../../api/reset";
import { items } from "../shell/amounts";
import type { Action } from "../shell/actions";
import type { Screen, ScreenContext, View } from "../shell/screen";
import { whyNot } from "../work/tap";
import { dayBar } from "./bar";
import { shareDock } from "./dock";
import { Drafts, edited, stepped, undone, type Draft } from "./drafts";
import { effects } from "./effect";
import { nameOf } from "./facts";
import { Forecast } from "./forecast";
import { tileGrid, type Tile } from "./grid";
import { mixHead } from "./head";
import { offered, partsShown, type Showing } from "./offered";
import { idleOf, kept, keyOf, shareOf, withShare, type Ref } from "./shares";
import { conflict } from "./twice";

type Mix = Wire["Mix"];
type Day = Wire["Day"];
const HOUR = 3600;

export interface MixPage extends Screen {
  /** Opens on this person's day. */
  show(owner: string): void;
}

export function mixPage(ctx: ScreenContext, drafts: Drafts, close: () => void): MixPage {
  const node = el("main", "mix-page");
  const title = el("h1", "heard-only");
  const notice = el("p", "mix-notice");
  const said = el("p", "refused");
  const tools = el("div", "mix-tools");
  const back = el("button", "quiet-button");
  const add = el("button", "quiet-button");
  const saveNew = el("button", "quiet-button");
  const sharers = el("p", "mix-sharers");
  const body = el("div", "mix-body");
  const picked = new Map<string, string>();
  let view: View | null = null;
  let owner = "";
  let chosen: Ref | null = null;
  let showing: Showing = { kind: "mix" };
  let saving = false;

  const forecast = new Forecast(ctx.actions, redraw);
  const head = mixHead(ctx, {
    back: close, person: (id) => { show(id); }, undo: () => { change(undone(draft())); }, save: () => { void save(false); },
    mix: (id) => { picked.set(owner, id); restart(); },
  });
  const bar = dayBar(ctx);
  const grid = tileGrid(ctx, (r) => { chosen = r; redraw(); });
  const effect = effects(ctx, (store) => { look(showing.kind === "store" && showing.store === store ? { kind: "mix" } : { kind: "store", store }); });
  const dock = shareDock(ctx, (share, going) => { if (chosen) change(stepped(draft(), withShare(draft().now, chosen, share), going)); });
  const twice = conflict(ctx, { take: () => { drafts.drop(mixNow().mix); restart(); }, keep: () => { change({ ...draft(), from: mixNow().parts }); } });

  for (const b of [back, add, saveNew]) b.type = "button";
  back.addEventListener("click", () => { look({ kind: "mix" }); });
  add.addEventListener("click", () => { look({ kind: "add" }); });
  saveNew.addEventListener("click", () => { void save(true); });
  said.setAttribute("role", "status");
  tools.append(back, add, saveNew, sharers);
  body.append(notice, twice.node, grid.node, tools);
  node.append(title, head.node, bar.node, body, effect.node, said, dock.node);

  const dayNow = (): Day => view!.days.find((d) => d.owner === owner) ?? view!.days[0]!;
  const mixId = (): string | null => {
    const id = picked.get(owner) ?? dayNow().active;
    return view!.mixes.some((m) => m.mix === id) ? id : view!.mixes[0]?.mix ?? null;
  };
  const NONE: Mix = { mix: "", name: "", parts: [], retired: null };
  const mixNow = (): Mix => view!.mixes.find((m) => m.mix === mixId()) ?? NONE;
  const draft = (): Draft => drafts.of(mixNow().mix, mixNow().parts);

  function trying(): Action[] {
    const mix = mixNow();
    return [
      ...(edited(draft()) ? [{ kind: "save_mix", mix: mix.mix, parts: kept(draft().now) } as const] : []),
      ...(mix.mix !== "" && mix.mix !== dayNow().active ? [{ kind: "run_mix", owner, mix: mix.mix } as const] : []),
    ];
  }

  function change(next: Draft): void {
    drafts.keep(mixNow().mix, next);
    said.textContent = "";
    forecast.try(trying());
    redraw();
  }

  function restart(): void {
    chosen = null;
    showing = { kind: "mix" };
    said.textContent = "";
    forecast.try(trying());
    redraw();
  }

  function look(next: Showing): void {
    showing = next;
    const tiles = tilesNow();
    if (!tiles.some((t) => chosen && keyOf(t.ref) === keyOf(chosen))) chosen = tiles[0]?.ref ?? null;
    redraw();
    body.scrollTop = 0;
    grid.focus();
  }

  function show(id: string): void {
    owner = id;
    if (view) restart();
  }

  async function save(asNew: boolean): Promise<void> {
    if (saving) return;
    saving = true;
    redraw();
    const from = mixNow();
    const mix = asNew ? freeId(view!) : from.mix;
    const doing: Action[] = asNew ? [{ kind: "save_mix", mix, parts: kept(draft().now) }, { kind: "run_mix", owner, mix }] : trying();
    try {
      for (const action of doing) {
        const got = await ctx.actions.act(action);
        if (got) { said.textContent = whyNot(ctx, got); return; }
        if (action.kind === "save_mix") drafts.drop(from.mix);
      }
      picked.delete(owner);
    } catch {
      said.textContent = ctx.word("draft");
    } finally {
      saving = false;
      forecast.try(trying());
      redraw();
    }
  }

  function tilesNow(): Tile[] {
    const mix = mixNow();
    const parts = draft().now;
    const full = dayNow().running === mix.mix ? dayNow().full : [];
    return partsShown(view!, mix, parts, showing).map((ref) => {
      const at = parts.findIndex((p) => p.kind === ref.kind && (p.kind === "card" ? p.card : p.mix) === ref.id);
      const waste = ref.kind === "card" ? full.find((w) => w.card === ref.id) : undefined;
      return { ref, name: nameOf(view!, mix, ref), share: shareOf(parts, ref), order: at < 0 ? null : at, gone: mix.retired?.id === ref.id, full: waste ? wasteText(waste) : null };
    });
  }

  const wasteText = (w: Wire["Waste"]): string => `${ctx.word("store_full", { item: w.name })}, ${ctx.word("wasted", { n: items(w.wasted * HOUR), item: w.name })}`;

  function redraw(): void {
    if (!view) return;
    const [day, mix, now] = [dayNow(), mixNow(), draft()];
    const tiles = tilesNow();
    if (!chosen || !tiles.some((t) => keyOf(t.ref) === keyOf(chosen!))) chosen = tiles[0]?.ref ?? null;
    const mine = day.owner === view.days[0]?.owner;
    const gone = mix.retired !== null && (now.now.some((p) => p.kind === "mix" && p.share > 0) || shareOf(now.now, { kind: "card", id: mix.retired.id }) > 0);
    const elsewhere = drafts.elsewhere(mix.mix, mix.parts);
    const ways = trying();
    title.textContent = mine ? ctx.word("your_day") : ctx.word("day_of", { person: day.name });
    head.draw({
      people: view.days.map((d) => ({ id: d.owner, text: d.name })), owner: day.owner, mix: mix.mix, saving,
      mixes: view.mixes.map((m) => ({ id: m.mix, text: [m.name, ...(m.retired ? [ctx.word("retired")] : []), ...(drafts.has(m.mix) ? [ctx.word("draft")] : []),
        ...(m.mix === day.running && day.running !== day.active ? [ctx.word("now")] : [])].join(" \u00b7 ") })),
      undo: now.steps.length > 0, save: ways.length > 0 && kept(now.now).length > 0 && !elsewhere && !gone,
    });
    bar.draw({ view, bar: mine ? forecast.after?.bar ?? view.bar : null, parts: now.now, chosen: chosen && keyOf(chosen) });
    notice.textContent = gone ? ctx.word("retired_mix", { card: mix.retired!.name }) : "";
    notice.hidden = !gone;
    node.classList.toggle("cannot-run", gone);
    node.classList.toggle("roomy", tiles.length <= 12);
    twice.draw(elsewhere ? { saved: mix.parts, mine: now.now } : null);
    const store = showing.kind === "store" ? view.stores.find((s) => s.store === (showing as { store: string }).store) : undefined;
    const label = store ? ctx.word(tiles.length > 0 ? "makes" : "makes_none", { store: store.name }) : showing.kind === "add" ? ctx.word("add") : mix.name;
    grid.draw(tiles, chosen && keyOf(chosen), label);
    drawTools(label, offered(view, mix, now.now).length > 0, day, mix);
    effect.draw({ view, after: forecast.after, waiting: forecast.waiting, full: tiles.flatMap((t) => (t.full ? [t.full] : [])), limit: store?.store ?? null });
    if (forecast.refused) said.textContent = whyNot(ctx, forecast.refused);
    said.hidden = said.textContent === "";
    const on = chosen;
    dock.draw(on ? { name: nameOf(view, mix, on), share: shareOf(now.now, on), idle: idleOf(now.now) } : null);
  }

  function drawTools(label: string, more: boolean, day: Day, mix: Mix): void {
    const home = showing.kind === "mix";
    const others = view!.days.filter((d) => d.active === mix.mix && d.owner !== day.owner).map((d) => d.name);
    tools.classList.toggle("first", !home);
    back.textContent = `\u2039 ${label}`;
    back.setAttribute("aria-label", `${ctx.word("back")}, ${label}`);
    add.textContent = ctx.word("add");
    saveNew.textContent = ctx.word("save_new");
    back.hidden = home;
    add.hidden = !home || !more;
    saveNew.hidden = !home || kept(draft().now).length === 0;
    sharers.textContent = home && others.length > 0 ? [day.name, ...others].join(", ") : "";
    sharers.hidden = sharers.textContent === "";
  }

  return {
    node, show,
    draw: (next) => {
      const first = view === null || view.actions !== next.actions;
      view = next;
      if (!next.days.some((d) => d.owner === owner)) owner = next.days[0]?.owner ?? "";
      if (first) forecast.try(trying());
      redraw();
    },
  };
}

/** The page's own id for a new mix, one that no mix has. */
function freeId(view: View): string {
  let n = view.mixes.length + 1;
  while (view.mixes.some((m) => m.mix === `mix_${n}`)) n += 1;
  return `mix_${n}`;
}
