// A save that is held back, and the mix changed again while it is out (insend.test.ts, insendas.test.ts).
import assert from "node:assert/strict";
import { wait, type Page } from "../../page";
import { nudge, shares, undo } from "../editor/helpers";
import { asks, says, saves } from "./lostsave";

/** From here each request waits for `answer`. */
export function hold(p: Page): () => Promise<void> {
  const act = p.server.act.bind(p.server), held: (() => void)[] = [];
  p.server.act = (request) => new Promise((done, fail) => { held.push(() => { act(request).then(done, fail); }); });
  return async () => {
    for (let n = 0; held.length > 0 && n < 5; n++) { held.shift()!(); await wait(30); }
  };
}

/** Changed again while the save is out: the change is there after the answer, unsaved, and Undo takes it back to what was saved. */
export async function stays(p: Page, send: () => void, way: "less" | "more" = "less"): Promise<void> {
  const answer = hold(p);
  const sent = shares(p);
  send();
  await wait(20);
  nudge(p, 0, way);
  const mine = shares(p);
  await answer();
  assert.deepEqual([asks(p), says(p), saves(p), shares(p)], [false, "", true, mine]);
  undo(p);
  assert.deepEqual([asks(p), saves(p), shares(p)], [false, false, sent]);
}
