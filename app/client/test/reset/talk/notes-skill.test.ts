// A note about a skill stands by that skill's row, which a wide page has in its rail on every tab: there it names no tab's
// mark. In one column the skills are the town's (SC53).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { RAIL, UPRIGHT } from "../../../src/ui/layout";
import { thingOf } from "../../../src/reset/talk/things";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { page, payload } from "../page";

const { view } = payload<Wire["Shown"]>("quiet");
const note: Wire["Note"] = { line: "a", text: "About a skill.", beside: { to: "skill", id: "k9" }, links: [], leads: null };
const skilled = { ...view, skills: [{ skill: "k9" }] as unknown[] as Wire["View"]["skills"], notes: [note] };

await page(["quiet"]);
const shape = (query: string): void => { Object.assign(window, { matchMedia: (q: string) => ({ matches: q === query, addEventListener: () => undefined }) }); };
Object.assign(document.documentElement, { clientWidth: 1280 });
Object.assign(window, { innerHeight: 800 });
const made = (tag: string, cls: string, key: string, value: string, left: number): FakeEl => {
  const node = fakeDocument.createElement(tag);
  node.className = cls;
  node.dataset[key] = value;
  node.rect = { left, top: 100, width: 100, height: 40, right: left + 100, bottom: 140 };
  fakeDocument.body.replaceChildren(node);
  return node;
};

shape(RAIL);
made("button", "tab", "tab", "town", 10);
assert.equal(thingOf(skilled, note), null, "a wide page marked the town's tab for a row that is in its rail");
const row = made("li", "skill-row", "skill", "k9", 20);
assert.deepEqual(thingOf(skilled, note), { thing: row, at: "here" });

shape(UPRIGHT);
const tab = made("button", "tab", "tab", "town", 10);
assert.deepEqual(thingOf(skilled, note), { thing: tab, at: "tab" });
