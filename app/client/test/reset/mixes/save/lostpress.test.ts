// A save that was done and got no answer, changed and saved again before the page has seen it (SC39): what is there is the player's own.
import assert from "node:assert/strict";
import { wait } from "../../page";
import { nudge, press, save, shares } from "../editor/helpers";
import { asks, on, saves } from "./lostsave";

const s = await on();
s.fates.push("lost");
nudge(s.p, 0, "less");
press(save(s.p));
await wait(20);
nudge(s.p, 0, "less");
const mine = shares(s.p);
press(save(s.p));
await wait(200);
assert.deepEqual([asks(s.p), saves(s.p), shares(s.p)], [false, true, mine]);
