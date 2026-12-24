// A tap on a tile starts the card (SC23), and a card that the mix is doing too.
import assert from "node:assert/strict";
import { at, sheet, tap, up, type View } from "../tiles";

for (const opened of [null, { open_parts: ["mix"], open_skills: [] }] satisfies View["opened"][]) {
  const p = await up(at([{}], { opened }));
  const own = sheet(p, "x0");
  await tap(p, "x0");
  assert.deepEqual(p.server.asked.map((a) => a.action), [{ kind: "send", card: "x0", person_ids: [] }]);
  assert.ok(!own.open, "nothing is opened for it");
}

const p = await up(at([{ queue_as: "run", one_tap: null, done_work: 0 }]));
const own = sheet(p, "x0");
await tap(p, "x0");
assert.deepEqual(p.server.asked.map((a) => a.action), [{ kind: "set_queue", queue: [{ kind: "run", card: "x0" }], tapped: true }], "the player's hands do it once");
assert.ok(!own.open);
