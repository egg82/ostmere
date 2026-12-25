// While the pot is dry a row says they are getting food (EN56), and the words come and go under no finger (press.ts).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, type Page, wait } from "../page";

const FOOD = "made up: after food";
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => p.root.querySelector(sel)!;
const touch = (node: FakeEl, type: string): void => { node.dispatchEvent(new FakeEvent(type)); };
const hard = payload<Wire["Shown"]>("place/hard").view;
const [other] = hard.days.slice(1), [someone] = hard.people;
assert.ok(other && someone, "the payload has another day and a person");

const dry = (view: Wire["View"], doing: string | null): Wire["Shown"] => ({
  kind: "view",
  view: { ...view, people: view.people.map((x) => x.person === someone.person ? { ...x, doing } : x),
    days: view.days.map((d) => d.owner === other.owner ? { ...d, doing } : d) },
}) as Wire["Shown"];

let at = 0;
const p = await page(["place/hard"], () => undefined, () => at);
all(p, ".tab").find((t) => t.dataset["tab"] === "town")!.click();
const view = p.held.view!;
const named = (): number => all(p, ".person-name").filter((n) => n.textContent === FOOD).length;
const under = (): string[] => all(p, ".person-does").map((n) => n.textContent);
const toOther = (): FakeEl => all(p, ".to-person").find((b) => b.dataset["owner"] === other.owner)!;

// the town's page: it waits while a finger is down and for a moment after, then the person's row and the day's button say it
touch(toOther(), "pointerdown");
p.held.take(dry(view, FOOD));
assert.deepEqual([named(), under()], [0, []]);
touch(toOther(), "pointerup");
await wait(60);   // the press and its click are over
p.held.take(dry(view, FOOD));
assert.deepEqual([named(), under()], [0, []]);
at += 10_000;
p.held.take(dry(view, FOOD));
assert.deepEqual([named(), under()], [1, [FOOD]]);
assert.equal(toOther().querySelector(".person-does")?.textContent, FOOD);

// the mix editor, opened while it holds, says it at once; it goes under no finger either
toOther().click();
const notice = (): [string, boolean] => [one(p, ".mix-notice").textContent, one(p, ".mix-notice").hidden];
assert.deepEqual(notice(), [FOOD, false]);
touch(one(p, ".mix-notice"), "pointerdown");
p.held.take(dry(view, null));
assert.deepEqual(notice(), [FOOD, false]);
touch(one(p, ".mix-notice"), "pointerup");
at += 10_000;
p.held.take(dry(view, null));
assert.deepEqual(notice(), ["", true]);
