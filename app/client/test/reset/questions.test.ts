// Questions: seen on the home screen, answered only by a confirm, the three answers that can't be picked, and a save that moved on
// (SC16 to SC21).
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import { changeableCard, changeableOn } from "../../src/reset/questions/changeable";
import { caseOf, since } from "../../src/reset/questions/says";
import { itemsHeld, itemsNeeded } from "../../src/reset/shell/amounts";
import type { ScreenContext } from "../../src/reset/shell/screen";
import { wordIn, type WordId } from "../../src/reset/shell/words";
import type { FakeEl } from "../fake-dom";
import { changed, page, payload, until, wait } from "./page";

type Answer = Wire["Answer"];
const shown = payload<Wire["Shown"]>("questions");
const like = (text: string, wanted: RegExp): void => assert.ok(wanted.test(text), `${text} isn't ${wanted}`);
const one = (p: { root: FakeEl }, sel: string): FakeEl => { const n = p.root.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const pick = (p: { root: FakeEl }, a: string): FakeEl => one(p, `[data-answer="${a}"]`);
const rows = (p: { root: FakeEl }): (string | undefined)[] => p.root.querySelectorAll(".question-row").map((r) => r.dataset["question"]);

// the newest is on the home screen, the list is complete and oldest first, and back comes home
let p = await page(["questions"]);
assert.deepEqual(rows(p), ["q3"]);
one(p, ".all-waiting").click();
assert.deepEqual(rows(p), ["q1", "q2", "q3"]);
for (const r of p.root.querySelectorAll(".question-row")) like(r.textContent, /\w asks.*days? ago/);
assert.equal(p.root.querySelectorAll(".row-holds").length, 1);
one(p, '[data-question="q1"]').click();

// no single tap spends: a pick asks for nothing, a second pick changes it, the confirm sends it once
assert.equal(p.main().hidden, true);
pick(p, "a1").click();
pick(p, "a1").click();
await wait(5);
assert.equal(p.server.asked.length, 0);
assert.equal(one(p, ".chosen").textContent, "Red 4 buttons");
p.main().click(); p.main().click();
await until(() => p.server.asked.length > 0 && p.root.querySelector(".question-screen") === null);
assert.deepEqual(p.server.asked.map((a) => a.action), [{ kind: "answer", question: "q1", answer: "a1" }]);
assert.ok(p.root.querySelector(".question-screen") === null, "still on the question");

// after it: the reply is a scene, and what it took is on the home screen
p = await page(["questions", "asked/reply", "asked/answered"]);
one(p, ".all-waiting").click();
one(p, '[data-question="q1"]').click();
pick(p, "a1").click(); p.main().click();
await until(() => p.lines().length > 0);
assert.equal(p.lines().length, 1, "no reply");
p.main().click();
await until(() => rows(p).length === 2);
assert.deepEqual(rows(p), ["q2", "q3"], "not back on the list it was opened from");
like(one(p, ".given").textContent, /^Out of the stores: 4 buttons/);
one(p, ".foot-bar > .quiet-button").click();
like(one(p, ".given").textContent, /^Out of the stores: 4 buttons/);

// answered from the Book, it is told there and not on Tasks
p = await page(["questions", "book/visit_words", "asked/reply", "asked/answered"]);
const tabOf = (id: string): FakeEl => one(p, `.tab[data-tab="${id}"]`);
tabOf("book").click();
await until(() => p.root.querySelector('.book-part[data-part="waiting"]') !== null);
one(p, '.book-part[data-part="waiting"]').click();
one(p, '.waiting-list [data-question="q1"]').click();
pick(p, "a1").click(); p.main().click();
await until(() => p.lines().length > 0);
p.main().click();
await until(() => p.root.querySelector(".newest .given") !== null);
assert.equal(tabOf("book").getAttribute("aria-current"), "page");
assert.equal(one(p, ".newest").hidden, false);
assert.equal(p.root.querySelectorAll(".newest .question-row").length, 0, "the question's own row is on Tasks alone");
tabOf("work").click();
assert.equal(p.root.querySelectorAll(".given").length, 0, "told again on Tasks");

// an answer that costs nothing shows no cost line at all, nor an empty one; a free change still says so
p = await page(["questions"]);
p.held.take(changed(shown, (v) => ({ ...v, questions: v.questions.map((q) => ({ ...q, answers: q.answers.map((a) => ({ ...a, cost: [], work_name: null, work_one: null })) })) })));
await wait();
one(p, ".all-waiting").click();
one(p, '[data-question="q1"]').click();
pick(p, "a1").click();
assert.equal(one(p, ".chosen").textContent.trim(), "Red");
assert.equal(pick(p, "a1").getAttribute("aria-pressed"), "true");
assert.equal(one(p, ".chosen").children.length, 1, "an empty line beside it");
assert.equal(p.root.querySelectorAll(".cost").length, 0);

// the save moved on: nothing sent again, the same question with today's numbers, and a new pick to make
p = await page(["questions", "asked/moved"]);
one(p, ".all-waiting").click();
one(p, '[data-question="q1"]').click();
pick(p, "a1").click(); p.main().click();
await until(() => !!p.root.querySelector(".moved")?.textContent);
const MOVED = "Something changed before that went through, so nothing was done. Here's how things stand now.";
assert.equal(one(p, ".moved").textContent, MOVED);
assert.equal(p.main().hidden, true, "the old pick can still be confirmed");
assert.equal(pick(p, "a1").getAttribute("aria-disabled"), "true");
like(one(p, ".answers").textContent, /You have 2Not enough buttons: 2 more needed/);

// no answer came: said, the pick stands, nothing is sent again by itself, and one press tries it again
let down = true;
p = await page(["questions"], (s) => { const act = s.act; s.act = (r) => (down ? Promise.reject(new Error("offline")) : act(r)); });
one(p, ".question-row").click();
pick(p, "a8").click(); p.main().click();
await until(() => !!p.root.querySelector(".moved")?.textContent);
assert.equal(one(p, ".moved").textContent, "The game didn't answer. What you did may not have been saved.");
assert.equal(p.main().textContent, "Try again");
assert.equal(pick(p, "a8").getAttribute("aria-pressed"), "true");
down = false;
await wait(80);
assert.equal(p.server.asked.length, 0, "sent again by itself");
p.main().click();
await until(() => p.server.asked.length > 0);
assert.deepEqual(p.server.asked.map((a) => a.action), [{ kind: "answer", question: "q3", answer: "a8" }]);

// refused with no written reason
p = await page(["questions"], (s) => { s.act = () => Promise.resolve({ kind: "refused", why: "busy", blocked: null, cannot_go: [], view: null }); });
one(p, ".question-row").click();
pick(p, "a8").click(); p.main().click();
await until(() => !!p.root.querySelector(".moved")?.textContent);
assert.equal(one(p, ".moved").textContent, "That can't be done now.");

// the question has gone: back where it was opened from, and told so until dismissed
p = await page(["questions", "asked/gone"]);
one(p, ".all-waiting").click();
one(p, '[data-question="q1"]').click();
pick(p, "a1").click(); p.main().click();
await until(() => p.root.querySelector(".given p") !== null);
assert.deepEqual(rows(p), ["q2", "q3"]);
assert.equal(one(p, ".given p").textContent, "That question isn't open any more.");
one(p, ".given .cross").click();
assert.equal(p.root.querySelector(".given"), null);

// three people ask it: one line for the question
p = await page(["asked/three"]);
const names = payload<Wire["Shown"]>("asked/three").view.questions.at(-1)!.asks.map((w) => w.name);
assert.equal(names.length, 3);
assert.deepEqual(p.root.querySelectorAll(".asker").map((a) => a.querySelectorAll("span").at(-1)!.textContent), [`${names[0]}, ${names[1]}, and ${names[2]} ask`]);
assert.equal(p.root.querySelectorAll(".asker .face").length, 3);

// the player's own question names nobody, on its row and on its page
p = await page(["asked/three"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), (v) => ({ ...v, questions: v.questions.map((q) => ({ ...q, asks: [{ ...q.asks[0]!, id: "player", name: "You" }] })) })); });
assert.equal(p.root.querySelector(".asker"), null);
p.root.querySelector(".question-row")!.click();
assert.equal(p.root.querySelector(".question-text .asker"), null);
like(one(p, ".question-text .since").textContent, /ago|yesterday/);

// whoever asks it isn't met until it is opened: a row without them, and their name once the server has been told, with the pick kept
const unmet = payload<Wire["Shown"]>("asked/unmet"), opened: string[] = [];
p = await page(["asked/unmet"], (s) => {
  const { look } = s;
  s.look = (sent) => { opened.push(...sent.question_ids); return look(sent); };
  s.open = () => Promise.resolve(opened.length === 0 ? unmet : changed(shown, (v) => ({ ...v, questions: v.questions.map((q) => ({ ...q, new: false })) })));
});
like(one(p, ".question-row").textContent, /^New .*day ago/);
assert.equal(p.root.querySelector(".asker"), null);
one(p, ".question-row").click();
assert.equal(one(p, ".question-text .asker").textContent, "", "its place is kept");
pick(p, "a8").click();
await until(() => p.root.querySelector(".question-text .asker .face") !== null);
assert.deepEqual(opened, ["q3"]);
like(one(p, ".question-text .asker").textContent, new RegExp(`${shown.view.questions[2]!.asks[0]!.name} asks`));
like(one(p, ".question-text .since").textContent, /^New /);
assert.equal(pick(p, "a8").getAttribute("aria-pressed"), "true");
assert.equal(p.main().hidden, false);

// an answer that can't be picked: its written reason, what is short, or not on screen
const HIDDEN = "Ask the weathercock";
const red = shown.view.questions[0]!.answers[0]!;
const table: [string, Answer["blocked"], ReturnType<typeof caseOf>, string][] = [
  ["Red", null, "open", ""],
  ["The quay", { reason: "Not while the ladder's at the quay.", short: [], unmet: [], halves: [], waits_for: [] }, "greyed", "Not while the ladder's at the quay."],
  ["Green", { reason: null, short: [{ store: "s01", name: "red paint", one: null, units: 1 }], unmet: [], halves: [], waits_for: [] }, "greyed", "Not enough red paint: 1 more needed"],
  [HIDDEN, { reason: null, short: [], unmet: [], halves: [], waits_for: [] }, "hidden", ""],
];
const answers = table.map(([button, blocked], i) => ({ ...red, answer: `t${i}`, button, blocked }));
assert.deepEqual(answers.map(caseOf), table.map((t) => t[2]));
const asking = (q: Partial<Wire["Question"]>): typeof p.server.open => () =>
  Promise.resolve({ ...shown, view: { ...shown.view, questions: [{ ...shown.view.questions[0]!, ...q }] } });
for (const sections of [red.sections, [{ heading: "Who", text: "You do." }]]) {
  p = await page(["questions"], (s) => { s.open = asking({ answers: answers.map((a) => ({ ...a, sections })) }); });
  one(p, ".question-row").click();
  assert.equal(p.root.textContent.includes(HIDDEN), false, "a hidden answer is on screen");
  assert.deepEqual(p.root.querySelectorAll(".pick").map((b) => b.getAttribute("aria-disabled")), [null, "true", "true"]);
  assert.deepEqual(p.root.querySelectorAll(".why-not").map((w) => w.textContent), table.map((t) => t[3]).filter(Boolean));
  pick(p, "t1").click(); pick(p, "t2").click();
  assert.equal(p.main().hidden, true, "a greyed answer was picked");
}

// what not answering does: its own line, the general one, the one that can't wait, and none for one asked again
const leaves: [Partial<Wire["Question"]>, RegExp | null][] = [
  [{}, /more than a day/], [{ soon: true }, /before you go/], [{ holds: "The mill waits." }, /^The mill waits\.$/], [{ again: true }, null]];
for (const [q, line] of leaves) {
  p = await page(["questions"], (s) => { s.open = asking(q); });
  one(p, ".question-row").click();
  const said = p.root.querySelector(".leave")?.textContent ?? null;
  if (line === null) assert.equal(said, null); else like(said ?? "", line);
}

// side by side: a row for each heading, a column for each answer, one column at a time on the phone, and no word cut
p = await page(["questions"]);
one(p, ".all-waiting").click();
one(p, '[data-question="q2"]').click();
const long = shown.view.questions[1]!;
assert.deepEqual(p.root.querySelectorAll("tbody th").map((t) => t.textContent), [...long.answers[0]!.sections.map((s) => s.heading)], "neither costs anything: no row for it");
for (const a of long.answers) for (const s of a.sections) assert.ok(one(p, ".sides").textContent.includes(s.text));
pick(p, "a5").click();
assert.deepEqual(p.root.querySelectorAll("tbody tr").map((r) => r.querySelectorAll("td").map((c) => c.className)), Array(long.answers[0]!.sections.length).fill(["", "on", ""]));

// the answer that stands is the one marked, until another is picked
p = await page(["questions"]);
p.held.take(changed(shown, (v) => ({ ...v, questions: v.questions.map((q) => ({ ...q, answers: q.answers.map((a, i) => ({ ...a, stands: i === 0 })) })) })));
await wait();
one(p, ".all-waiting").click();
one(p, '[data-question="q1"]').click();
const marked = (): string[] => p.root.querySelectorAll('.pick[aria-pressed="true"]').map((b) => b.dataset["answer"]!);
const [stood] = shown.view.questions[0]!.answers;
assert.deepEqual(marked(), [stood!.answer]);

// a change is on its page and never in the list, and how things stand can't be picked again
assert.deepEqual([changeableOn(shown.view, { person: "p00" }).length, changeableOn(shown.view, { place: "l1" }).length, changeableOn(shown.view, { place: "town" }).length], [1, 1, 0]);

assert.deepEqual([since(0, 59), since(0, 7200), since(0, 3 * 86400)], ["1 minute ago", "2 hours ago", "3 days ago"]);
assert.deepEqual([itemsHeld(3_599_999), itemsNeeded(3_600_001), itemsNeeded(1)], ["0", "2", "1"]);

// an answer that can still be changed says so, on the card and on its page, and never what ends the chance
const forNow = "You can change this for now.";
const q4 = shown.view.changeable[0]!;
const card = changeableCard({ word: (id: WordId, b?: Record<string, string>) => wordIn(shown.view, id, b) } as ScreenContext, q4);
assert.equal(card.querySelector(".leave")?.textContent, forNow);

// the message over a question's buttons says when it runs past what it shows
p = await page(["questions"], (s) => { s.act = () => Promise.reject(new Error("offline")); });
p.root.querySelector(".question-row")!.click();
await wait();
p.root.querySelectorAll(".pick").find((b) => b.getAttribute("aria-disabled") !== "true")!.click();
Object.assign(p.root.querySelector(".moved")!, { scrollHeight: 300, clientHeight: 100, scrollTop: 0 });
p.root.querySelector(".foot-bar")!.querySelector(".main-button")!.click();
await until(() => p.root.querySelector(".moved")!.classList.contains("more"));
assert.equal(p.root.querySelector(".moved")!.classList.contains("more"), true);
