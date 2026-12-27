// Somebody idle on a mix the player set is marked on their face, and their row says "idle" once, under the name, with the reason (SC72, SC43).
import assert from "node:assert/strict";
import { name, town, why, word } from "./view";

const p = await town({ them: true, me: false });
const rows = p.root.querySelectorAll(".townsfolk .place-person");
const theirs = rows.find((r) => r.querySelector(".person-name")!.textContent === name)!;
assert.ok(theirs, "their name, not a sentence that says idle too");
assert.ok(theirs.querySelector(".face")!.classList.contains("idle-mark"));
assert.equal(theirs.querySelector(".person-idle")!.textContent, `${word("idle")} \u00b7 ${why}`);
assert.equal(theirs.querySelector(".person-said")!.textContent.split(word("idle")).length - 1, 1);
for (const r of rows.filter((x) => x !== theirs)) {
  assert.ok(!r.querySelector(".face")!.classList.contains("idle-mark"));
  assert.equal(r.querySelector(".person-idle"), null);
}
