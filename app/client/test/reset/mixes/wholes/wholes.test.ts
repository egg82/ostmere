// A mix's parts are said in whole percents that come to 100, idle time counted where there is any (827): the largest remainders get
// what rounding down leaves, a tie goes to the part that stands first, and none is rounded to nothing. What is saved stays exact.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { percents } from "../../../../src/game/mixes/mix";
import { rowSaid } from "../../../../src/reset/mixes/facts";
import { FakeEvent } from "../../../fake-dom";
import { page, payload, type Page } from "../../page";
import { all, idle, one, open, press, rows, save, shares } from "../editor/helpers";

assert.deepEqual(percents([3333, 3333, 3333]), [34, 33, 33]);
assert.deepEqual(percents([3333, 3333, 3334]), [33, 33, 34]);
assert.deepEqual(percents([2250, 2250, 2250, 3250]), [23, 23, 22, 32]);
assert.deepEqual(percents([9970, 30]), [99, 1]);
assert.deepEqual(percents([9999, 0.5, 0.5]), [98, 1, 1]);
assert.deepEqual(percents([5000, 0]), [100, 0]);
assert.deepEqual(percents([]), []);

const shown = payload<Wire["Shown"]>("mixes/small");
const cards = shown.view.cards.filter((c) => c.mixable && c.most === 0).slice(0, 3);
/** The percents of the wide head over the cards, as it stood before the last editor was opened. */
let entry: string[] = [];
const opened = async (...held: number[]): Promise<Page> => {
  const got = structuredClone(shown);
  const mix = got.view.mixes.find((m) => m.mix === got.view.days[0]!.active)!;
  mix.parts = held.map((share, i) => ({ kind: "card", card: cards[i]!.card, share, name: cards[i]!.name, finished: false }));
  const p = await page(["mixes/small", "mixes/small_after"], (server) => { server.open = () => Promise.resolve(got); });
  entry = all(p, ".th-parts b").map((b) => b.textContent);
  press(one(p, ".th-edit"));
  return p;
};
const heard = (p: Page): string => one(p, ".day-words > .heard-only").textContent;
const inList = (p: Page): string[] => all(p, ".mix-head .tq-row")[0]!.querySelector(".tq-jobs")!.children.map((n) => n.textContent.split(" ").at(-1)!);
const value = (p: Page, i: number): string => String(Reflect.get(rows(p)[i]!.querySelector(".row-share")!, "value"));

// thirds: the rows, the list and the wide head say the same, and there is no idle time
for (const held of [[3334, 3333, 3333], [3333, 3333, 3333]]) {
  const p = await opened(...held);
  assert.deepEqual([shares(p), idle(p), heard(p)], [["34%", "33%", "33%"], null, "idle 0%"]);
  assert.deepEqual([entry, inList(p)], [["34%", "33%", "33%"], ["34%", "33%", "33%"]]);
  assert.equal(save(p).hidden, true);
  for (const i of [2, 1, 0]) {
    open(p, i);
    assert.deepEqual(shares(p), ["34%", "33%", "33%"], "no row moves as another is opened");
  }
}

// idle time is counted among them
let p = await opened(2250, 2250, 2250);
assert.deepEqual([shares(p), idle(p), heard(p)], [["23%", "23%", "22%"], "32%", "idle 32%"]);
p = await opened(3300, 3300, 3300);
assert.deepEqual([shares(p), idle(p)], [["33%", "33%", "33%"], "1%"]);
p = await opened(9970, 30);
assert.deepEqual([shares(p), idle(p), entry], [["99%", "1%"], null, ["99%", "1%"]]);

// a percent opened to type and left as it was changes nothing
p = await opened(3333, 3333, 3334);
open(p, 0);
assert.equal(value(p, 0), "33");
const field = rows(p)[0]!.querySelector(".row-share")!;
field.dispatchEvent(new FakeEvent("focus"));
assert.equal(value(p, 0), "33.33", "it is typed as it is saved");
field.dispatchEvent(new FakeEvent("change"));
field.dispatchEvent(new FakeEvent("blur"));
assert.deepEqual([value(p, 0), shares(p), save(p).hidden, one(p, ".mt-undo").hidden], ["33", ["33%", "33%", "34%"], true, true]);

// a card's own share of the day is the number its row says; what comes through a mix inside is no row
const part = (card: string, share: number): Wire["Mix"]["parts"][number] => ({ kind: "card", card, share, name: null, finished: false });
const outer: Wire["Mix"] = { mix: "o", name: "o", retired: null, parts: [part("a", 3333), part("b", 3333), { kind: "mix", mix: "i", share: 3334 }] };
const inner: Wire["Mix"] = { mix: "i", name: "i", retired: null, parts: [part("b", 10_000)] };
assert.deepEqual(["a", "b", "c"].map((c) => rowSaid([outer, inner], "o", c)), ["33", null, null]);
const thirds: Wire["Mix"] = { mix: "t", name: "t", retired: null, parts: ["a", "b", "c"].map((c) => part(c, 3333)) };
assert.equal(rowSaid([thirds], "t", "a"), "34");
assert.equal(rowSaid([thirds], null, "a"), null);
