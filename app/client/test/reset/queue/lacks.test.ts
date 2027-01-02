// A row of Next says what keeps it from starting, red as on its card, and a tap on that goes to the store's row (design 84, 672).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { UPRIGHT } from "../../../src/ui/layout";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { changed, page, payload, wait } from "../page";

const first = payload<Wire["Shown"]>("thirty_cards").view;
const store = first.stores[0]!;
const lack = { store: store.store, name: store.name, need_units: 24 * 3_600_000, have_units: 3 * 3_600_000, laid_units: 0, gathering: null, one: null };
const row = { kind: "tap" as const, held: null, card: "c01", name: "Mend", times: 1, before_rules: false, after_job: null, kept_stores: [], lacks: [lack], left_s: null, starts_at: null, back_at: null, ready: false, all_day: false, answered: false };

const p = await page(["thirty_cards"], () => {
  Object.assign(window, { matchMedia: (q: string) => ({ matches: q === UPRIGHT, addEventListener: () => undefined }), scrollTo: () => undefined, scrollBy: () => undefined });
});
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

const popup = p.root.querySelector(".tq-queue")!;
p.root.querySelector(".th-next")!.click();
assert.ok(!popup.hidden, "Next is open from the strip");
lacks()[0]!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
await wait();
assert.ok(popup.hidden, "it is out of the way of the stores");
assert.equal(p.root.querySelector('.tab[aria-current="page"]')!.dataset["tab"], "stores");
assert.ok(p.root.querySelector(`.store-row[data-store="${store.store}"]`), "with the row");
p.root.querySelector('.tab[data-tab="work"]')!.click();
assert.equal(p.root.querySelector(".th-next")!.getAttribute("aria-expanded"), "false", "Next is shut when Tasks is come back to");

await queued([{ ...row, kept_stores: [], lacks: [] }]);
assert.equal(lacks().length, 0, "nothing is said of a row that lacks nothing");
