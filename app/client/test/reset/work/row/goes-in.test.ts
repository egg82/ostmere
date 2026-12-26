// A card that goes by itself says when, under what it waits for (EN89).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { page, payload } from "../../page";

const shown = payload<Wire["Shown"]>("thirty_cards");

async function lines(change: Partial<Wire["Card"]>): Promise<string[]> {
  const made = structuredClone(shown);
  const c = made.view.cards.find((x) => x.card === "c01")!;
  Object.assign(c, { changes: [], price: [], blocked: null, unmet_need: null, unmet_halves: null, goes_at: null, ...change });
  const p = await page(["thirty_cards"], (server) => { server.open = () => Promise.resolve(made); });
  return p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === "c01")!.closest(".work-card")!.querySelectorAll(".card-need").map((n) => n.textContent);
}

const later = shown.view.at + 2 * 86_400;
const still = await lines({}), alone = await lines({ goes_at: later });
assert.equal(alone.length, still.length + 1);
assert.ok(alone.at(-1)!.startsWith("Goes again in "));
assert.deepEqual((await lines({ goes_at: later, unmet_need: "1 more needed" })).map((l) => l.split(" in ")[0]).filter((l) => !still.includes(l!)), ["1 more needed", "Goes again"]);
