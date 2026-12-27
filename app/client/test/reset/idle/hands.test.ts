// The player's own hands have the same dot for the same reason, on their row (SC72).
import assert from "node:assert/strict";
import { town, word } from "./view";

// the wide page has it at the head of the column, a phone on the strip
for (const [phone, sel] of [[false, ".th-head .hands-idle"], [true, ".th-foot .th-job"]] as const) {
  const p = await town({ them: false, me: true }, "work", phone);
  const said = p.root.querySelector(sel)!;
  assert.ok(said, sel);
  assert.ok(said.classList.contains("idle-said"), sel);
  assert.ok(said.textContent.startsWith(word("idle")), sel);
}
