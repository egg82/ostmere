// The Rules tab on payloads of fixtures/reset: a server that keeps what it is sent, and the rows, sheets and marks as a person works them.
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { changed, page, wait, type Page } from "../page";

export type Rule = Wire["Day"]["rules"][number];
export type View = Wire["View"];
/** An item, in engine units. */
export const ITEM = 3_600_000;

/** The tab open. `change` sets the save it starts from, and what is sent is kept in it. */
export async function rulesPage(change: (view: View) => View = (v) => v, names = ["largest_mix"]): Promise<Page> {
  let kept: View | null = null;
  const p = await page(names, (server) => {
    const open = server.open.bind(server);
    server.open = async () => {
      const got = await open();
      return changed(got, (v) => structuredClone(kept ??= change(v)));
    };
    server.act = (body) => {
      server.asked.push(body);
      const a = body.action, was = kept!;
      kept = {
        ...was, actions: was.actions + 1,
        days: a.kind === "set_rules" ? was.days.map((d) => (d.owner === a.owner ? { ...d, rules: a.rules, under_next: a.under_next ?? d.under_next } : d)) : was.days,
        mixes: a.kind === "save_mix" ? [...was.mixes, { mix: a.mix, name: a.name!, parts: a.parts, retired: null }] : was.mixes,
      };
      return server.open();
    };
  });
  press(p.root.querySelector('.tab[data-tab="rules"]')!);
  await wait();
  return p;
}

/** The player's day with these rules, and nothing on or passed. */
export const withRules = (rules: Rule[], over: Partial<Wire["Day"]> = {}) => (v: View): View =>
  ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, rules, rule_on: null, passed: [], holding: [], ...over })) });
/** These stores have room for so many items, or with null no limit. */
export const withCaps = (caps: Record<string, number | null>) => (v: View): View =>
  ({ ...v, stores: v.stores.map((s) => (s.store in caps ? { ...s, cap: caps[s.store] === null ? null : caps[s.store]! * ITEM } : s)) });

export const press = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };
export const rows = (p: Page): FakeEl[] => p.root.querySelectorAll(".rule-row");
export function onScreen(node: FakeEl): boolean {
  for (let n: FakeEl | null = node; n; n = n.parentElement) if (n.hidden) return false;
  return true;
}
const says = (node: FakeEl): string => (onScreen(node) ? node.textContent : "");

/** A closed row: its number, what it waits on, its marks, what it runs, and why it is or isn't on. */
export function atRest(row: FakeEl): string[] {
  const rest = row.querySelector(".rule-line")!;
  const [mix, card] = rest.querySelector(".rule-run")!.children;
  return [says(rest.querySelector(".rule-n")!), says(rest.querySelector(".rule-waits")!), says(rest.querySelector("small")!),
    says(mix!.hidden ? card! : mix!), says(rest.querySelector(".rule-why")!)];
}
export const open = (row: FakeEl): void => { press(row.querySelector(".rule-tap")!); };

type Which = "when" | "use" | "and";
const sheet = (row: FakeEl, which: Which): FakeEl[] => row.querySelector(`.rule-${which}`)!.parentNode!.querySelectorAll(".mix-tile");
export const offered = (row: FakeEl, which: Which): string[] => sheet(row, which).map((t) => t.getAttribute("data-value")!);
export const picked = (row: FakeEl, which: Which): string => row.querySelector(`.rule-${which}`)!.getAttribute("data-value")!;
/** Opens the sheet and taps the tile. */
export function pick(row: FakeEl, which: Which, value: string): void {
  press(row.querySelector(`.rule-${which}`)!);
  press(sheet(row, which).find((t) => t.getAttribute("data-value") === value)!);
}

type Mark = "at" | "until";
export const mark = (row: FakeEl, which: Mark): FakeEl => row.querySelector(`.rule-mark-${which}`)!;
/** A mark as it is read: the number, the percent, and the unit with the ring. */
export function reads(row: FakeEl, which: Mark): string[] {
  const units = ["units", "share"].map((u) => mark(row, which).querySelector(`.rule-in-${u}`)!);
  return [...units.map(says), units[0]!.getAttribute("aria-pressed") === "true" ? "units" : "share"];
}
export const unit = (row: FakeEl, which: Mark, kind: "units" | "share"): void => { press(mark(row, which).querySelector(`.rule-in-${kind}`)!); };
export const nudge = (row: FakeEl, which: Mark, way: "less" | "more"): void => { press(mark(row, which).querySelector(`.level-${way}`)!); };
/** A tap on the kept unit, what is typed, and Enter. */
export function type(row: FakeEl, which: Mark, text: string): void {
  unit(row, which, reads(row, which)[2] as "units" | "share");
  const input = mark(row, which).querySelector(".rule-type")!;
  Object.assign(input, { value: text });
  input.dispatchEvent(Object.assign(new FakeEvent("keydown"), { key: "Enter" }));
}

/** What `doing` had the page send, once it has settled. */
export async function sent(p: Page, doing: () => void): Promise<unknown[]> {
  const before = p.server.asked.length;
  doing();
  await wait(20);
  return p.server.asked.slice(before).map((a) => a.action);
}
export const all = (rules: unknown[], owner = "player"): unknown => [{ kind: "set_rules", owner, rules }];
export const onStore = (store: string, over: boolean, at: object, until: object, name: string | null = null): Extract<Rule["when"], { kind: "store" }> =>
  ({ kind: "store", store, over, comes_on: at, lets_go: until, name }) as Extract<Rule["when"], { kind: "store" }>;
export const units = (n: number): object => ({ kind: "units", units: n * ITEM });
export const share = (percent: number): object => ({ kind: "share", share: percent * 100 });
