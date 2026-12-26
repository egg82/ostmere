// An emptied mix that nothing names is dropped by the page, but not while it is open in the editor or has an unsaved draft: then when
// that is closed (803).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { page, payload, wait, type Page } from "../../page";
import { all, press } from "../editor/helpers";

const base = payload<Wire["Shown"]>("first_day").view;
const spare = { mix: "s", name: "idle", parts: [], retired: null };
const day = { ...base.days[0]!, active: "s", running: "s", job: null };
const kept = new Map<string, string>();
const storage = { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => { kept.set(k, v); } };

const up = (change: Partial<Wire["View"]>, drafted = false, stored?: unknown[]): Promise<Page> => page(["first_day"], (server) => {
  const draft = { from: [], steps: [[]], now: [{ kind: "card", card: base.cards.find((c) => c.mixable)!.card, share: 1000 }] };
  kept.set("ostmere.mix-drafts", JSON.stringify(stored ?? (drafted ? [["s", draft]] : [])));
  Object.assign(window, { localStorage: storage });
  const got = payload<Wire["Shown"]>("first_day");
  server.open = () => Promise.resolve({ ...got, view: { ...got.view, mixes: [spare], spare_mixes: [], days: [day], ...change } });
});
const sent = (p: Page): unknown[] => p.server.asked.map((a) => a.action);
const drop = [{ kind: "drop_mix", mix: "s" }];

// one that the server doesn't call spare stays, and one that it does goes
assert.deepEqual(sent(await up({})), []);
assert.deepEqual(sent(await up({ spare_mixes: ["s"] })), drop);
// a draft of it keeps it
assert.deepEqual(sent(await up({ spare_mixes: ["s"] }, true)), []);

// open in the editor it stays, and goes when the editor is closed
const p = await up({});
press(all(p, ".th-edit")[0]!);
p.held.take({ kind: "view", view: { ...p.held.view!, spare_mixes: ["s"] } });
await wait();
assert.equal(all(p, ".mix-page").length, 1);
assert.deepEqual(sent(p), []);
press(all(p, ".mix-head .head-sign")[0]!);
await wait();
assert.deepEqual(sent(p), drop);

// a draft with no job in it goes with the mix, and is forgotten: a new mix may take its id (803, 808)
const bare = await up({ spare_mixes: ["s"] }, false, [["s", { from: [{ kind: "card", card: "gone", share: 1000 }], steps: [], now: [] }]]);
assert.deepEqual(sent(bare), drop);
assert.equal(kept.get("ostmere.mix-drafts"), "[]");
