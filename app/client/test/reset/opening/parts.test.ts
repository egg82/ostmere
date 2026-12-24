// In the opening the page draws only the parts that have opened, and one that opens moves nothing from under the player (View.opened).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { page, payload, type Page, pressed, set, upNote } from "../page";

type View = Wire["View"];
const base = payload<Wire["Shown"]>("first_day").view;
const storeId = base.stores[0]!.store;
const own = base.days[0]!;
const other = { ...own, owner: "n43", name: "n43" };
const goal = { text: base.goal!.text, links: [{ to: "store" as const, id: storeId, words: "w" }], tallies: [] };
const note = { note: "nt1", line: "nt1", text: "t", links: [], beside: { to: "store" as const, id: storeId, words: "w" } };
const held: View = { ...base, days: [own, other], goal, notes: [note], orders: [], mixes: [] };
const at = (parts: string[] | null, more: Partial<View> = {}): View =>
  ({ ...held, ...more, opened: parts && { open_parts: parts as ("mix" | "ledger" | "book")[], open_skills: [] } });

const take = (p: Page, view: View): void => { p.held.take({ kind: "view", view }); };
const up = (p: Page, s: string): boolean => p.root.querySelectorAll(s).some((n: FakeEl) => {
  for (let x: FakeEl | null = n; x; x = x.parent) if (x.hidden) return false;
  return true;
});
const seen = (p: Page) => ({
  mix: up(p, ".to-day"), stores: up(p, '.head-tile[data-card="stores"]'), book: up(p, '.tab[data-tab="book"]'),
  way: up(p, ".goal-line.goes"),
});
/** The note in the one box: by the stores' tile, and on the home screen while there are no stores yet. */
const noted = async (at: ".head-tiles" | ".home-notes"): Promise<void> => {
  for (const n of p.root.querySelectorAll(".head-tiles, .home-notes")) n.rect = { left: 0, top: 0, width: 0, height: 0, right: 0, bottom: 0 };
  set(p, at, 10, 100, 340, at === ".home-notes" ? 0 : 40);
  await pressed();
  assert.equal(upNote(), "nt1", `no note by ${at}`);
};

const p = await page(["quiet"]);
take(p, at([]));
assert.deepEqual(seen(p), { mix: false, stores: false, book: false, way: false }, "nothing open");
await noted(".home-notes");
assert.ok(up(p, '.tab[data-tab="work"]') && up(p, '.tab[data-tab="town"]'));
take(p, at(["mix"]));
assert.deepEqual(seen(p), { mix: true, stores: false, book: false, way: false }, "the mix alone");
await noted(".home-notes");
take(p, at(["mix", "ledger"]));
assert.deepEqual(seen(p), { mix: true, stores: true, book: false, way: true }, "the mix and the ledger");
await noted(".head-tiles");
take(p, at(["mix", "ledger", "book"]));
assert.ok(seen(p).book);
take(p, at(null));
assert.deepEqual(seen(p), { mix: true, stores: true, book: true, way: true }, "the opening is over");
await noted(".head-tiles");

// as today's page: once there is a mix or a rule, the mix is in
take(p, at([], { mixes: base.mixes }));
assert.ok(seen(p).mix);

// the others' days on the town's page come with the mix
p.root.querySelector('.tab[data-tab="town"]')!.click();
take(p, at([]));
assert.ok(!up(p, ".to-person"));
take(p, at(["mix"]));
assert.ok(up(p, ".to-person"));

// a part that opens above what is on screen: the page goes down by as much, and is made longer where it is too short for that
for (const [room, long] of [[1000, ""], [18, "842px"]] as const) {
  const q = await page(["quiet"]);
  take(q, at([]));
  const moved: number[] = [];
  let scrolled = 0, opened = false;
  const { style } = fakeDocument.body;
  style["minHeight"] = "";
  Object.assign(document, { documentElement: { scrollHeight: 800, style: { setProperty: () => undefined } } });
  Object.assign(window, { scrollBy: (_: number, y: number) => { const by = Math.min(y, (style["minHeight"] ? 1000 : room) - scrolled); scrolled += by; moved.push(by); } });
  const leaf = q.root.querySelectorAll(".work-card *").find((n: FakeEl) => n.children.length === 0)!;
  leaf.getBoundingClientRect = () => {
    const top = (opened ? 260 : 200) - scrolled;
    opened = true;
    return { left: 0, right: 10, width: 10, top, bottom: top + 20, height: 20 };
  };
  take(q, at(["mix"]));
  assert.equal(scrolled, 60);
  assert.equal(style["minHeight"], long);
  const times = moved.length;
  take(q, at(["mix"]));
  assert.equal(moved.length, times, "nothing opened");
}
