// A job whose job makes only what is full waits: Next says "full" after its name, and its row in Tasks says it with no red square.
// One that is worked on into a full store keeps the square.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { changed, page, type Page } from "../page";

const up = async (waits: boolean): Promise<Page> => page(["largest_mix"], (server) => {
  const opened = server.open.bind(server);
  server.open = async () => changed(await opened(), (v) => ({
    ...v,
    queued_on: null,
    cards: v.cards.map((c) => ({ ...c, no_room: waits && (c.card === "c01" || c.card === "c02") })),
    stores: v.stores.map((s) => (s.store === "s02" && s.now && s.cap !== null ? { ...s, now: { ...s.now, value: s.cap, rate: 0, limit: s.cap } } : s)),
  }));
});

const rows = (p: Page): FakeEl[] => p.root.querySelector(".tq-queue-list")!.querySelectorAll(".tq-row");
const after = (p: Page): (string | null)[] => rows(p).map((r) => {
  const word = r.querySelector(".tq-full");
  return word && !word.hidden ? word.textContent : null;
});
const marks = (p: Page, card: string): string[] => p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === card)!
  .closest(".work-card")!.querySelectorAll(".card-full").map((n) => `${n.textContent}${n.classList.contains("no-room") ? " plain" : ""}`);

const waiting = await up(true);
// the tap entry of c01 is never passed over for a full store; the run of c02 is
assert.deepEqual(after(waiting), [null, "full", null]);
assert.equal(rows(waiting)[1]!.querySelector(".tq-name")!.textContent.includes("full"), false, "the name stands by itself");
assert.deepEqual(marks(waiting, "c02"), ["full plain"]);

const working = await up(false);
assert.deepEqual(after(working), [null, null, null]);
assert.deepEqual(marks(working, "c02"), ["full"]);
