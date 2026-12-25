// A draft the browser kept from before a job went on by itself drops that job, its share going to the rest as a save's does.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { page, payload } from "../page";
import { all, names, press } from "./editor/helpers";

const none = payload<Wire["Shown"]>("quiet");
none.view.mixes = [];
const [alone, one, two] = none.view.cards.filter((c) => c.mixable && c.most === 0);
alone!.mixable = false;
const part = (card: string, share: number) => ({ kind: "card", card, share, name: null, finished: false });
const draft = (now: object[]) => ({ from: [], steps: [now], now });

const kept = new Map<string, string>();
const storage = { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => { kept.set(k, v); } };
const after = async (now: object[]): Promise<{ now: unknown; steps: unknown; shown: string[] }> => {
  kept.set("ostmere.mix-drafts", JSON.stringify([["", draft(now)]]));
  const p = await page(["quiet"], (server) => {
    Object.assign(window, { localStorage: storage });
    server.open = () => Promise.resolve(structuredClone(none));
  });
  press(all(p, ".th-head .first")[0]!);
  const [d] = (JSON.parse(kept.get("ostmere.mix-drafts")!) as [string, ReturnType<typeof draft>][]).map(([, found]) => found);
  return { now: d?.now, steps: d?.steps, shown: names(p) };
};

const got = await after([part(alone!.card, 1000), part(one!.card, 2000), part(two!.card, 1000)]);
const rest = [part(one!.card, 2667), part(two!.card, 1333)];
assert.deepEqual(got.now, rest, "in proportion, and what doesn't divide to the first");
assert.deepEqual(got.steps, [rest], "undo doesn't bring it back");
assert.deepEqual(got.shown, [one!.name, two!.name]);

// nothing else in it: the share goes to the idle time, and there is no draft left
const left = await after([part(alone!.card, 4000)]);
assert.deepEqual([left.now, left.shown], [undefined, []]);
