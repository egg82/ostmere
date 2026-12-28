// The Rules tab (SC75): one day's list on a tab of its own, the rule that is on marked, a tap on a rule's mix, and the ways to it.
import assert from "node:assert/strict";
import { FakeEvent, fakeDocument, type FakeEl } from "../../fake-dom";
import { changed, page, wait, type Page, choose } from "../page";
import { atRest, press, rows } from "./rules";

const one = (p: Page, selector: string): FakeEl => p.root.querySelector(selector)!;
const all = (p: Page, selector: string): FakeEl[] => p.root.querySelectorAll(selector);
const opened = async (rules: boolean, days = 4): Promise<Page> => {
  const p = await page(["largest_mix"], (server) => {
    const open = server.open.bind(server);
    server.open = async () => changed(await open(), (v) => ({ ...v, days: v.days.slice(0, days), screens: v.screens.filter((s) => rules || s.screen !== "rules") }));
  });
  await wait();
  return p;
};

// shut: an empty slot, no list anywhere and no button to one
const shut = await opened(false);
assert.ok(one(shut, '.tab[data-tab="rules"]').hidden);
press(one(shut, ".th-edit"));
await wait();
assert.equal(all(shut, ".rule-row").length, 0, "the editor has no list");
assert.ok(all(shut, ".to-rules").every((b) => b.hidden));

const p = await opened(true);
assert.equal(all(p, ".rule-row").length, 0, "no list before the tab");
press(one(p, '.tab[data-tab="rules"]'));
await wait();
assert.equal(all(p, ".rule-row").length, 4);
assert.equal(rows(p).map((r) => atRest(r)[4]).filter((why) => why!.startsWith("on now")).length, 1);
assert.ok(atRest(rows(p)[0]!)[4]!.startsWith("on now"), "the one the view names");
const who = one(p, ".rules-page .head-pick");
assert.ok(!who.hidden, "others have days");
choose(p, ".rules-page .head-pick", p.held.view!.days[1]!.owner);
await wait();
assert.deepEqual(rows(p).map((r) => atRest(r)[1]), ["Otherwise"], "their list, not the player's");
choose(p, ".rules-page .head-pick", "player");
await wait();

// a rule's mix opens that mix, and Back leaves the keyboard on that rule
const rule = all(p, ".rule-mix")[1]!;
rule.focus();
press(rule);
await wait();
assert.equal(one(p, ".mt-mix > .th-name").textContent, p.held.view!.mixes.find((m) => m.mix === "m1")!.name);
fakeDocument.activeElement = null;   // as a browser does once the list leaves the page
press(one(p, ".mix-head .head-sign"));
await wait();
assert.equal(all(p, ".mix-page").length, 0);
assert.ok(fakeDocument.activeElement === rule, "back on the rule, not on the mix's row");
press(all(p, ".rule-mix")[1]!);
await wait();
// the editor's button leads back to the list, and Back returns to the editor
press(one(p, ".mt-foot .to-rules"));
await wait();
assert.equal(all(p, ".mix-page").length, 0);
assert.equal(all(p, ".rule-row").length, 4);
press(one(p, ".trail-bar button"));
await wait();
assert.equal(all(p, ".mix-page").length, 1);

// one person alone: no row of names
const alone = await opened(true, 1);
press(one(alone, '.tab[data-tab="rules"]'));
await wait();
assert.ok(one(alone, ".rules-page .own-pick").hidden);

// a mix whose card is gone still reads by its name in the rule that runs it
const retired = await page(["largest_mix"], (server) => {
  const open = server.open.bind(server);
  server.open = async () => changed(await open(), (v) => ({ ...v, mixes: v.mixes.map((m) => (m.mix === "m2" ? { ...m, retired: { id: "c01", name: "Repaint the north shed (2)", heir: { id: "c02", name: "Limewash" } } } : m)) }));
});
retired.root.querySelector('.tab[data-tab="rules"]')!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
await wait();
assert.equal(atRest(rows(retired)[0]!)[3], "Sundays");
