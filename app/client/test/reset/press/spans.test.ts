// A press that a new view arrives in the middle of: a browser sends no click when what was pressed has left the page before the
// finger is up, so nothing is drawn from the server under a finger that is down.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { UPRIGHT } from "../../../src/ui/layout";
import { FakeEvent, fakeDocument, type FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

type View = Wire["View"];
const hard = payload<Wire["Shown"]>("place/hard").view;
const { queued } = payload<Wire["Shown"]>("largest_mix").view;
const RENAMED = "Sundry";
// the goal is on every page
const send = (p: Page, change: (v: View) => void = (v) => { v.goal!.text = RENAMED; }): void => {
  const view = structuredClone(p.held.view!);
  change(view);
  p.held.take({ kind: "view", view });
};
const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const deepest = (n: FakeEl): FakeEl => { const inner = n.children.find((c) => !c.hidden); return inner ? deepest(inner) : n; };
const drawn = (p: Page): boolean => p.root.textContent.includes(RENAMED);

/** As a browser does it: the click goes to what was pressed, if it is in the page still. */
function up(on: FakeEl): boolean {
  (on.isConnected ? on : fakeDocument.body).dispatchEvent(new FakeEvent("pointerup", { button: 0 }));
  const stands = on.isConnected;
  if (stands) on.click();
  return stands;
}

const KINDS: Record<string, string> = {
  "the mix's Edit": ".th-edit", "the list of mixes": ".th-head .th-mix", "a mix in the list": ".th-head .tq-pick", "a mix's Edit in the list": ".th-head .tq-side", "a tab": '.tab[data-tab="book"]', "a card": ".card-tap", "a card's sheet": ".card-more",
  "the stores": '.tab[data-tab="stores"]', "a store": ".store-rate", "a question": ".question-row", "the Book's Settings": ".sm-more", "a cell at the rail's foot": ".foot .sm-cell", "a way in a card": ".card-place .way", "a phone's mix": ".th-foot .th-mix", "a phone's Next": ".th-foot .th-next", "a mix in a phone's list": ".th-foot .tq-pick",
};
for (const [kind, sel] of Object.entries(KINDS)) {
  const p = await page(["place/hard"], () => {
    if (sel.startsWith(".th-foot")) Object.assign(window, { matchMedia: (q: string) => ({ matches: q === UPRIGHT, addEventListener: () => undefined }) });
  });
  send(p, (v) => { v.queued = queued; });
  if (sel === ".store-rate") p.root.querySelector(KINDS["the stores"]!)!.click();
  if (sel === ".sm-more") p.root.querySelector('.tab[data-tab="book"]')!.click();
  if (/ \.tq-/.test(sel)) p.root.querySelector(sel.replace(/ .*/, " .th-mix"))!.click();
  const on = p.root.querySelectorAll(sel).find(seen);
  assert.ok(on, `${kind}: no ${sel} on screen`);
  const node = deepest(on);
  let clicks = 0;
  let told = 0;
  p.held.onChange(() => { told += 1; });
  on.addEventListener("click", () => { clicks += 1; });
  node.dispatchEvent(new FakeEvent("pointerdown", { button: 0 }));
  send(p);
  assert.ok(!drawn(p), `${kind}: drawn under the finger`);
  assert.ok(up(node), `${kind}: what was pressed left the page`);
  assert.equal(clicks, 1, kind);
  await wait(80);
  assert.ok(told > 0, `${kind}: the page is told once the finger is up`);
}

// Space held down on a button is a press too: its click comes as the key comes up
const key = (on: FakeEl, type: string, k = " "): boolean => on.dispatchEvent(Object.assign(new FakeEvent(type), { key: k }));
for (const sel of [".card-tap", '.tab[data-tab="book"]']) {
  const p = await page(["place/hard"]);
  const on = p.root.querySelectorAll(sel).find(seen)!;
  let clicks = 0;
  on.addEventListener("click", () => { clicks += 1; });
  key(on, "keydown");
  send(p);
  await wait(80);
  assert.ok(!drawn(p), `${sel}: drawn under the key`);
  key(on, "keyup");
  assert.ok(on.isConnected, `${sel}: what was pressed left the page`);
  on.click();
  assert.equal(clicks, 1, sel);
  await wait(80);
  assert.ok(drawn(p), `${sel}: the page is told once the key is up`);
}
// a key whose end goes elsewhere, the focus with it, holds nothing on, and no other key holds anything
for (const [k, end] of [[" ", true], ["Tab", false]] as const) {
  const p = await page(["place/hard"]);
  const on = p.root.querySelectorAll(".card-tap").find(seen)!;
  key(on, "keydown", k);
  if (end) on.dispatchEvent(new FakeEvent("blur"));
  send(p);
  await wait(80);
  assert.ok(drawn(p), k);
}

// only the last of those that came is drawn, and a finger down again at once holds it on
let p = await page(["place/hard"]);
const tab = (): FakeEl => p.root.querySelector('.tab[data-tab="work"]')!;
const finger = (type: string, more: Record<string, unknown> = { button: 0 }): void => { tab().dispatchEvent(new FakeEvent(type, more)); };
finger("pointerdown");
send(p, (v) => { v.goal!.text = "First"; });
send(p);
finger("pointerup");
finger("pointerdown");
await wait(80);
assert.ok(!drawn(p));
finger("pointerup");
await wait(80);
assert.ok(drawn(p) && !p.root.textContent.includes("First"));

// a finger whose end was never heard (a menu of the browser's took it) holds nothing on; nor does the other button
p = await page(["place/hard"]);
finger("pointerdown");
send(p);
finger("pointermove", { buttons: 1 });
await wait(80);
assert.ok(!drawn(p));
finger("pointermove", { buttons: 0 });
await wait(80);
assert.ok(drawn(p));
p = await page(["place/hard"]);
finger("pointerdown", { button: 2 });
send(p);
assert.ok(drawn(p));

// what is pressed is what the screen says, not what has come since: the press is sent as made against the view on screen
p = await page(["place/hard"]);
const card = hard.cards[0]!;
finger("pointerdown");
send(p, (v) => { v.actions += 1; v.cards[0]!.stage += 1; });
void p.actions.act({ kind: "send", card: card.card, person_ids: [] }).catch(() => null);
finger("pointerup");
await wait(20);
assert.equal(p.server.asked.at(-1)?.after, hard.actions);
