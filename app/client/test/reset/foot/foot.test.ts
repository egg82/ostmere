// "More" (reset/foot/more/), its sheet and its Feedback row, on payloads of fixtures/reset.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { wordIn, type WordId } from "../../../src/reset/shell/words";
import { FakeEvent, fakeDocument, type FakeEl } from "../../fake-dom";
import { openMore, page, payload, pressMore, until, wait, type Page } from "../page";

const { view } = payload<Wire["Shown"]>("quiet");
const word = (id: WordId): string => wordIn(view, id);
const sheet = (): FakeEl | null => fakeDocument.body.querySelector(".sm-sheet");
const part = (selector: string): FakeEl => {
  const found = sheet()?.querySelector(selector);
  assert.ok(found, `no sheet is up with ${selector}`);
  return found;
};
function type(text: string): void {
  const field = part("textarea");
  field.value = text;
  field.dispatchEvent(new FakeEvent("input"));
}
const send = (): FakeEl => part(".sm-feedback .main-button");
const line = (): string => part(".sm-feedback .sm-note").textContent;
const rowSays = (): string => part(".sm-feedback-row > .sm-head > .sm-state").textContent;
/** The rail's three: the settings, feedback, sound. */
const cell = (p: Page, n: number): FakeEl => p.root.querySelectorAll(".foot > .sm-cell")[n]!;
const openRows = (): string[] => sheet()!.querySelectorAll(":scope > .sm-row").filter((r) => r.querySelector(":scope > .sm-head")!.getAttribute("aria-expanded") === "true").map((r) => r.className);
const bodies = (): number => sheet()!.querySelectorAll(":scope > .sm-row > .sm-body").filter((b) => !b.hidden).length;

// a draft is kept and said, through a scene too; back closes the sheet. First in this file: ui/back listens to the first
// stand-in window it sees
let p = await page(["quiet"]);
openMore(p.root, "feedback");
assert.equal(line(), word("feedback_note"));
assert.equal(rowSays(), "");
type("Half a thought");
assert.equal(rowSays(), word("unsent"));
assert.equal(cell(p, 1).querySelector("small")!.textContent, word("unsent"), "the rail's cell doesn't say there is a draft");
pressMore(p.root);
assert.equal(sheet(), null);
p.held.take(payload<Wire["Shown"]>("scene_day"));
assert.equal(p.root.querySelector(".sm-more"), null);
for (let n = 0; n < 60 && p.root.querySelector(".scene-screen"); n += 1) {   // read to the end and gone past
  p.root.querySelector(".scene-screen .main-button")?.click();
  await wait(90);
}
openMore(p.root);
assert.equal(rowSays(), word("unsent"), "the shut row doesn't say there is a draft");
openMore(p.root, "feedback");
assert.equal(part("textarea").value, "Half a thought");
assert.equal(send().disabled, false);
await wait(5);
history.back();
await wait(5);
assert.equal(sheet(), null, "back leaves the sheet up");
assert.equal(p.server.sent.length, 0);

// nothing under a tab leads where the settings' rows do
p = await page(["map/all"]);
const tabs = p.root.querySelectorAll(".tab").filter((t) => !t.hidden);
assert.ok(tabs.length > 1, "a payload with one tab shows nothing of the others");
const moved = [word("feedback_open"), word("devices_open"), word("heading/reminders_heading")];
for (const tab of tabs) {
  tab.click();
  await wait(5);
  const links = [...p.root.querySelectorAll("button"), ...p.root.querySelectorAll("a")]
    .filter((b) => !b.closest(".foot") && !b.closest(".sm-more") && moved.includes(b.textContent));
  assert.deepEqual(links.map((b) => b.textContent), [], `a link under the ${tab.dataset["tab"]} tab`);
}
// neither over a scene nor over a question
p = await page(["scene_day"]);
assert.ok(p.root.querySelector(".scene-screen"));
assert.equal(p.root.querySelector(".sm-more"), null, "More is up over a scene");
p = await page(["questions"]);
p.root.querySelector(".question-row")!.click();
assert.ok(p.root.querySelector(".question-screen"), "no question is up");
assert.equal(p.root.querySelector(".sm-more"), null, "More is up over a question");

// the sheet names all its rows, and one is open at a time
p = await page(["quiet"]);
openMore(p.root);
assert.deepEqual(sheet()!.querySelectorAll(":scope > .sm-row > .sm-head").map((h) => h.children[0]!.textContent),
  [word("feedback_open"), word("heading/reading"), word("heading/reminders_heading"), word("devices_open"), word("heading/credits")]);
assert.equal(part(".sm-soundrow").children[1]!.textContent, word("sound"));
assert.equal(bodies(), 0);
openMore(p.root, "feedback");
assert.deepEqual([openRows(), bodies()], [["sm-row sm-feedback-row open"], 1]);
openMore(p.root, "device");
assert.deepEqual([openRows(), bodies()], [["sm-row sm-device-row open"], 1]);
openMore(p.root, "device");
assert.deepEqual([openRows(), bodies()], [[], 0]);
pressMore(p.root);
assert.equal(sheet(), null);
openMore(p.root);
assert.equal(bodies(), 0, "a row is still open in a sheet opened again");
fakeDocument.body.querySelector(".sm-shade")!.click();
assert.equal(sheet(), null, "a press outside leaves the sheet up");
// Escape, with the focus lost to the body
openMore(p.root);
fakeDocument.activeElement = fakeDocument.body;
fakeDocument.body.dispatchEvent(new FakeEvent("keydown", { key: "Escape" }));
assert.equal(sheet(), null, "Escape does nothing once the focus is lost");

// nothing written is not sent; a text reaches the server once, as typed, and the line turns to thanks
p = await page(["quiet"]);
openMore(p.root, "feedback");
assert.equal(send().disabled, true);
type("  \n ");
assert.equal(send().disabled, true);
assert.equal(rowSays(), "", "blanks are called a draft");
type("The second\ncard is odd.  ");
send().click();
send().click();
assert.equal(send().disabled, true, "Send can be pressed again while it is on its way");
await until(() => line() === word("feedback_thanks"));
assert.deepEqual(p.server.sent, ["The second\ncard is odd."]);
assert.equal(line(), word("feedback_thanks"));
assert.equal(part("textarea").value, "");
assert.equal(rowSays(), "");
type("More");
assert.equal(line(), word("feedback_note"), "the thanks stay over new words");

// one that fails keeps the words and says so
p = await page(["quiet"], (server) => { server.feedback = () => Promise.reject(new Error("no answer")); });
openMore(p.root, "feedback");
type("Kept.");
send().click();
await until(() => line() === word("feedback_later"));
assert.equal(line(), word("feedback_later"));
assert.equal(part("textarea").value, "Kept.");
assert.equal(send().disabled, false);
assert.equal(rowSays(), word("unsent"));

// what is typed while one is on its way stays: the answer clears only what was sent
let heard = (): void => undefined;
p = await page(["quiet"], (server) => { server.feedback = () => new Promise((done) => { heard = () => { done(undefined as never); }; }); });
openMore(p.root, "feedback");
type("One.");
send().click();
await wait(5);
type("One. Two.");
heard();
await until(() => line() === word("feedback_thanks"));
assert.equal(part("textarea").value, "Two.");

// a wide page: the rail holds Settings, Feedback and Sound, and Settings opens the rows beside itself, without Feedback
p = await page(["quiet"], () => { Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => undefined }) }); });
const up = (): string[] => sheet()?.children.map((k) => k.className) ?? [];
assert.deepEqual(p.root.querySelectorAll(".foot > .sm-cell").map((c) => c.textContent), [word("settings"), word("feedback_open"), word("sound")]);
assert.equal(cell(p, 0).dataset["part"], "settings", "a note can't point at the Settings button");
cell(p, 1).click();
assert.deepEqual(up(), ["sm-title", "sm-body"]);
assert.equal(part("h2").textContent, word("feedback_open"));
type("Beside");
cell(p, 0).click();
assert.equal(fakeDocument.body.querySelectorAll(".sm-sheet").length, 1);
assert.equal(part("h2").textContent, word("settings"));
assert.deepEqual(sheet()!.querySelectorAll(":scope > .sm-row > .sm-head").map((h) => h.children[0]!.textContent),
  [word("heading/reading"), word("heading/reminders_heading"), word("devices_open"), word("heading/credits")]);
assert.equal(up().at(-1), "sm-soundrow");
assert.equal(sheet()!.querySelector("textarea"), null);
assert.equal(bodies(), 0);
assert.deepEqual([0, 1].map((n) => cell(p, n).getAttribute("aria-expanded")), ["true", "false"]);
part(".sm-device-row > .sm-head").click();
assert.deepEqual(openRows(), ["sm-row sm-device-row open"]);
assert.equal(part("h2").textContent, word("settings"));
cell(p, 0).click();
assert.equal(sheet(), null, "a button pressed again leaves its own up");
cell(p, 0).click();
assert.equal(bodies(), 0, "a row is still open in settings opened again");
cell(p, 1).click();
assert.equal(part("textarea").value, "Beside");
part(".sm-x").click();
assert.equal(sheet(), null);
