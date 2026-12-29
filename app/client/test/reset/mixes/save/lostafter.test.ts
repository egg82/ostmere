// What comes after a save that got no answer (SC39): more edits, and a new mix.
import assert from "node:assert/strict";
import { until, wait } from "../../page";
import { add, newMix, nudge, press, save, shares } from "../editor/helpers";
import { asks, on, says, saves, settled } from "./lostsave";

// late, and edited on before it arrives: what arrives is the player's own, and only what came after it is left to save
{
  const s = await on();
  s.fates.push("late");
  nudge(s.p, 0, "less");
  press(save(s.p));
  await wait(20);
  await s.arrive();
  nudge(s.p, 0, "less");
  const mine = shares(s.p);
  await wait(200);
  assert.deepEqual([asks(s.p), says(s.p), saves(s.p), shares(s.p)], [false, "", true, mine]);
}

// a new mix whose answer is lost is made once
{
  const s = await on();
  const before = (await s.now()).mixes.length;
  newMix(s.p);
  add(s.p);
  s.fates.push("lost");
  press(save(s.p));
  await until(() => s.sent.length >= 2);
  await wait(20);
  assert.deepEqual([asks(s.p), says(s.p), s.applied, (await s.now()).mixes.length], [false, "", ["save_mix"], before + 1]);
}
