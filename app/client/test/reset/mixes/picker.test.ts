// The page's own picker (shell/pick/picker.ts), on the editor's row of people: what it says it is, the keys a select takes, where the focus goes,
// what shuts it, and that it stays up where it was while the view is drawn again.
import assert from "node:assert/strict";
import { FakeEvent, fakeDocument, type FakeEl } from "../../fake-dom";
import { page, pickerAt, wait, type Page } from "../page";

const p = await page(["largest_mix"]);
p.root.querySelector('.tab[data-tab="mix"]')?.click();
p.root.querySelectorAll(".th-head .tq-side")[1]!.click();   // the player's mix: a rule runs the other
await wait(30);

const at = (): ReturnType<typeof pickerAt> => pickerAt(p, ".head-pick");
const focused = (): string | null => fakeDocument.activeElement?.getAttribute("data-value") ?? null;
const key = (on: FakeEl, name: string): void => { on.dispatchEvent(new FakeEvent("keydown", { key: name })); };
const isOpen = (): boolean => at().button.getAttribute("aria-expanded") === "true" && !at().list.hidden;
const ids = at().offered;
assert.ok(ids.length >= 2, "the save has people to pick from");
const [first, second] = ids as [string, string];
const last = ids.at(-1)!;

const label = p.root.querySelector(`[for="${at().button.getAttribute("id")}"]`);
assert.ok(label?.textContent, "a label of its own");
assert.ok(at().button.getAttribute("aria-labelledby")!.startsWith(label.getAttribute("id")!));
assert.deepEqual([at().list.getAttribute("role"), at().options.map((o) => o.getAttribute("role"))], ["listbox", ids.map(() => "option")]);
assert.equal(isOpen(), false);

at().button.click();
assert.ok(isOpen());
assert.equal(focused(), at().value, "opens on the one picked");
assert.deepEqual(at().options.map((o) => o.getAttribute("aria-selected")), ids.map((id) => String(id === at().value)));
key(at().list, "End");
assert.equal(focused(), last);
key(at().list, "ArrowDown");
assert.equal(focused(), last, "stops at the end");
key(at().list, "Home");
assert.equal(focused(), first);
key(at().list, "ArrowDown");
assert.equal(focused(), second);
key(at().list, "Escape");
assert.ok(!isOpen() && fakeDocument.activeElement === at().button, "Escape, and the button has the focus");

key(at().button, "ArrowDown");
assert.ok(isOpen(), "an arrow opens it");
const target = at().options.find((o) => o.getAttribute("data-value") !== focused())!;
key(at().list, "Home");
for (const letter of target.textContent.slice(0, 3)) key(at().list, letter);
assert.equal(focused(), target.getAttribute("data-value"), "typing goes to the name");

const held = fakeDocument.activeElement!;
p.held.onChange(() => undefined);
await p.actions.open();
await wait(30);
assert.ok(isOpen(), "still up after the view is drawn again");
assert.ok(fakeDocument.activeElement === held && at().options.includes(held), "on the same row");

key(at().list, "Tab");
assert.ok(!isOpen() && fakeDocument.activeElement === at().button);

at().button.click();
p.root.click();
assert.ok(!isOpen(), "a tap elsewhere");

at().button.click();
key(at().list, "Home");
key(at().list, "ArrowDown");
key(at().list, "Enter");
assert.ok(!isOpen() && fakeDocument.activeElement === at().button);
assert.equal(at().value, second, "Enter picks");
