// An everyday job whose share comes through a mix inside the running one (792, SC24): no keys, a line for each such mix and a
// button that opens it at the job's row; Back returns to the card.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, openSheetOf, page, payload, wait } from "../page";
import { at, row, send, sheet, tap, type Card } from "../work/tiles";

const base = payload<Wire["Shown"]>("thirty_cards").view;
const JOB: Partial<Card> = { group: "every_day", one_tap: null, work: 0, mixable: true, tap_takes: 45, hour: { price: [], makes: [] } };
const part = (card: string, share: number): Wire["Part"] => ({ kind: "card", card, share, name: null, finished: false });
const inner = (mix: string, share: number): Wire["Part"] => ({ kind: "mix", mix, share });
const mix = (id: string, name: string, parts: Wire["Part"][]): Wire["Mix"] => ({ ...base.mixes[0]!, mix: id, name, retired: null, parts });
// x0 comes through two mixes and has a part of its own; x1 through one, which is two down; x2 has its own part alone
const MIXES = [
  mix("main", "Main", [part("x0", 1000), part("x2", 1000), inner("in", 5000), inner("two", 3000)]),
  mix("in", "In", [part("x0", 4000), part("x3", 6000)]),
  mix("two", "Two", [part("x0", 5000), inner("deep", 5000)]),
  mix("deep", "Deep", [part("x1", 10_000)]),
];
const view: Wire["View"] = at([JOB, JOB, JOB], { days: [{ ...base.days[0]!, owner: "player", running: "main", active: "main", job: null }], mixes: MIXES });

const p = await page(["thirty_cards"], (s) => {
  const { open } = s;
  s.open = async () => changed(await open.call(s), () => view);
});
const ask = (id: string) => sheet(p, id).querySelector(".card-ask")!;
const lines = (id: string): string[] => ask(id).querySelectorAll(".through-mix").map((n) => n.textContent);
const buttons = (id: string) => ask(id).querySelectorAll(".card-through button");
const shows = (id: string): boolean[] => [ask(id).querySelector("p")!.hidden, ask(id).querySelector(".mt-keys")!.hidden];

await tap(p, "x0");
assert.deepEqual(shows("x0"), [true, true]);
assert.deepEqual(lines("x0"), ["20% comes through In", "15% comes through Two"]);
assert.deepEqual(buttons("x0").map((b) => b.textContent), ["Change In", "Change Two", "Change Main"]);
// the number at the head is the whole share
assert.equal(row(p, "x0").querySelector(".card-foot")!.textContent, "45s");
sheet(p, "x0").close();

// the mix that has the job is named, however far in it is; with no part of its own the running one has no button
await tap(p, "x1");
assert.deepEqual(lines("x1"), ["15% comes through Deep"]);
assert.deepEqual(buttons("x1").map((b) => b.textContent), ["Change Deep"]);
sheet(p, "x1").close();

await tap(p, "x2");
assert.deepEqual(shows("x2"), [false, false]);
assert.equal(ask("x2").querySelector(".card-through")!.hidden, true);
sheet(p, "x2").close();

// a redraw keeps the button's node, so a press on it lands
await tap(p, "x0");
const first = buttons("x0")[0]!;
send(p, { ...view });
await wait();
assert.equal(buttons("x0")[0], first);

// each button opens its mix at this job's row, and the editor's Back is the card again
for (const [i, name] of [[0, "In"], [2, "Main"]] as const) {
  buttons("x0")[i]!.click();
  await wait(20);
  const editor = p.root.querySelector(".mix-page")!;
  assert.ok(editor, "no editor");
  assert.equal(editor.querySelector(".mt.open")!.dataset["part"], "card:x0");
  assert.ok(editor.textContent.includes(name));
  assert.equal(p.root.querySelectorAll(".game > .card-sheet").length, 0, "the sheet covers the editor");
  history.back();
  await wait(20);
  assert.equal(p.root.querySelector(".mix-page"), null);
  assert.ok(openSheetOf(p).textContent.includes("Change In"), "not back on the card");
  // one Back closed the editor, and no step is left over
  assert.ok(p.root.querySelectorAll(".trail-bar").every((n) => n.hidden));
}

// and by way of a link out of that editor: Back to the editor, and Back again to the card
buttons("x0")[0]!.click();
await wait(20);
p.root.querySelectorAll(".mix-page button").find((b) => b.textContent === "Rules")!.click();
await wait(20);
assert.equal(p.root.querySelector(".mix-page"), null);
history.back();
await wait(20);
assert.ok(p.root.querySelector(".mix-page"), "not back in the editor");
history.back();
await wait(20);
assert.ok(openSheetOf(p).textContent.includes("Change In"), "not back on the card");
