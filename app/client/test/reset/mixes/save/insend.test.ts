// An edit made while a save is out is not the save's (SC39): once the answer is in it is still there on the mix the save went
// into, Save is there for it, and Undo goes back to what was saved.
import assert from "node:assert/strict";
import { wait } from "../../page";
import { add, newMix, nudge, press, save, shares, undo } from "../editor/helpers";
import { hold, stays } from "./insend";
import { asks, on, saves } from "./lostsave";

// a changed mix: on further, or back to what it was before the save
for (const way of ["less", "more"] as const) {
  const { p, applied } = await on();
  nudge(p, 0, "less");
  await stays(p, () => { press(save(p)); }, way);
  assert.deepEqual(applied, ["save_mix"], way);
}

// undone to what it was and then changed again: the save is still the player's own, and nothing is asked
{
  const { p } = await on();
  nudge(p, 0, "less");
  const answer = hold(p), sent = shares(p);
  press(save(p));
  await wait(20);
  undo(p);
  nudge(p, 0, "less");
  nudge(p, 0, "less");
  const mine = shares(p);
  await answer();
  assert.deepEqual([asks(p), saves(p), shares(p)], [false, true, mine]);
  undo(p);
  assert.deepEqual(shares(p), sent);
}

// a new one
{
  const { p } = await on();
  newMix(p);
  add(p);
  await stays(p, () => { press(save(p)); });
}
