// A row of Next says what keeps it from starting, red as on its card, and a tap on that goes to the store's row (design 84, 672).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { changed, page, payload, wait } from "../page";

const first = payload<Wire["Shown"]>("thirty_cards").view;
const store = first.stores[0]!;
const lack = { store: store.store, name: store.name, need_units: 24 * 3_600_000, have_units: 3 * 3_600_000, laid_units: 0, one: null };
const row = { kind: "tap" as const, card: "c01", name: "Mend", until_stages: 2, lacks: [lack] };

const p = await page(["thirty_cards"]);
const rows = (): FakeEl[] => p.root.querySelectorAll(".tq-queue-list .tq-row");
const lacks = (): FakeEl[] => p.root.querySelectorAll(".tq-lack");
const queued = async (queue: Wire["View"]["queued"]): Promise<void> => {
  p.held.take(changed({ kind: "view", view: first } as Wire["Shown"], (v) => ({ ...v, queued: queue, queued_on: null })));
  await wait();
};

await queued([row]);
assert.equal(rows().length, 1);
assert.equal(lacks().length, 1);
assert.equal(lacks()[0]!.textContent, `${store.name} 3 / 24`);
assert.ok(lacks()[0]!.querySelector(".card-need")!.classList.contains("short"), "red, as on the card");

lacks()[0]!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
await wait();
assert.equal(p.root.querySelectorAll(".head-tile").find((t) => t.dataset["card"] === "stores")!.getAttribute("aria-expanded"), "true", "the stores are up, in one column");
assert.ok(p.root.querySelector(`.store-row[data-store="${store.store}"]`), "with the row");

await queued([{ ...row, lacks: [] }]);
assert.equal(lacks().length, 0, "nothing is said of a row that lacks nothing");
