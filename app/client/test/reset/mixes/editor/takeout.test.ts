// "Take out" stands after the numbers and apart, and takes the row off the list at once: its share goes to idle time and Undo brings it
// back. A share typed or counted down to nothing keeps its row until the save (SC38, 773).
import assert from "node:assert/strict";
import { page, wait, type Page } from "../../page";
import { all, idle, names, nudge, open, press, save, shares, type, undo } from "./helpers";

const keys = (p: Page) => open(p, 1).querySelector(".mt-keys")!.querySelectorAll("button");

const p = await page(["mixes/small", "mixes/small_after"]);
press(p.root.querySelector(".th-edit")!);
const before = { names: names(p), shares: shares(p) };
assert.equal(idle(p), "20%");

assert.deepEqual(keys(p).map((k) => k.textContent), ["10", "25", "33", "50", "75", "Take out"]);
assert.deepEqual(keys(p).map((k) => k.classList.contains("key-out")), [false, false, false, false, false, true]);

press(keys(p)[5]!);
assert.deepEqual(names(p), [before.names[0], before.names[2]]);
assert.equal(idle(p), "40%");
undo(p);
assert.deepEqual([names(p), shares(p), idle(p)], [before.names, before.shares, "20%"]);

// typed as nothing, or counted down to it, the row stays
type(p, 1, "0");
assert.deepEqual([names(p), shares(p)[1]], [before.names, "0%"]);
undo(p);
type(p, 1, "5");
nudge(p, 1, "less");
assert.deepEqual([names(p), shares(p)[1]], [before.names, "0%"]);

press(keys(p)[5]!);
press(save(p));
await wait(20);
const [sent] = p.server.asked.map((a) => a.action);
assert.deepEqual(sent?.kind === "save_mix" && sent.parts.map((part) => (part.kind === "card" ? [part.card, part.share] : [])), [["c00", 5000], ["c04", 1000]]);
assert.equal(all(p, "li.mt[data-part]").length, 2);
