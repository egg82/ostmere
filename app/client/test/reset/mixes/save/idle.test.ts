// With the last job out, or every job at nothing, Save stands as before and the day is idle by the player's own choice (789).
import assert from "node:assert/strict";
import { page, wait, type Page } from "../../page";
import { idle, names, open, press, save, type, undo } from "../editor/helpers";

const p: Page = await page(["mixes/small", "mixes/small_after"]);
press(p.root.querySelector(".th-edit")!);
const jobs = names(p).length;

for (let i = 0; i < jobs; i++) press(open(p, 0).querySelector(".mt-keys")!.querySelectorAll("button")[0]!);
for (let i = 0; i < jobs; i++) type(p, i, "0");
assert.equal(idle(p), "100%");
assert.equal(save(p).hidden, false, "every job at nothing");
for (let i = 0; i < jobs; i++) undo(p);

let now = 0;
const q: Page = await page(["mixes/small", "mixes/small_after"], undefined, () => (now += 2000));
press(q.root.querySelector(".th-edit")!);
for (let i = 0; i < jobs; i++) press(open(q, 0).querySelector(".mt-keys")!.querySelectorAll("button")[5]!);
assert.deepEqual([names(q), idle(q)], [[], "100%"]);
assert.equal(save(q).hidden, false, "the last job out");
press(save(q));
await wait(20);
const [sent] = q.server.asked.map((a) => a.action);
assert.deepEqual(sent?.kind === "save_mix" && sent.parts, []);
