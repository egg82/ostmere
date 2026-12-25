// "New mix" closes every list of mixes, opens an empty editor, only saves, and goes back to where it was asked from (SC75, SC78).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { changed, choose, page, payload, pickerAt, wait, type Page } from "../page";

const NEW = "New mix";
const NEEDS: Wire["View"]["rule_needs"] = [
  { need: "n01", name: "damp", met_by: [{ id: "c02", name: "Repaint the long fence" }] },
  { need: "n02", name: "cold", met_by: [] },
];
const base = payload<Wire["Shown"]>("quiet").view;
const all = (p: Page, selector: string): FakeEl[] => p.root.querySelectorAll(selector);
const one = (p: Page, selector: string): FakeEl => p.root.querySelector(selector)!;
const press = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };
const button = (p: Page, says: string): FakeEl => all(p, "button").find((b) => b.textContent === says)!;
const texts = (p: Page, selector: string): string[] => pickerAt(p, selector).options.map((o) => o.textContent);
const rows = (p: Page): string[] => all(p, ".mix-row").map((n) => n.querySelector(".row-name")!.children[0]!.textContent);
const editing = (p: Page): boolean => p.root.querySelector(".mix-page") !== null;
const sent = (p: Page): string[] => p.server.asked.map((a) => a.action.kind);

/** A server that keeps the mixes and rules it is sent. `change` sets the save it starts from. */
async function up(change: (v: Wire["View"]) => Wire["View"] = (v) => v): Promise<Page> {
  let view = change(structuredClone({ ...base, rule_needs: NEEDS, days: base.days.map((d) => ({ ...d, passed: [], rules: [] })) }));
  return page(["quiet"], (server) => {
    const open = server.open.bind(server);
    server.open = async () => changed(await open(), () => structuredClone(view));
    server.act = (body) => {
      server.asked.push(body);
      const a = body.action;
      if (a.kind === "save_mix") {
        const was = view.mixes.find((m) => m.mix === a.mix);
        const saved = { mix: a.mix, name: a.name ?? was!.name, parts: a.parts, retired: null };
        view = { ...view, mixes: was ? view.mixes.map((m) => (m === was ? saved : m)) : [...view.mixes, saved] };
      }
      if (a.kind === "set_rules") view = { ...view, days: view.days.map((d) => (d.owner === a.owner ? { ...d, rules: a.rules } : d)) };
      view = { ...view, actions: view.actions + 1 };
      return server.open();
    };
  });
}
const addCard = (p: Page): void => {
  if (all(p, ".mix-tile").length === 0) press(button(p, "Add"));
  press(all(p, ".mix-tile")[0]!);
};
const save = async (p: Page): Promise<void> => { press(button(p, "Save")); await wait(20); };

// 1: the last entry of the list in the editor's head and on a phone's row, however many mixes there are
let p = await up();
press(all(p, "button.to-day, .to-day button")[0]!);
assert.equal(texts(p, ".mix-pick").at(-1), NEW);
assert.equal(texts(p, ".mix-pick").length, base.mixes.length + 1);
press(button(p, "\u2039"));

// 2 and 4: it opens empty and unnamed, the name follows the cards, saving only saves it and goes back
choose(p, ".mix-entry .hands-pick", "");
assert.ok(editing(p));
assert.deepEqual(rows(p), [], "no cards");
assert.equal(pickerAt(p, ".mix-pick").value, "");
assert.equal(button(p, "Save").disabled, true, "nothing to save yet");
addCard(p);
const [card] = rows(p);
assert.equal(texts(p, ".mix-pick").at(-1), card, "the name follows its cards");
await save(p);
assert.deepEqual(sent(p), ["save_mix"], "never put to work");
assert.equal((p.server.asked[0]!.action as { name: string }).name, card);
assert.ok(!editing(p), "back where it was asked from");

// begun and left, then asked for again: it starts empty, and the old mix was never touched
choose(p, ".mix-entry .hands-pick", "");
addCard(p);
press(button(p, "\u2039"));
choose(p, ".mix-entry .hands-pick", "");
assert.deepEqual(rows(p), []);
press(button(p, "\u2039"));
press(all(p, "button.to-day, .to-day button")[0]!);
assert.ok(pickerAt(p, ".mix-pick").value !== "", "the row opens the mix at work again");

// from the head's list, saving comes back to the mix that was open
const was = pickerAt(p, ".mix-pick").value;
choose(p, ".mix-pick", "");
addCard(p);
await save(p);
assert.ok(editing(p));
assert.equal(pickerAt(p, ".mix-pick").value, was);

// "save as a new mix" only saves too, and shows the copy
p = await up();
press(all(p, "button.to-day, .to-day button")[0]!);
press(button(p, "Save as new"));
one(p, ".mix-ask").dispatchEvent(new FakeEvent("submit"));
await wait(20);
assert.deepEqual(sent(p), ["save_mix"]);
assert.equal(pickerAt(p, ".mix-pick").value, (p.server.asked[0]!.action as { mix: string }).mix);

// saving an old mix that isn't on only saves it, and the page stays on it: the list is what puts a mix to work
p = await up((v) => ({ ...v, mixes: [...v.mixes, { ...v.mixes[0]!, mix: "other", name: "Other" }] }));
press(all(p, "button.to-day, .to-day button")[0]!);
const off = "other";
choose(p, ".mix-pick", off);
assert.equal(button(p, "Save").disabled, true, "nothing is edited, so there is nothing to save");
press(all(p, ".row-less, .row-more")[0]!);
await save(p);
assert.deepEqual(sent(p), ["save_mix"]);
assert.equal(pickerAt(p, ".mix-pick").value, off);
press(button(p, "\u2039"));
assert.deepEqual(texts(p, ".mix-entry .hands-pick"), [...base.mixes.map((m) => m.name), "Other", NEW], "a wide page's list");
choose(p, ".mix-entry .hands-pick", off);
await wait(20);
assert.deepEqual(sent(p), ["save_mix", "run_mix"]);

// the first mix of a day that has none goes to work
p = await up((v) => ({ ...v, mixes: [], days: v.days.map((d) => ({ ...d, active: null, running: null })) }));
press(all(p, "button.to-day, .to-day button")[0]!);
addCard(p);
await save(p);
assert.deepEqual(sent(p), ["save_mix", "run_mix"]);

// 5 and 6: needs, then stores; a need offers the mixes, New mix and the jobs, and only a card that meets it comes picked
const rules = async (change?: (v: Wire["View"]) => Wire["View"]): Promise<Page> => {
  const got = await up((v) => ({ ...(change?.(v) ?? v), cards: v.cards.map((c) => ({ ...c, queue_as: c.queue_as ?? "tap" })) }));
  press(one(got, '.tab[data-tab="rules"]'));
  await wait();
  press(one(got, ".rule-make"));
  return got;
};
p = await rules();
const stores = base.stores.map((s) => s.store);
assert.deepEqual(pickerAt(p, ".rule-store").offered.slice(0, 2), ["need n01", "need n02"]);
assert.ok(stores.includes(pickerAt(p, ".rule-store").offered[2]!));
const jobs = base.cards.map((c) => `tap ${c.card}`);
const mixes = base.mixes.map((m) => `mix ${m.mix}`);
assert.deepEqual(pickerAt(p, ".rule-use").offered, [...mixes, "new", ...jobs]);
assert.equal(pickerAt(p, ".rule-use").value, "tap c02");
choose(p, ".rule-store", "need n02");
assert.equal(pickerAt(p, ".rule-use").value, "", "nothing is picked");
assert.equal(one(p, ".rule-add").disabled, true);
assert.deepEqual(pickerAt(p, ".rule-use").offered, [...mixes, "new", ...jobs]);
choose(p, ".rule-use", jobs[0]!);
assert.equal(one(p, ".rule-add").disabled, false);
choose(p, ".rule-store", stores[0]!);
assert.deepEqual(pickerAt(p, ".rule-use").offered, [...mixes, "new", ...jobs]);

// 3: from a rule, saving comes back to it with the new mix picked and all that was set
p = await rules();
choose(p, ".rule-store", stores[1]!);
choose(p, ".rule-side", "over");
Object.assign(one(p, ".rule-level"), { value: "80" });
one(p, ".rule-level").dispatchEvent(new FakeEvent("change"));
const set = (): unknown[] => [pickerAt(p, ".rule-store").value, pickerAt(p, ".rule-side").value, Reflect.get(one(p, ".rule-level"), "value"), Reflect.get(one(p, ".rule-until"), "value")];
const before = set(), used = pickerAt(p, ".rule-use").value;
choose(p, ".rule-use", "new");
assert.ok(editing(p));
assert.deepEqual(rows(p), []);
press(button(p, "\u2039"));
assert.ok(!editing(p));
assert.deepEqual([set(), pickerAt(p, ".rule-use").value, sent(p)], [before, used, []], "left unsaved, the rule is as it was");
choose(p, ".rule-use", "new");
addCard(p);
await save(p);
assert.ok(!editing(p));
const made = (p.server.asked[0]!.action as { mix: string }).mix;
assert.deepEqual([set(), pickerAt(p, ".rule-use").value, sent(p)], [before, `mix ${made}`, ["save_mix"]]);
press(one(p, ".rule-add"));
await wait(20);
assert.equal((p.server.asked.at(-1)!.action as { rules: { mix: string }[] }).rules[0]!.mix, made);
