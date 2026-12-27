// A job that waits is flat, also when the player's mix has the hands on its line, and "Add to Next" is all there is to ask with (SC23):
// filled means that work is being done on it now.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { page, payload } from "../page";

type Card = Wire["Card"];
const shown = payload<Wire["Shown"]>("thirty_cards");

async function row(change: Partial<Card>): Promise<FakeEl> {
  const made = structuredClone(shown);
  Object.assign(made.view.cards.find((x) => x.card === "c01")!, { changes: [], ...change });
  const p = await page(["thirty_cards"], (server) => { server.open = () => Promise.resolve(made); });
  return p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === "c01")!.closest(".work-card")!;
}

const STATES = ["running", "ready", "busy", "unready"];
const has = (node: FakeEl): string[] => STATES.filter((s) => node.classList.contains(s));
/** What a press asks for something with: a flat row and the dots only open the card. */
const pressable = (node: FakeEl): string[] => node.querySelectorAll("button")
  .filter((b) => !b.hidden && !b.closest(".card-sheet, dialog") && !b.classList.contains("card-more") && !b.classList.contains("card-tap"))
  .map((b) => b.getAttribute("title") ?? b.textContent!);

const none = { reason: null, unmet: ["Stairs 2 · have 0"], halves: [], short: [], waits_for: [], unfelt: null };
const waits = { blocked: none, at_place: null, unmet_need: null, settings: [], most: 0, one_tap: null, may_queue: true, opens_at: 100_000 } satisfies Partial<Card>;
for (const [how, change] of [["a tap's", { queue_as: "tap" as const }], ["the mix's", { queue_as: "run" as const, done_work: 5 }]] as const) {
  const node = await row({ ...waits, ...change });
  assert.deepEqual(has(node), ["unready"], `${how} job that waits is flat`);
  assert.deepEqual(pressable(node), ["Add to Next"], `${how}: one button`);
}
// control: the same row that can be started is raised. The made card is short of a store, which a start would not be (775).
assert.deepEqual(has(await row({ blocked: null, unmet_need: null, one_tap: "start", queue_as: "tap", opens_at: null, price: [] })), ["ready"]);
