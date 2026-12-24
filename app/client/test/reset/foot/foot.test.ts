// The foot row (reset/foot/) and its Feedback sheet, on payloads of fixtures/reset.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { wordIn } from "../../../src/reset/shell/words";
import { FakeEvent, fakeDocument, type FakeEl } from "../../fake-dom";
import { page, payload, until, wait, type Page } from "../page";

const { view } = payload<Wire["Shown"]>("quiet");
const sheet = (): FakeEl => {
  // every card has a sheet of its own on the page: this one is the foot's
  const found = fakeDocument.body.querySelectorAll("dialog").find((d) => !d.classList.contains("card-sheet"));
  assert.ok(found, "there is no sheet");
  return found;
};
const part = (selector: string): FakeEl => {
  const found = sheet().querySelector(selector);
  assert.ok(found, `the sheet has no ${selector}`);
  return found;
};
function openSheet(p: Page): void {
  const link = p.root.querySelector(".foot-link");
  assert.ok(link, "the foot has no link");
  link.click();
  assert.equal(sheet().open, true);
}
function type(text: string): void {
  const field = part("textarea");
  field.value = text;
  field.dispatchEvent(new FakeEvent("input"));
}
const send = (): FakeEl => part(".main-button");
const said = (): string => part(".feedback-result").textContent;

// Not now keeps the draft, through a scene too; back closes the sheet. First in this file: ui/back listens to the
// first stand-in window it sees
let p = await page(["quiet"]);
openSheet(p);
type("Half a thought");
part(".quiet-button").click();
assert.equal(sheet().open, false);
p.held.take(payload<Wire["Shown"]>("scene_day"));
assert.equal(p.root.querySelector(".foot"), null);
for (let n = 0; n < 60 && p.root.querySelector(".scene-screen"); n += 1) {   // read to the end and gone past
  p.root.querySelector(".scene-screen .main-button")?.click();
  await wait(90);
}
openSheet(p);
assert.equal(part("textarea").value, "Half a thought");
assert.equal(send().disabled, false);
await wait(5);
history.back();
await wait(5);
assert.equal(sheet().open, false, "back leaves the sheet up");
assert.equal(p.server.sent.length, 0);

// on every tab, under that tab's page; not over a scene or a question
p = await page(["map/all"]);
const tabs = p.root.querySelectorAll(".tab").filter((t) => !t.hidden);
assert.ok(tabs.length > 1, "a payload with one tab shows nothing of the others");
for (const tab of tabs) {
  tab.click();
  await wait(5);
  const home = p.root.querySelector(".home-screen")!;
  const kids = home.children.map((k) => k.className);
  assert.ok(kids.indexOf("foot") > kids.indexOf("tab-page"), `no foot under the ${tab.dataset["tab"]} tab: ${kids.join(" ")}`);
  assert.equal(p.root.querySelector(".foot-link")?.textContent, wordIn(view, "feedback_open"));
}
p = await page(["scene_day"]);
assert.ok(p.root.querySelector(".scene-screen"));
assert.equal(p.root.querySelector(".foot"), null, "the foot is up over a scene");
p = await page(["questions"]);
p.root.querySelector(".question-row")!.click();
assert.ok(p.root.querySelector(".question-screen"), "no question is up");
assert.equal(p.root.querySelector(".foot"), null, "the foot is up over a question");

// nothing written is not sent; a text reaches the server once, as typed, and the sheet thanks and closes
p = await page(["quiet"]);
openSheet(p);
assert.equal(send().disabled, true);
type("  \n ");
assert.equal(send().disabled, true);
type("The second\ncard is odd.  ");
send().click();
send().click();
assert.equal(send().disabled, true, "Send can be pressed again while it is on its way");
await until(() => said() !== "");
assert.deepEqual(p.server.sent, ["The second\ncard is odd."]);
assert.equal(said(), wordIn(view, "feedback_thanks"));
assert.equal(part("textarea").value, "");
await until(() => !sheet().open);
assert.equal(sheet().open, false, "the sheet stays up after its thanks");

// one that fails keeps the words and says so
p = await page(["quiet"], (server) => { server.feedback = () => Promise.reject(new Error("no answer")); });
openSheet(p);
type("Kept.");
send().click();
await until(() => said() !== "");
assert.equal(said(), wordIn(view, "feedback_later"));
assert.equal(part("textarea").value, "Kept.");
assert.equal(send().disabled, false);
assert.equal(sheet().open, true);
