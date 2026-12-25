// The goal line on answers shaped as the server gives them: a view with no landings, and a preview of the mix as saved set against
// the edit's own (SC40). What was cut short is never said to be never, and a store that is steady or falling has its line.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { changed, page, wait, type Page } from "../../page";
import { all, button, nudge, one, press } from "./helpers";

const HOUR = 3600;
const asked: Wire["PreviewRequest"][] = [];
/** Seconds from the town's time, or never, and whether the preview went all the way. */
interface Side { in: number | null; whole: boolean; looked?: number }
let saved: Side = { in: 3 * HOUR, whole: true }, edit: Side = { in: 2 * HOUR, whole: true };

const up = async (): Promise<Page> => {
  const p = await page(["mixes/small", "mixes/small_after"], (server) => {
    const opened = server.open.bind(server), preview = server.preview.bind(server);
    server.open = async () => changed(await opened(), (v) => {
      const like = v.stores.find((s) => s.now)!;
      const extra = [["fall", -2], ["still", 0]].map(([id, rate]) => ({ ...like, store: id as string, name: id as string, fills_at: null, empties_at: rate ? v.at + 2 * HOUR : null, untimed: false, split: [], sources: [], now: { ...like.now!, rate: rate as number, at: v.at, items: 4 } }));
      return { ...v, landings: [], stores: [...v.stores, ...extra] };
    });
    server.preview = async (request) => {
      asked.push(request);
      const got = await preview(request) as Wire["Preview"], at = got.until_at;
      const side = request.as_saved ? saved : edit;
      const now = view.at;
      const short = view.stores.find((s) => s.now)!;
      return { ...got, whole: side.whole, until_at: now + (side.looked ?? 14 * 24 * HOUR), landings: [{ card: "goal", name: "Goal", lands_at: side.in === null ? null : now + side.in, short_of: { id: short.store, name: short.name } }],
        stores_after: [...got.stores_after, { store: "fall", rate: -2, fills_at: null, empties_at: at + 2 * HOUR }, { store: "still", rate: 0, fills_at: null, empties_at: null }] };
    };
  });
  view = (await p.server.open() as Wire["Shown"]).view;
  press(all(p, ".th-edit")[0]!);
  await wait(200);
  return p;
};
let view: Wire["View"];
const goal = (p: Page): string | null => (one(p, ".mt-goal").hidden ? null : one(p, ".mt-goal").textContent);
const ofSaved = (): number => asked.filter((r) => r.as_saved).length;

// opened on the mix that is on: one question, about the mix as saved, with nothing to try
let p = await up();
assert.deepEqual(asked.map((r) => [r.as_saved, r.trying]), [[true, []]]);
assert.equal(goal(p), null, "nothing is edited");

nudge(p, 0, "more");
await wait(200);
assert.ok(/^Goal .+ in now 3 .+ after 2 hours$/.test(goal(p)!));
assert.equal(one(p, ".mt-short").hidden, false);

// ten edits ask about the edit, never again about the mix as saved; an act does ask again
for (let i = 0; i < 10; i += 1) { nudge(p, 0, i % 2 ? "more" : "less"); await wait(10); }
await wait(200);
assert.equal(ofSaved(), 1);
assert.ok(asked.length > 2);

// a falling store has its time under its name and its rate at the right; a steady one says so and no nought
const plain = all(p, "li.mt.plain").find((n) => n.querySelector(".mt-tap")!.textContent.startsWith("fall"))!;
assert.ok(/^empty in /.test(plain.querySelector(".mt-tap")!.querySelector("small")!.textContent));
assert.ok(/an hour$/.test(plain.querySelector(".mt-r")!.textContent));
if (one(p, ".mt-stores").hidden === false) press(one(p, ".mt-stores"));
const stills = all(p, "li.mt.plain").filter((n) => n.querySelector(".mt-tap")!.textContent.startsWith("still"));
for (const n of stills) assert.ok(!/0 an hour/.test(n.textContent));

press(button(p, "Save"));
await wait(300);
assert.equal(ofSaved(), 2);

// "never" is said only of a preview that looked all the way; past a cut one's reach the line says how far it looked
const said = async (was: Side, now: Side): Promise<string | null> => {
  saved = was;
  edit = now;
  p = await up();
  nudge(p, 0, "more");
  await wait(200);
  return goal(p);
};
const DAY = 24 * HOUR;
const cut = (looked: number, lands: number | null = null): Side => ({ in: lands, whole: false, looked });
const all3: Side = { in: 3 * HOUR, whole: true };
assert.ok(/never/.test((await said(all3, { in: null, whole: true }))!));
assert.ok(/after over 6 days$/.test((await said(all3, cut(6 * DAY + 5 * HOUR)))!));
assert.ok(/after over 1 day$/.test((await said(all3, cut(47 * HOUR)))!));
assert.ok(/after over 23 hours$/.test((await said(all3, cut(23.5 * HOUR)))!));
assert.ok(/after over 1 hour$/.test((await said(all3, cut(1.5 * HOUR)))!));
assert.equal(await said(all3, cut(0)), null, "it reached nothing");
assert.equal(await said(all3, cut(HOUR / 2)), null, "not an hour to say");
assert.ok(/never/.test((await said({ in: null, whole: true }, { in: 2 * HOUR, whole: true }))!));
const sooner = (await said(cut(50 * HOUR), cut(50 * HOUR, 2 * HOUR)))!;
assert.ok(/over 2 days .+ after in 2 hours$/.test(sooner));
assert.ok(!/never/.test(sooner));
assert.ok(/over 6 days .+ after in 12 days$/.test((await said(cut(6 * DAY + HOUR), { in: 12 * DAY, whole: true }))!));
for (const reach of [4, 6]) {
  const past = (await said(cut(6 * DAY + HOUR), cut(reach * DAY + HOUR)))!;
  assert.ok(past.endsWith(`over ${reach} days`) && !/after/.test(past), `past both: it stays, and says no move (${past})`);
}
assert.equal(await said(cut(0), cut(50 * HOUR, 2 * HOUR)), null, "the saved one reached nothing");
