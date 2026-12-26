// A mix that has stopped: Edit glows, at the head and on its row of the list, and no longer once it runs again.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { page, payload, type Page } from "../../page";

const base = payload<Wire["Shown"]>("first_day").view;
const parts = [{ kind: "card" as const, card: base.cards[1]!.card, share: 10_000, name: base.cards[1]!.name, finished: false }];
const retired = { name: base.cards[1]!.name, heir: { name: base.cards[2]!.name } };
const day = { ...base.days[0]!, active: "m", running: null, job: null, rule_on: null };

const up = (mixes: Wire["View"]["mixes"]): Promise<Page> => page(["first_day"], (server) => {
  const got = payload<Wire["Shown"]>("first_day");
  server.open = () => Promise.resolve({ ...got, view: { ...got.view, mixes, days: [day] } });
});
const glows = (p: Page): boolean[] => [".th-head .th-edit", ".th-head .tq-side"].map((at) => p.root.querySelector(at)!.classList.contains("glow"));

const main = { mix: "m", name: "Main", parts, retired: null };
assert.deepEqual(glows(await up([{ ...main, retired }])), [true, true]);
assert.deepEqual(glows(await up([main])), [false, false]);
