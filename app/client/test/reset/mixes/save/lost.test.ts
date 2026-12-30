// A save that gets no answer (SC39): done and not heard of, never there, or there late. Nothing is asked and nothing is
// done twice; a mix changed elsewhere to something else still asks.
import assert from "node:assert/strict";
import { until, wait } from "../../page";
import { nudge, press, save, shares } from "../editor/helpers";
import { asks, on, says, saves, settled } from "./lostsave";

// done, and its answer lost: the view shows it, the page asks the same again, and the server knows it
{
  const s = await on();
  s.fates.push("lost");
  nudge(s.p, 0, "less");
  const mine = shares(s.p);
  press(save(s.p));
  await until(() => s.sent.length === 2 && !saves(s.p));
  settled(s.p);
  assert.deepEqual([shares(s.p), s.applied, s.sent[1]!.after], [mine, ["save_mix"], s.sent[0]!.after]);
}

// never there: the line says so, and the button sends it
{
  const s = await on();
  s.fates.push("never");
  nudge(s.p, 0, "less");
  press(save(s.p));
  await wait(20);
  assert.deepEqual([asks(s.p), says(s.p) !== "", saves(s.p), s.applied], [false, true, true, []]);
  press(save(s.p));
  await until(() => s.applied.length > 0 && !saves(s.p));
  settled(s.p);
  assert.deepEqual(s.applied, ["save_mix"]);
}

// late: asked again before it has arrived, and then it arrives, which is the same action
{
  const s = await on();
  s.fates.push("late");
  nudge(s.p, 0, "less");
  press(save(s.p));
  await wait(20);
  press(save(s.p));
  await until(() => s.applied.length > 0 && !saves(s.p));
  assert.equal((await s.arrive()).kind, "view");
  settled(s.p);
  assert.deepEqual(s.applied, ["save_mix"]);
}

// changed on another device to something else: it asks
{
  const s = await on();
  s.fates.push("never");
  nudge(s.p, 0, "less");
  press(save(s.p));
  await wait(20);
  const mix = (await s.now()).mixes[0]!;
  await s.elsewhere({ kind: "save_mix", mix: mix.mix, name: null, parts: [{ kind: "card", card: "elsewhere", share: 10_000, name: null, finished: false }] });
  await s.p.actions.open();
  await wait(20);
  assert.equal(asks(s.p), true);
}

// the first of a day is put to work all the same
{
  const s = await on(true);
  s.fates.push("lost");
  nudge(s.p, 0, "less");
  press(save(s.p));
  await until(() => s.applied.length === 2);
  await wait(20);
  settled(s.p);
  assert.deepEqual(s.applied, ["save_mix", "run_mix"]);
}
