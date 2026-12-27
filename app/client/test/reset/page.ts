// The new game's page on payloads of fixtures/reset, against the fake DOM.
import { readdirSync, readFileSync } from "node:fs";
import type { Wire } from "../../src/api/reset";
import { Actions } from "../../src/reset/shell/actions";
import { Held } from "../../src/reset/shell/held";
import { Shell } from "../../src/reset/shell/shell";
import { fixtureAccount } from "../../fixtures/reset-account";
import { fixtureArt } from "../../fixtures/reset-art";
import type { AccountServer } from "../../src/reset/foot/device/account";
import { fixtureServer, type FixtureServer, type Payload } from "../../fixtures/reset-server";
import { FakeEvent, fakeDocument, install, type FakeEl } from "../fake-dom";

export const payload = <T extends Payload>(name: string): T => JSON.parse(readFileSync(`fixtures/reset/${name}.json`, "utf8")) as T;
/** The files under `dir` that end so, by their paths from it. */
export const filesIn = (dir: string, end: string): string[] =>
  readdirSync(dir).flatMap((f) => (f.endsWith(end) ? [f] : f.includes(".") ? [] : filesIn(`${dir}/${f}`, end).map((g) => `${f}/${g}`)));
export const wait = (ms = 0): Promise<void> => new Promise((done) => { setTimeout(done, ms); });
/** Waits for what is to appear, two seconds at most; the assertion after it says what didn't. */
export async function until(holds: () => boolean): Promise<void> {
  for (let n = 0; n < 400 && !holds(); n++) await wait(5);
}

/** A reply with the save it carries changed. */
export const changed = <T extends object>(got: T, change: (view: Wire["View"]) => Wire["View"]): T =>
  ("view" in got && got.view ? { ...got, view: change(got.view as Wire["View"]) } : got);

export interface Page {
  root: FakeEl;
  server: FixtureServer;
  /** Its calls are a test's to replace. */
  account: AccountServer;
  held: Held;
  actions: Actions;
  main(): FakeEl;
  rest(): FakeEl;
  lines(): FakeEl[];
}

/** What of a card's head is on screen is the test's to say. */
export const watching: { sees(...heads: FakeEl[]): void; on: ReadonlySet<FakeEl> }[] = [];
class Watch {
  private readonly on = new Set<FakeEl>();
  constructor(tell: (entries: { isIntersecting: boolean; intersectionRatio: number; target: FakeEl }[]) => void) {
    watching.push({ sees: (...targets) => { tell(targets.map((target) => ({ isIntersecting: true, intersectionRatio: 1, target }))); }, on: this.on });
  }
  observe(target: FakeEl): void { this.on.add(target); }   // the test calls sees()
  unobserve(target: FakeEl): void { this.on.delete(target); }
  disconnect(): void { this.on.clear(); }
}

/** The page once its first line is up. `change` may break the server first. */
export async function page(names: string[], change: (server: FixtureServer) => void = () => undefined, clock?: () => number): Promise<Page> {
  install();
  Object.assign(globalThis, { IntersectionObserver: Watch, getComputedStyle: () => ({ bottom: "0px" }) });
  Object.assign(window, { scrollTo: () => undefined, scrollBy: () => undefined });
  fakeDocument.body.replaceChildren();
  fakeDocument.forget();
  const made = document.createElement("div");
  document.body.append(made);
  const root = fakeDocument.body.children[0]!;
  const server = fixtureServer(names.map((n) => payload(n)), payload<Wire["Shown"]>("quiet"));
  change(server);
  const account = fixtureAccount();
  const held = new Held();
  const actions = new Actions(server, held);
  new Shell(made, held, actions, fixtureArt, server, account, [], clock);
  await actions.open();
  await wait(80);
  const one = (selector: string): FakeEl => {
    const found = root.querySelector(selector);
    if (!found) throw new Error(`nothing on screen is ${selector}`);
    return found;
  };
  return { root, server, account, held, actions, main: () => one(".main-button"), rest: () => one(".quiet-button"), lines: () => root.querySelectorAll(".said") };
}

/** The settings as a phone has them: the sheet, opened from the Book if it isn't up, and the row `id` pressed in it. */
export function openMore(root: FakeEl, id?: "feedback" | "reading" | "notify" | "device" | "credits"): FakeEl {
  if (!fakeDocument.body.querySelector(".sm-sheet")) pressMore(root);
  const sheet = fakeDocument.body.querySelector(".sm-sheet")!;
  if (id) sheet.querySelector(`.sm-${id}-row > .sm-head`)!.click();
  return sheet;
}
/** The Book's Settings button: it opens the sheet, and closes it again. The Book is turned to first if it isn't up. */
export function pressMore(root: FakeEl): void {
  if (!root.querySelector(".sm-more")) root.querySelector('.tab[data-tab="book"]')?.click();
  const button = root.querySelector(".sm-more");
  if (!button) throw new Error("nothing on screen is Settings");
  button.click();
}
/** The Stores tab, turned to. */
export function openStores(root: FakeEl): void {
  root.querySelector('.tab[data-tab="stores"]')!.click();
}

const rect = (left: number, top: number, width: number, height: number): FakeEl["rect"] => ({ left, top, width, height, right: left + width, bottom: top + height });
/** Nothing lays out here: gives what matches its place on the screen. */
export function set(p: Page, sel: string, left = 10, top = 100, width = 100, height = 40): void {
  const found = p.root.querySelectorAll(sel);
  if (found.length === 0) throw new Error(`nothing on screen is ${sel}`);
  for (const n of found) n.rect = rect(left, top, width, height);
}
export const noteBox = (): FakeEl => fakeDocument.body.querySelector(".note")!;
/** The lesson that is up, if one is. */
export const upNote = (): string | null => (noteBox().hidden ? null : noteBox().dataset["note"] ?? null);
/** A press somewhere that does nothing, after which the box is placed again. */
export async function pressed(): Promise<void> {
  noteBox().rect = rect(0, 0, 240, 60);
  fakeDocument.body.dispatchEvent(new FakeEvent("click"));
  await wait(5);
}

/** The card's sheet that is open: it stands beside the page's columns, whatever becomes of its tile. */
export function openSheetOf(p: Page): FakeEl {
  const open = p.root.querySelectorAll(".game > .card-sheet");
  if (open.length !== 1 || !open[0]!.modal) throw new Error(`${open.length} sheets stand open`);
  return open[0]!;
}

/** The page's picker whose button is `selector`: its button, its list, what it offers and what stands picked. */
export function pickerAt(p: Page, selector: string): { button: FakeEl; list: FakeEl; options: FakeEl[]; offered: string[]; value: string } {
  const button = p.root.querySelector(selector)!;
  const list = button.parentNode!.querySelector(".pick-list")!;
  const options = list.querySelectorAll(".pick-option");
  return { button, list, options, offered: options.map((o) => o.getAttribute("data-value")!), value: button.getAttribute("data-value")! };
}

/** Opens it and taps the option. */
export function choose(p: Page, selector: string, value: string): void {
  pickerAt(p, selector).button.click();
  pickerAt(p, selector).options.find((o) => o.getAttribute("data-value") === value)!.click();
}
