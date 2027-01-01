// What an answer costs (SC17): what all of them share stands once over them, under each what sets it apart, each store now and after.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";

type Answer = Wire["Answer"];
type Price = Wire["Price"];
const ITEM = 3_600_000;
const shown = payload<Wire["Shown"]>("questions");
const price = (name: string, need: number, have: number): Price => ({ store: name, name, one: null, need_units: need * ITEM, have_units: have * ITEM, laid_units: 0, gathering: null });
const none = { cost: [], work_name: null, work_one: null, cost_work: 0, blocked: null, stands: false };
const plain = (more: Partial<Answer>[], v = shown.view): Wire["View"] =>
  ({ ...v, questions: v.questions.map((q) => (q.question === "q1" ? { ...q, answers: more.map((a, i) => ({ ...q.answers[i]!, ...none, ...a })) } : q)) });

async function up(answers: Partial<Answer>[]): Promise<Page> {
  const p = await page(["questions"]);
  p.held.take(changed(shown, () => plain(answers)));
  await wait();
  p.root.querySelector(".all-waiting")!.click();
  p.root.querySelector('[data-question="q1"]')!.click();
  return p;
}
const read = (n: FakeEl): string[] => n.querySelectorAll(".price").map((r) => {
  r.querySelectorAll(".heard-only").forEach((h) => { h.remove(); });
  return r.textContent;
});
const over = (p: Page): string[] => p.root.querySelectorAll(".cost.shared").flatMap(read);
const under = (p: Page): string[][] => p.root.querySelectorAll(".answer").map((a) => a.querySelectorAll(".cost").flatMap(read));

const wood = price("wood", 3, 11), rope = price("rope", 5, 2);
let p = await up([{ cost: [wood, price("tar", 1, 4)] }, { cost: [wood] }, { cost: [price("tar", 2, 4), wood] }]);
assert.deepEqual(over(p), ["wood 11 → 8"]);
assert.deepEqual(under(p), [["tar 4 → 3"], [], ["tar 4 → 2"]]);
assert.equal(p.root.querySelectorAll(".answer .cost").length, 2, "an answer with nothing of its own has no line");

p = await up([{ cost: [wood] }, { cost: [] }]);
assert.deepEqual([over(p), under(p)], [[], [["wood 11 → 8"], []]], "one costs nothing: nothing is shared");
p = await up([{ cost: [wood] }]);
assert.deepEqual([over(p), under(p)], [[], [["wood 11 → 8"]]], "one answer alone has its own");
const job = { stages_left: 6, cost: [price("stones", 36, 20)] };
p = await up([{ starts: job }, { starts: job, cost: [wood] }]);
assert.deepEqual([over(p), p.root.querySelector(".cost.shared .stages")?.textContent, under(p)], [["stones 20 / 36"], "×6", [[], ["wood 11 → 8"]]], "a job that starts with each of them");
p = await up([{ starts: job }, { starts: { ...job, stages_left: 1 } }]);
assert.deepEqual([over(p), under(p).length, p.root.querySelectorAll(".answer .stages").length], [[], 2, 1], "another job's is its own, and one stage has no count");
assert.equal(p.root.querySelectorAll(".cost .short").length, 0, "nor is it marked as short");
assert.equal(p.root.querySelectorAll('.pick[aria-disabled="true"]').length, 0, "short of the job's goods greys nothing");
const hours = { work_name: "hours of work", cost_work: 7200 };
p = await up([hours, { ...hours, cost: [wood] }]);
assert.deepEqual([over(p), under(p)], [["2 hours of work"], [[], ["wood 11 → 8"]]]);

// a store that is short says so in its row alone, wherever that stands
const lacks = { reason: null, unmet: [], halves: [], waits_for: [], unfelt: null, short: [{ store: "rope", name: "rope", one: null, units: 3 * ITEM }] };
p = await up([{ cost: [rope], blocked: lacks }, { cost: [rope, wood], blocked: lacks }]);
assert.deepEqual([over(p), under(p)], [["rope 2 / 5"], [[], ["wood 11 → 8"]]]);
assert.equal(p.root.querySelectorAll(".cost.shared .price.short").length, 1);
assert.equal(p.root.querySelectorAll(".why-not").length, 0);
const first = p.root.querySelector(".pick")!, says = first.getAttribute("aria-describedby")!.split(" ");
assert.ok(says.includes("answers-share"), "the button is described by what is shared too");
first.click();
assert.ok(p.root.querySelector(".price.short")!.classList.contains("here"), "a press on it points to what is short");

// more than four: the short ones first, and the rest by a tap, which stays open as the numbers move
const many = [...["a", "b", "c", "d", "e"].map((n) => price(n, 1, 9)), rope];
p = await up([{ cost: many }, {}]);
assert.deepEqual(under(p)[0], ["rope 2 / 5", "a 9 → 8", "b 9 → 8", "c 9 → 8"]);
const rest = (): FakeEl => p.root.querySelector(".cost-rest")!;
assert.deepEqual([rest().textContent, rest().getAttribute("aria-expanded")], ["+2", "false"]);
rest().click();
assert.deepEqual(under(p)[0], ["rope 2 / 5", "a 9 → 8", "b 9 → 8", "c 9 → 8", "d 9 → 8", "e 9 → 8"]);
assert.equal(p.root.querySelectorAll('.pick[aria-pressed="true"]').length, 0, "it picks nothing");
p.held.take(changed(shown, () => plain([{ cost: many.map((m) => ({ ...m, have_units: 8 * ITEM })) }, {}])));
await wait();
assert.equal(under(p)[0]!.length, 6);
p.root.querySelector(".pick")!.click();
assert.equal(p.root.querySelector(".chosen > span")!.textContent.split(", ").length, 4, "the bar at the foot has no list of six");
