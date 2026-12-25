// "New mix" closes every list of mixes, opens an empty editor, only saves, and goes back to where it was asked from (SC75, SC78).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, fakeDocument, type FakeEl } from "../../fake-dom";
import { changed, choose, page, payload, pickerAt, wait, type Page } from "../page";
import { offered, pick, picked, reads, rows as ruleRows, type } from "./rules";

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

// 1: the last entry of the list in the editor's head and in the wide head, however many mixes there are
let p = await up();
press(one(p, ".th-edit"));
assert.equal(texts(p, ".mix-pick").at(-1), NEW);
assert.equal(texts(p, ".mix-pick").length, base.mixes.length + 1);
press(button(p, "\u2039"));

// 2 and 4: it opens empty and unnamed, the name follows the cards, saving only saves it and goes back
press(one(p, ".mix-new"));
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
press(one(p, ".mix-new"));
addCard(p);
press(button(p, "\u2039"));
press(one(p, ".mix-new"));
assert.deepEqual(rows(p), []);
press(button(p, "\u2039"));
press(one(p, ".th-edit"));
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
press(one(p, ".th-edit"));
press(button(p, "Save as new"));
one(p, ".mix-ask").dispatchEvent(new FakeEvent("submit"));
await wait(20);
assert.deepEqual(sent(p), ["save_mix"]);
assert.equal(pickerAt(p, ".mix-pick").value, (p.server.asked[0]!.action as { mix: string }).mix);

// saving an old mix that isn't on only saves it, and the page stays on it: the list is what puts a mix to work
p = await up((v) => ({ ...v, mixes: [...v.mixes, { ...v.mixes[0]!, mix: "other", name: "Other" }] }));
press(one(p, ".th-edit"));
const off = "other";
choose(p, ".mix-pick", off);
assert.equal(button(p, "Save").disabled, true, "nothing is edited, so there is nothing to save");
press(all(p, ".row-less, .row-more")[0]!);
await save(p);
assert.deepEqual(sent(p), ["save_mix"]);
assert.equal(pickerAt(p, ".mix-pick").value, off);
press(button(p, "\u2039"));
assert.deepEqual(all(p, ".th-head .tq-name").map((n) => n.textContent), [...base.mixes.map((m) => m.name), "Other"], "a wide page's list");
assert.equal(one(p, ".th-head .mix-new").textContent, NEW);
press(all(p, ".th-head .tq-pick").at(-1)!);
await wait(20);
assert.deepEqual(sent(p), ["save_mix", "run_mix"]);

// the first mix of a day that has none goes to work
p = await up((v) => ({ ...v, mixes: [], days: v.days.map((d) => ({ ...d, active: null, running: null })) }));
press(one(p, ".th-head .first"));
addCard(p);
await save(p);
assert.deepEqual(sent(p), ["save_mix", "run_mix"]);

// 5 and 6: needs, then stores; a need offers the mixes, New mix and the jobs, and only a card that meets it comes picked
const rules = async (change?: (v: Wire["View"]) => Wire["View"]): Promise<[Page, FakeEl]> => {
  const got = await up((v) => ({ ...(change?.(v) ?? v), cards: v.cards.map((c) => ({ ...c, queue_as: c.queue_as ?? "tap" })) }));
  press(one(got, '.tab[data-tab="rules"]'));
  await wait();
  press(one(got, ".rule-make"));
  return [got, ruleRows(got)[0]!];
};
let row: FakeEl;
[p, row] = await rules();
const stores = base.stores.map((s) => s.store);
assert.deepEqual(offered(row, "when").slice(0, 2), ["need n01", "need n02"]);
assert.deepEqual(offered(row, "when").slice(2, 4), ["season dry", `store ${stores[0]}`]);
const jobs = base.cards.map((c) => `tap ${c.card}`);
const mixes = base.mixes.map((m) => `mix ${m.mix}`);
const addButton = (): string | null => row.querySelector(".rule-add")!.getAttribute("aria-disabled");
assert.deepEqual(offered(row, "use"), [...mixes, "new", ...jobs]);
assert.equal(picked(row, "use"), "tap c02");
pick(row, "when", "need n02");
assert.equal(picked(row, "use"), "", "nothing is picked");
assert.equal(addButton(), "true");
assert.deepEqual(offered(row, "use"), [...mixes, "new", ...jobs]);
pick(row, "use", jobs[0]!);
assert.equal(addButton(), "false");
pick(row, "when", `store ${stores[0]}`);
assert.deepEqual(offered(row, "use"), [...mixes, "new", ...jobs]);

// 3: from a rule, saving comes back to it with the new mix picked and all that was set
[p, row] = await rules();
pick(row, "when", `store ${stores[1]}`);
press(row.querySelector(".rule-over")!);
type(row, "at", "80");
const set = (): unknown[] => [picked(row, "when"), row.querySelector(".rule-over")!.getAttribute("aria-pressed"), reads(row, "at"), reads(row, "until")];
const before = set(), used = picked(row, "use");
assert.deepEqual(before.slice(0, 3), [`store ${stores[1]}`, "true", ["160", "80%", "share"]]);
pick(row, "use", "new");
assert.ok(editing(p));
assert.deepEqual(rows(p), []);
press(button(p, "\u2039"));
assert.ok(!editing(p));
row = ruleRows(p)[0]!;
assert.deepEqual([set(), picked(row, "use"), sent(p)], [before, used, []], "left unsaved, the rule is as it was");
pick(row, "use", "new");
addCard(p);
await save(p);
assert.ok(!editing(p));
row = ruleRows(p)[0]!;
const made = (p.server.asked[0]!.action as { mix: string }).mix;
assert.deepEqual([set(), picked(row, "use"), sent(p)], [before, `mix ${made}`, ["save_mix"]]);
press(row.querySelector(".rule-add")!);
await wait(20);
assert.equal((p.server.asked.at(-1)!.action as { rules: { mix: string }[] }).rules[0]!.mix, made);

// the focus goes into the editor, to its first control, and comes back to a button that is on screen: the list's own, since its
// entry is shut away, and so is the head's "New mix" once there is a mix
const focused = (): FakeEl => fakeDocument.activeElement!;
const onScreen = (): boolean => { for (let n: FakeEl | null = focused(); n; n = n.parentElement) if (n.hidden) return false; return true; };
p = await up();
one(p, ".mix-new").focus();
press(one(p, ".mix-new"));
assert.equal(focused(), one(p, ".mix-page").querySelector("button"));
press(button(p, "\u2039"));
assert.deepEqual([focused(), onScreen()], [one(p, ".th-mix"), true]);
p = await up((v) => ({ ...v, mixes: [], days: v.days.map((d) => ({ ...d, active: null, running: null })) }));
one(p, ".first").focus();
press(one(p, ".first"));
assert.equal(focused(), one(p, ".mix-page").querySelector("button"));
addCard(p);
await save(p);
assert.deepEqual([focused(), onScreen()], [one(p, ".th-mix"), true]);
