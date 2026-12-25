// The "Credits" row of "More" (SC79): asked for when it is opened and not before, then the line and each name with its licence.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { wordIn, type WordId } from "../../../src/reset/shell/words";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { openMore, page, payload, until, wait, type Page } from "../page";

const { view } = payload<Wire["Shown"]>("quiet");
const word = (id: WordId): string => wordIn(view, id);
const sheet = (): FakeEl => fakeDocument.body.querySelector(".sm-sheet")!;
const names = (): string[] => sheet().querySelectorAll(".sm-credit").map((li) => li.children.map((c) => c.textContent).join(" | "));
let asked = 0;
const counting = (p: Page): void => {
  p.server.credits = () => { asked += 1; return Promise.resolve({ credits: [{ name: "Ann", licence: "CC BY 4.0" }, { name: "Zed", licence: "CC BY 3.0" }] }); };
};

let p = await page(["quiet"]);
counting(p);
openMore(p.root);
await wait(5);
assert.equal(asked, 0, "asked before the row is opened");
const heads = sheet().querySelectorAll(":scope > .sm-row > .sm-head").map((h) => h.children[0]!.textContent);
assert.equal(heads.at(-1), word("heading/credits"), "Credits is not the row just above Sound");
assert.equal(sheet().children.at(-2)!.classList.contains("sm-credits-row"), true);
openMore(p.root, "credits");
await until(() => names().length > 0);
assert.equal(asked, 1);
assert.deepEqual(names(), ["Ann | CC BY 4.0", "Zed | CC BY 3.0"]);
assert.equal(sheet().querySelector(".sm-credits > .sm-note")!.textContent, word("credits_lead"));

// no answer: it says so and names nobody
p = await page(["quiet"]);
p.server.credits = () => Promise.reject(new Error("no answer"));
openMore(p.root, "credits");
await wait(10);
assert.equal(sheet().querySelector(".sm-credits > .sm-note")!.textContent, word("no_answer"));
assert.deepEqual(names(), []);

// a wide page: the last but one of the foot's buttons, opening beside itself
p = await page(["quiet"], () => { Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => undefined }) }); });
counting(p);
const cell = p.root.querySelectorAll(".foot > .sm-cell").at(-2)!;
assert.equal(cell.children[0]!.textContent, word("heading/credits"));
cell.click();
await until(() => names().length > 0);
assert.equal(sheet().querySelector("h2")!.textContent, word("heading/credits"));
