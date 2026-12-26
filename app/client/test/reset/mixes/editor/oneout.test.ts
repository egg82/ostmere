// One preview is out at a time (SC40): while one is, only the newest edit waits and goes when it is back, and an answer to an edit
// that is no longer the newest isn't shown. The mix as saved goes the same way, ahead of an edit made while it is out.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { page, payload, wait } from "../../page";
import { nudge, one, press, rows } from "./helpers";

const given = payload<Wire["Preview"]>("mixes/small_after");
const TAKES = 1500;
let out = 0, most = 0;
const sent: string[] = [], back: string[] = [];
const p = await page(["mixes/small", "mixes/small_after"], (server) => {
  server.preview = async (request) => {
    const nth = sent.push(request.as_saved ? "saved" : "edit");
    most = Math.max(most, ++out);
    await new Promise((done) => setTimeout(done, TAKES));
    out--;
    back.push(sent[nth - 1]!);
    // each answer has a rate of its own: 1 an hour for the first that was asked, 2 for the next
    return { ...given, stores_after: given.stores_after.map((s) => (s.store === "s00" ? { ...s, rate: nth * 1000 } : s)) };
  };
});
const store = (): string => rows(p)[0]!.querySelector(".mt-does > li")!.textContent;

// the first press after a rest goes at once
press(one(p, ".th-edit"));
await wait(TAKES + 200);
assert.deepEqual(sent, ["saved"]);
nudge(p, 0, "less");
assert.deepEqual(sent, ["saved", "edit"]);

// five more while it is out: nothing else is sent, and what comes back isn't shown as theirs
for (let i = 0; i < 5; i++) {
  await wait(200);
  nudge(p, 0, "less");
}
assert.deepEqual(sent, ["saved", "edit"]);
await wait(600);
assert.deepEqual([sent.length, back.length], [3, 2]);
assert.ok(store().endsWith("after \u2026 an hour"), store());
await wait(TAKES);
assert.ok(store().includes("+3 an hour"), store());
assert.equal(most, 1);
assert.equal(sent.length, 3, "the saved one, the first press and the newest");

// an edit made while the mix as saved is out waits for it
const fresh = await page(["mixes/small", "mixes/small_after"], (server) => { server.preview = p.server.preview; });
sent.length = 0;
press(one(fresh, ".th-edit"));
nudge(fresh, 0, "less");
await wait(200);
assert.deepEqual(sent, ["saved"]);
await wait(TAKES);
assert.deepEqual(sent, ["saved", "edit"]);
assert.equal(most, 1);
