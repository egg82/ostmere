// An early town on a phone: all of it shows, as it does on today's page, and its box is no taller than that.
import assert from "node:assert/strict";
import { cover, least } from "../../../src/reset/scene/cover";

for (const [w, h] of [[480, 288], [576, 352], [640, 384], [704, 416], [768, 448]] as const) {
  const scale = least(360, [w, h]);
  assert.ok(w * scale <= 360 + 1e-9, `${w} across fits`);
  const at = cover([360, Math.min(281, h * scale)], [w, h], [w, h]);
  assert.ok(at.left > -1e-9 && at.top > -1e-9, `${w} x ${h} isn't cut`);
}
assert.equal(960 * least(360, [960, 832]), 450);   // a later town: 768 of its 960 across, the rest dragged to
assert.equal(least(1200, [960, 832]), 1.25);
