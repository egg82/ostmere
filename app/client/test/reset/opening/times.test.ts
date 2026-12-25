// How often a card was done is in its details from the first time on, and not on its row.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload } from "../page";

const { view } = payload<Wire["Shown"]>("first_day");
assert.deepEqual(view.cards.map((c) => c.times), [null, null, 0, 8]);
const p = await page(["first_day"]);
const counts = new Map(p.root.querySelectorAll(".card-head").map((h) => [h.querySelector(".card-title")!.textContent, h.querySelector(".card-count")!.textContent]));
for (const c of view.cards) assert.equal(counts.get(c.name), "");
assert.deepEqual(p.root.querySelectorAll(".sheet-tally").map((n) => n.textContent).filter((t) => t !== ""), ["done 8\u00d7"]);
