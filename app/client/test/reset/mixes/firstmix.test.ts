// The first mix, as today's page has it: one Save names it as today's does and runs it. Leaving it unsaved keeps it, and the way in says so.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const none = payload<Wire["Shown"]>("quiet");
none.view.mixes = [];
const all = (p: Page, selector: string): FakeEl[] => p.root.querySelectorAll(selector);
const press = (node: FakeEl): void => { node.dispatchEvent(new FakeEvent("click", { detail: 0 })); };
const button = (p: Page, says: string): FakeEl => all(p, "button").find((b) => b.textContent === says)!;
const entry = (p: Page): string => [".offer-both", ".hands-draft"].flatMap((s) => all(p, `.to-day ${s}`)).map((n) => n.textContent).filter(Boolean).join(" \u00b7 ");
const add = (p: Page): string => {
  if (all(p, ".mix-tile").length === 0) press(button(p, "Add"));
  const name = all(p, ".mix-tile")[0]!.querySelector(".tile-name")!.textContent;
  press(all(p, ".mix-tile")[0]!);
  return name;
};

let p = await page(["quiet"], (server) => { server.open = () => Promise.resolve(structuredClone(none)); });
assert.equal(entry(p), "New mix");
press(all(p, ".th-head .first")[0]!);
const names = [add(p), add(p)];
press(button(p, "\u2039"));
assert.equal(entry(p), "New mix \u00b7 Not saved yet");
press(all(p, ".th-head .first")[0]!);
assert.deepEqual(all(p, ".mix-row").map((n) => n.querySelector(".row-name")!.children[0]!.textContent), names, "what was left is still there");

press(button(p, "Save"));
await wait(20);
assert.deepEqual(p.server.asked.map((a) => [a.action.kind, "name" in a.action ? a.action.name : null]), [["save_mix", none.view.own_words.find((w) => w.word === "first_mix")!.text], ["run_mix", null]]);
assert.ok(all(p, ".mix-ask").every((n) => n.hidden), "nothing is asked first");

// a later one is offered its cards' names, and the player's own goes over them
p = await page(["mixes/small", "mixes/small_after"]);
press(all(p, ".th-edit")[0]!);
press(button(p, "Save as new"));
const given = all(p, ".mix-row").map((n) => n.querySelector(".row-name")!.children[0]!.textContent).join(" + ").slice(0, 40).trim();
assert.equal(Reflect.get(all(p, ".ask-name")[0]!, "value"), given);
assert.equal(Reflect.get(all(p, ".mix-ask")[0]!.querySelector(".main-button")!, "disabled"), false);

// a card that goes on by itself is never offered: the server wouldn't save a mix with it
const alone = structuredClone(none), [byItself] = alone.view.cards.filter((c) => c.most === 0);
byItself!.mixable = false;
p = await page(["quiet"], (server) => { server.open = () => Promise.resolve(alone); });
press(all(p, ".th-head .first")[0]!);
const offers = all(p, ".mix-tile .tile-name").map((n) => n.textContent);
assert.ok(offers.length > 0 && !offers.includes(byItself!.name), `${byItself!.name} is not among ${offers.join(", ")}`);
