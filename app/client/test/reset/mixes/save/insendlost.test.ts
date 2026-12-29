// The same as insend.test.ts where the save gets no answer: the change is there after Try again.
import assert from "node:assert/strict";
import { wait } from "../../page";
import { nudge, press, save, shares, undo } from "../editor/helpers";
import { stays } from "./insend";
import { asks, on, says, saves } from "./lostsave";

// the first gets no answer, and is changed before it is given up: Try again saves what was sent, and the change is left
{
  const { p, applied } = await on();
  nudge(p, 0, "less");
  const sent = shares(p), act = p.server.act.bind(p.server);
  let give!: () => void;
  p.server.act = () => new Promise((_, fail) => { give = () => { p.server.act = act; fail(new Error("no answer")); }; });
  press(save(p));
  await wait(20);
  nudge(p, 0, "less");
  const mine = shares(p);
  give();
  await wait(20);
  press(save(p));
  await wait(60);
  assert.deepEqual([applied, asks(p), says(p), saves(p), shares(p)], [["save_mix"], false, "", true, mine]);
  undo(p);
  assert.deepEqual(shares(p), sent);
}

// changed while Try again is out
{
  const { p, fates } = await on();
  nudge(p, 0, "less");
  fates.push("never");
  press(save(p));
  await wait(20);
  await stays(p, () => { press(save(p)); });
}
