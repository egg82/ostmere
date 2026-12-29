// A card that is over shuts its open sheet, whether its tile goes at once or waits for the finger.
import assert from "node:assert/strict";
import { FakeEvent } from "../../fake-dom";
import { wait } from "../page";
import { at, row, send, sheet, tap, up } from "./tiles";

for (const pressed of [false, true]) {
  const p = await up(at([{}, {}]));
  await tap(p, "x1", ".card-more");
  const open = sheet(p, "x1");
  assert.ok(open.open);
  // a press on something a moment ago holds the tile where it is
  if (pressed) for (const type of ["pointerdown", "pointerup"]) open.querySelector("button")!.dispatchEvent(new FakeEvent(type));
  await wait(60);   // the press and its click are over
  send(p, at([{}]));
  await wait();
  assert.equal(row(p, "x1") !== undefined, pressed, "the case is the one meant");
  assert.ok(!open.open, pressed ? "shut while its tile waits to go" : "shut as its tile goes");
}
