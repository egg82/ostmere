// The job that the hands are on, when no mix and no entry of Next has it: a rule runs it, or a tap started it. Its row is filled and
// takes no press, and the phone's strip names it, with "rule n" where the mix's name stands.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { UPRIGHT } from "../../../src/ui/layout";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

type Card = Wire["Card"];
const base = payload<Wire["Shown"]>("first_day").view;
const main = { mix: "m", name: "Main", parts: [{ kind: "card" as const, card: base.cards[1]!.card, share: 10_000, name: base.cards[1]!.name, finished: false }], retired: null };
const line: Card = { ...base.cards[0]!, queue_as: "run", work: 40, progress: { since: base.at, done_ms: 30000, gain_ms: 1000, whole_ms: 40000 }, ready_at: base.at + 10, group: "could_start", blocked: null, unmet_need: null, price: [], changes: [] };
const day = { ...base.days[0]!, active: "m", running: null, job: line.card, rule_on: 1 };

const up = (change: Partial<Wire["View"]>, card: Partial<Card> = {}, phone = true): Promise<Page> => page(["first_day"], (server) => {
  Object.assign(window, { matchMedia: (q: string) => ({ matches: phone && q === UPRIGHT, addEventListener: () => undefined }) });
  const got = payload<Wire["Shown"]>("first_day");
  const view = { ...got.view, mixes: [main], days: [day], cards: [{ ...line, ...card }, ...base.cards.slice(1)], queued: [], queued_on: null, ...change };
  server.open = () => Promise.resolve({ ...got, view });
});
const text = (p: Page, selector: string): string => p.root.querySelector(selector)!.textContent;
const tile = (p: Page): FakeEl => p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === line.card)!.closest(".work-card")!;
const strip = (p: Page): string[] => [text(p, ".th-job"), p.root.querySelector(".th-bar")!.children[0]!.style.width!, text(p, ".th-mix .th-name")];

// a rule runs a line: the strip names it and its rule, and the row is filled and no tap starts it
let p = await up({});
assert.deepEqual(strip(p), [line.name, "75%", "rule 2"]);
assert.ok(tile(p).classList.contains("running"));
assert.equal(tile(p).classList.contains("ready"), false);

// no end that anybody can say: it is named and filled all the same, and asks for nothing more
p = await up({}, { ready_at: null, progress: null, price: [{ store: "wood", name: "wood", one: "wood", laid_units: 0, need_units: 1000, have_units: 1000 }] });
assert.deepEqual(strip(p), [line.name, "0%", "rule 2"]);
assert.ok(tile(p).classList.contains("running"));
assert.equal(tile(p).querySelectorAll(".card-need").length, 0);

// by hand, with no rule: the job is named and the mix keeps its name
p = await up({ days: [{ ...day, rule_on: null }] });
assert.deepEqual(strip(p), [line.name, "75%", "Main"]);

// a rule's mix, and no one job: the mix's name, not the rule's
p = await up({ days: [{ ...day, job: null, running: "m" }] });
assert.equal(text(p, ".th-mix .th-name"), "Main");

// the wide head's button names what the rule runs, the rule small beside it, and the job isn't said twice; a tapped job is named under it
const wide = async (change: Partial<Wire["View"]>): Promise<string[]> => {
  const q = await up(change, {}, false);
  return [q.root.querySelector(".th-head .hands-job")?.textContent ?? "", text(q, ".th-head .th-mix .th-name")];
};
assert.deepEqual(await wide({}), ["", `${line.name} · rule 2`]);
assert.deepEqual(await wide({ days: [{ ...day, rule_on: null }] }), [line.name, "Main"]);
assert.deepEqual(await wide({ days: [{ ...day, job: null, running: "m" }] }), ["", "Main · rule 2"]);
assert.equal((await up({}, {}, false)).root.querySelector(".th-head .th-mix .th-by")!.textContent, " · rule 2");

// in the list it stands first, as what is on now; it is no mix to pick, and a tap on it opens the rules. The phone's has it too
for (const [phone, at] of [[false, ".th-head"], [true, ".th-foot"]] as const) {
  const q = await up({}, {}, phone);
  const [first, second] = q.root.querySelectorAll(`${at} .tq-row`) as [FakeEl, FakeEl];
  assert.deepEqual([first.querySelector(".tq-name")!.textContent, first.querySelector(".tq-note")!.textContent], [`${line.name} · rule 2`, "on now"]);
  assert.deepEqual([first.querySelector(".tq-pick")!.getAttribute("aria-pressed"), first.querySelector(".tq-side")], [null, null]);
  assert.equal(second.querySelector(".tq-name")!.textContent, "Main");
  first.querySelector(".tq-pick")!.dispatchEvent(new FakeEvent("click", { detail: 1 }));
  await wait(10);
  assert.ok(q.root.querySelector(".rules-page"), "the rules are open");
}
