// What Next holds is said on both sides (SC23, SC46): a row says which store is kept from it and for what, the store's opened row
// has a line for each entry that holds some, and that line leads to Next at that entry.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { UPRIGHT } from "../../../src/ui/layout";
import { fakeDocument, FakeEvent, type FakeEl } from "../../fake-dom";
import { changed, page, payload, wait } from "../page";

type Kept = Extract<Wire["View"]["queued"][number], { kind: "tap" }>["kept_stores"];

const first = payload<Wire["Shown"]>("thirty_cards").view;
const store = first.stores[0]!;
const tap = (card: string, name: string, kept: Kept) =>
  ({ kind: "tap" as const, held: null, card, name, times: 1, before_rules: false, after_job: null, lacks: [], kept_stores: kept, left_s: null, starts_at: null, back_at: null, ready: false, all_day: false, answered: false });
const queue: Wire["View"]["queued"] = [
  tap("c01", "Mend", []),
  tap("c02", "Patch", [{ kept_store: { id: store.store, name: store.name }, kept_for: { id: "c01", name: "Mend" } }]),
];
const held = [{ card: "c01", name: "Mend", units: 9 * 3_600_000 }, { card: "c02", name: "Patch", units: 2 * 3_600_000 }];

const p = await page(["thirty_cards"], () => {
  Object.assign(window, { matchMedia: (q: string) => ({ matches: q === UPRIGHT, addEventListener: () => undefined }), scrollTo: () => undefined, scrollBy: () => undefined });
});
p.held.take(changed({ kind: "view", view: first } as Wire["Shown"], (v) => ({ ...v, own_words: [...v.own_words, { word: "kept_for", text: "{store} kept for: {card}" }, { word: "held_for", text: "{n} kept for: {card}" }], queued: queue, queued_on: null, stores: v.stores.map((s) => (s.store === store.store ? { ...s, held_by: held } : s)) })));
await wait();

const press = async (node: FakeEl): Promise<void> => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); await wait(10); };
const popup = p.root.querySelector(".tq-queue")!;
await press(p.root.querySelector(".th-next")!);
const rows = p.root.querySelectorAll(".tq-queue-list .tq-row");
assert.deepEqual(rows.map((r) => r.querySelectorAll(".tq-kept").map((k) => k.textContent)), [[], [`${store.name} kept for: Mend`]]);

await press(p.root.querySelector(".tq-lack")!);   // the line leads to the store, as what a row lacks does
assert.ok(popup.hidden);
assert.equal(p.root.querySelector(`.store-row[data-store="${store.store}"] .store-top`)!.getAttribute("aria-expanded"), "true", "that store is open");
const lines = p.root.querySelectorAll(".rate-held");
assert.deepEqual(lines.map((l) => l.textContent), ["9 kept for: Mend", "2 kept for: Patch"]);

await press(lines[1]!.querySelector("button")!);
assert.ok(!popup.hidden, "Next is open");
assert.equal(fakeDocument.activeElement, p.root.querySelectorAll(".tq-queue-list .tq-row")[1], "at the entry that holds it");

// Under one whole thing there is no line, in a store that says its count rounded up too.
const half = [{ card: "c01", name: "Mend", units: 1_800_000 }];
for (const rounded_up of [false, true]) {
  p.held.take(changed({ kind: "view", view: first } as Wire["Shown"], (v) => ({ ...v, queued: queue, queued_on: null, stores: v.stores.map((s) => (s.store === store.store ? { ...s, held_by: half, rounded_up } : s)) })));
  await wait(10);
  assert.equal(p.root.querySelectorAll(".rate-held").length, 0, `rounded up: ${rounded_up}`);
}
