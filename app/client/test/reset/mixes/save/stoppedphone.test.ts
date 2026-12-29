// A phone's strip has no Edit but in the list of mixes, so the mix's name button glows too while its mix is stopped. Once the list is
// open the row's Edit has the light (the stylesheet puts the button's out).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Wire } from "../../../../src/api/reset";
import { UPRIGHT } from "../../../../src/ui/layout";
import { page, payload, type Page } from "../../page";
import { one, press } from "../editor/helpers";

const base = payload<Wire["Shown"]>("first_day").view;
const parts = [{ kind: "card" as const, card: base.cards[1]!.card, share: 10_000, name: base.cards[1]!.name, finished: false }];
const retired = { id: base.cards[1]!.card, name: base.cards[1]!.name, heir: { id: base.cards[2]!.card, name: base.cards[2]!.name } };
const main = { mix: "m", name: "Main", parts, retired: null };
const day = { ...base.days[0]!, active: "m", running: null, job: null, rule_on: null };

const up = (mixes: Wire["View"]["mixes"]): Promise<Page> => page(["first_day"], (server) => {
  Object.assign(window, { matchMedia: (q: string) => ({ matches: q === UPRIGHT, addEventListener: () => undefined }) });
  const got = payload<Wire["Shown"]>("first_day");
  server.open = () => Promise.resolve({ ...got, view: { ...got.view, mixes, days: [day] } });
});
const glows = (p: Page): boolean[] => [".th-foot .th-mix", ".th-foot .tq-side"].map((at) => one(p, at).classList.contains("glow"));

const stopped = await up([{ ...main, retired }]);
assert.deepEqual(glows(stopped), [true, true]);
press(one(stopped, ".th-foot .th-mix"));
assert.equal(one(stopped, ".th-foot .th-mix").getAttribute("aria-expanded"), "true");
assert.deepEqual(glows(await up([main])), [false, false]);
assert.ok(/\.th-mix\[aria-expanded="true"\]::after \{ display: none; \}/.test(readFileSync("src/reset/css/mixes.css", "utf8")));
