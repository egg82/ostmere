// What an edit of the mix does for each skill: when its next level comes as things stand and as edited.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, wait } from "../page";

const press = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };
const after = payload<Wire["Preview"]>("preview");
const p = await page(["largest_mix"], (server) => { server.preview = () => Promise.resolve(after); });
press(p.root.querySelectorAll(".th-head .tq-side")[1]!);   // the player's mix: a rule runs the other
const lines = (): string[] => p.root.querySelectorAll(".effect-skill").map((n) => n.textContent);

// with no edit there is nothing to say
assert.deepEqual(lines(), []);

// those the edit changes come first, one of them stopped; the one it leaves is said once
press(p.root.querySelector(".row-less")!);
await wait(200);
assert.deepEqual(lines(), [
  "Painting level 5 now in 3 days \u2192  after in 2 days",
  "Mending level 2 now in 6 days \u2192  after never",
  "Sweeping level 3 in 4 days",
]);

// after the stores, and not a button
const parts = p.root.querySelector(".mix-effect")!.children.map((n) => n.className.split(" ")[0]);
assert.ok(parts.indexOf("effect-skills") > parts.indexOf("effect-stores"));
assert.deepEqual(p.root.querySelectorAll(".effect-skills button"), []);

// undone, they go
press(p.root.querySelectorAll("button").find((b) => b.textContent === "\u21b6")!);
await wait(200);
assert.deepEqual(lines(), []);
