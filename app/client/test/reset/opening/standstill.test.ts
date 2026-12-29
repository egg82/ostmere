// In the opening the cards stand still, as today's do: one that is under way stays where its Start was, and no heading says all could be started.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload, type Page } from "../page";

const base = payload<Wire["Shown"]>("first_day");
const card = (id: string, on: Partial<Wire["Card"]>): Wire["Card"] => ({ ...base.view.cards[0]!, card: id, name: id, changes: [], group: "could_start", ready_at: null, ...on });
const up = (opened: boolean, busy: string | null): Promise<Page> => page(["first_day"], (server) => {
  const cards = ["a", "b", "c", "d"].map((id) => card(id, id === busy ? { group: "under_way", ready_at: base.view.at + 6 } : {}));
  server.open = () => Promise.resolve({ ...base, view: { ...base.view, opened: opened ? base.view.opened : null, queued: [], queued_on: null, cards } });
});
const names = (p: Page): string[] => p.root.querySelectorAll(".work-card").map((c) => c.querySelector(".card-title")!.textContent);
const heads = (p: Page): string[] => p.root.querySelectorAll(".work-group").filter((g) => !g.hidden).flatMap((g) => g.querySelectorAll(".group-title").filter((t) => !t.hidden).map((t) => t.textContent));

for (const busy of [null, "b", "c"]) {
  const p = await up(true, busy);
  assert.deepEqual([names(p), heads(p)], [["a", "b", "c", "d"], []]);
}
const after = await up(false, "b");
assert.deepEqual([names(after), heads(after).length], [["b", "a", "c", "d"], 0], "after the opening the begun stand first, and one group has no heading");
