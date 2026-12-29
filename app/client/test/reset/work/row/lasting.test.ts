// The length of a job is written in one unit only where that is true, and else in its two largest, wherever it stands (869). A guess
// about a store stays one unit.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { counted, lasting, span } from "../../../../src/reset/shell/clock";
import { page, payload } from "../../page";

assert.deepEqual([0, 45, 60, 90, 2400, 3599, 3600, 5396, 7200, 7230, 86_400, 172_800, 183_600].map(lasting),
  ["1s", "45s", "1 minute", "1m 30s", "40 minutes", "59m 59s", "1 hour", "1h 29m", "2 hours", "2 hours", "24 hours", "2 days", "2d 3h"]);
assert.equal(span(5396), "1 hour");
// one that runs keeps one form through a full minute and a full hour: in words it is wider, and the tile jumps
assert.deepEqual([0, 59, 60, 2339, 2340, 3600, 7200].map(counted), ["1s", "59s", "1m 0s", "38m 59s", "39m 0s", "1h", "2h"]);

const shown = payload<Wire["Shown"]>("thirty_cards");
const made = structuredClone(shown);
const set = (id: string, change: Partial<Wire["Card"]>): void => { Object.assign(made.view.cards.find((c) => c.card === id)!, change); };
set("c04", { ready_at: made.view.at + 5396 });
set("c09", { back_at: made.view.at + 5396 });
set("c14", { tap_takes: 90, ready_at: null, back_at: null });
const p = await page(["thirty_cards"], (server) => { server.open = () => Promise.resolve(made); });
const foot = (id: string): string => p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === id)!.closest(".work-card")!.querySelector(".card-foot")!.textContent;
assert.deepEqual(["c04", "c09", "c14"].map(foot), ["1h 29m", "Back in 1h 29m", "1m 30s"]);
