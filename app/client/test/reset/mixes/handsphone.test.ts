// A phone's hands row (SC78): what is being done and its bar, a tap on it opens the mix, and the mix's name is the list of mixes.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { UPRIGHT } from "../../../src/ui/layout";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const base = payload<Wire["Shown"]>("first_day").view;
const [one, two] = base.cards as [Wire["Card"], Wire["Card"]];
const part = (card: string, share: number) => ({ kind: "card" as const, card, share, name: base.cards.find((c) => c.card === card)!.name, finished: false });
const main = { mix: "m", name: "Main", parts: [part(one.card, 6000), part(two.card, 4000)], retired: null };
const night = { ...main, mix: "n", name: "Night" };
const day = { ...base.days[0]!, active: "m", running: "m" };
const cards = [{ ...one, work: 40, ready_at: base.at + 30 }, { ...two, work: 40, ready_at: base.at + 10 }, ...base.cards.slice(2)];

const asked: unknown[] = [];
const up = (change: Partial<Wire["View"]>): Promise<Page> => page(["first_day"], (server) => {
  Object.assign(window, { matchMedia: (q: string) => ({ matches: q === UPRIGHT, addEventListener: () => undefined }) });
  const got = payload<Wire["Shown"]>("first_day"), sent = { ...got, view: { ...got.view, mixes: [main, night], days: [day], cards, queued: [], queued_on: null, ...change } };
  server.open = () => Promise.resolve(sent);
  server.act = (a) => { asked.push(a); return Promise.resolve(sent as Wire["Shown"]); };
});
const at = (p: Page, selector: string): FakeEl => p.root.querySelector(selector)!;

let p = await up({});
assert.equal(p.root.querySelectorAll(".work-page .to-day").length, 1, "the phone's row stands for the other one");
assert.equal(at(p, ".hands-job").textContent, two.name);   // the first to end
assert.equal(at(p, ".hands-done").style.transform, "scaleX(0.75)");
const pick = at(p, ".hands-pick");
assert.deepEqual(pick.children.map((o) => o.textContent), ["Main", "Night"]);
assert.equal(pick.value, "m");

// another mix from the list is put to work
pick.value = "n";
pick.dispatchEvent(new FakeEvent("change"));
await wait(20);
assert.ok(JSON.stringify(asked).includes(JSON.stringify({ kind: "run_mix", owner: day.owner, mix: "n" })), JSON.stringify(asked));

at(p, ".hands-now").click();
await wait(20);
assert.ok(at(p, ".mix-page"));

// what nothing can take is said beside the mix's name (SC43)
p = await up({ bar: { claims: [], hands: null, idle: 5960, empty: [one.card] } });
assert.equal(at(p, ".hands-idle").textContent, "idle 60%");
p = await up({ bar: { claims: [], hands: null, idle: 1000, empty: [] } });
assert.equal(at(p, ".hands-idle").textContent, "");

// on the slim row only one of idle, the full store and the time left stands (SC43)
const full = [{ card: one.card, store: "s", name: "clay", wasted: 1, one: null }], left = (): string => at(p, ".hands-left").textContent;
p = await up({ days: [{ ...day, full }] });
assert.equal(left(), "Full: clay");
p = await up({ days: [{ ...day, full }], bar: { claims: [], hands: null, idle: 5960, empty: [two.card] } });
assert.deepEqual([at(p, ".hands-idle").textContent, left()], ["idle 60%", ""]);
p = await up({ bar: { claims: [], hands: null, idle: 5960, empty: [two.card] } });
assert.equal(left(), "");
p = await up({});
assert.ok(left() !== "");

// with no mix yet the row is the way to the first
p = await up({ mixes: [], days: [{ ...day, active: null, running: null }] });
assert.ok(at(p, ".hands-pick").hidden && at(p, ".to-day").className.includes("first"));
