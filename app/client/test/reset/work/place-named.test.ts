// A tile names its place only while the cards in sight are at two places or more (SC23).
import assert from "node:assert/strict";
import { at, row, send, up, type Card, type View } from "./tiles";

const one = { at_place: { id: "l1", name: "first" } } satisfies Partial<Card>;
const two = { at_place: { id: "l2", name: "second" } } satisfies Partial<Card>;
for (const opened of [null, { open_parts: ["mix"], open_skills: [] }] satisfies View["opened"][]) {
  const p = await up(at([one, one, {}], { opened }));
  const said = (): string[] => ["x0", "x1", "x2"].map((id) => row(p, id)?.querySelector(".card-place")!.textContent ?? "gone");
  assert.deepEqual(said(), ["", "", ""], "one place");
  send(p, at([one, two, {}], { opened }));
  assert.deepEqual(said(), ["first", "second", ""], "two");
  send(p, at([one], { opened }));
  assert.deepEqual(said(), ["", "gone", "gone"], "the other has gone");
}
