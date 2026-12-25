// What a store's row says and opens to (SC46): the waste added up over cards and days, an empty store that is drawn on, the sources adding
// up to the row's rate, a job that leads to the day it is done in, and a source without a card, which is a plain line.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { changed, page, payload, until, type Page } from "../page";

type View = Wire["View"];
const UNIT = 3600000;
const names = payload<Wire["Shown"]>("largest_mix").view.cards;
const nameOf = (id: string): string => names.find((c) => c.card === id)!.name;

const change = (got: View): View => {
  const view = structuredClone(got);
  const store = (id: string): Wire["Store"] => view.stores.find((s) => s.store === id)!;
  const [mine, theirs] = view.days;
  view.days = [mine!, theirs!];
  // the player does c01; the other does c00 and c01
  const part = view.mixes[0]!.parts.find((p) => p.kind === "card")!;
  const of = (card: string, share: number): typeof part => ({ ...part, card, share, name: nameOf(card), finished: false }) as typeof part;
  view.mixes = [{ ...view.mixes[0]!, mix: "m1", parts: [of("c00", 7500), of("c01", 2500)] }, { ...view.mixes[0]!, mix: "m2", parts: [of("c01", 10000)] }];
  Object.assign(mine!, { active: "m2", running: "m2", job: null, full: [] });
  Object.assign(theirs!, { active: "m1", running: "m1", job: null, full: [] });

  const fed = store("s01");
  fed.sources = [{ source: "c00", name: nameOf("c00"), rate: 1000 }, { source: "p01", name: nameOf("c01"), rate: -250 }, { source: "c01", name: nameOf("c01"), rate: 500 }];
  Object.assign(fed.now!, { rate: 1250, value: 10 * UNIT });

  const out = store("s03");
  Object.assign(out, { sources: [], wants: [{ source: "c00", name: nameOf("c00"), rate: -500 }], went_out: [], fills_at: null, empties_at: null });
  Object.assign(out.now!, { rate: 0, value: 0 });

  const full = store("s02");
  Object.assign(full, { sources: [], wants: [], fills_at: null, empties_at: null });
  Object.assign(full.now!, { rate: 0, value: full.cap!, limit: full.cap });
  const lost = (card: string, at: string, wasted: number) => ({ card, store: at, name: nameOf(card), one: null, wasted });
  mine!.full = [lost("c01", "s02", 100)];
  theirs!.full = [lost("c00", "s02", 200), lost("c01", "s02", 400), lost("c00", "s04", 800)];
  return view;
};

const up = async (): Promise<Page> => {
  const p = await page(["largest_mix"], (server) => {
    const open = server.open.bind(server);
    server.open = async () => changed(await open(), change);
  });
  p.root.querySelector('.head-tile[data-card="stores"]')!.click();
  return p;
};
const row = (p: Page, id: string): FakeEl => p.root.querySelector(`.stores-panel .store-row[data-store="${id}"]`)!;
const opened = (p: Page, id: string): FakeEl[] => {
  row(p, id).querySelector(".store-top")!.click();
  return row(p, id).querySelectorAll(".rate-source");
};
const says = (p: Page, id: string): string[] => [".store-lasts", ".store-rate"].map((s) => row(p, id).querySelector(s)!.textContent);

let p = await up();
assert.deepEqual(says(p, "s02"), ["", "0.7 an hour wasted"], "over both days and both cards, and no other store's");
assert.deepEqual(says(p, "s03"), ["empty", ""], "drawn on and standing still, it says empty alone");
assert.deepEqual(opened(p, "s03").map((l) => l.querySelector(".source-rate")!.textContent), ["\u22120.5"], "with what would take from it");

const lines = opened(p, "s01");
assert.equal(says(p, "s01")[1], "+1.3 an hour", "one place, the sum of 1, 0.5 and \u22120.25 rounded for show");
const [theirs, mine, plain] = lines as [FakeEl, FakeEl, FakeEl];
assert.deepEqual([theirs, mine, plain].map((l) => l.textContent), [`${nameOf("c00")} 75% +1`, `${nameOf("c01")} 100% +0.5`, `${nameOf("c01")} \u22120.3`],
  "a job has its share, the player's own day's; a source that is no card has a name and a figure");
assert.equal(plain.querySelector("button"), null, "and is a plain line, whatever it is called");

/** Presses the job: whose day the editor is on, the row that has the keyboard, and that day's rows. */
const led = async (line: FakeEl): Promise<[string, string, string[]]> => {
  line.querySelector("button")!.click();
  await until(() => fakeDocument.activeElement?.closest("[data-part]") != null);
  return [p.root.querySelector(".mix-page h1")!.textContent, fakeDocument.activeElement!.closest("[data-part]")!.dataset["part"]!, p.root.querySelectorAll(".mix-page .mt-list [data-part]").map((n) => n.dataset["part"]!)];
};
const other = p.held.view!.days[1]!.name;
assert.deepEqual(await led(theirs), [`${other}'s day`, "card:c00", ["card:c00", "card:c01"]], "a job only the other does leads to their day");
p = await up();
assert.deepEqual(await led(opened(p, "s01")[1]!), ["Your day", "card:c01", ["card:c01"]], "one both do leads to the player's own");

// an old mix keeps a share for a job that goes on by itself: no hands are on it, so it is a plain line with no percent
p = await page(["largest_mix"], (server) => {
  const open = server.open.bind(server);
  server.open = async () => changed(await open(), (v) => { const got = change(v); got.cards = got.cards.map((c) => (c.card === "c00" ? { ...c, mixable: false } : c)); return got; });
});
p.root.querySelector('.head-tile[data-card="stores"]')!.click();
const alone = opened(p, "s01").find((l) => l.textContent.startsWith(nameOf("c00")))!;
assert.equal(alone.textContent, `${nameOf("c00")} +1`);
assert.equal(alone.querySelector("button"), null);
