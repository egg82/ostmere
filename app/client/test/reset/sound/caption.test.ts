// What a sound says (SC64): the captions in turn, and where one lies.
import assert from "node:assert/strict";
import { captions, gapFor, inTurn, type Turn } from "../../../src/reset/sound/caption";
import { FakeEl, fakeDocument, install } from "../../fake-dom";

// a caption waits for the one before it to have been read, and one that has left the view by its turn is left out
{
  const shown: string[] = [], waiting: (() => void)[] = [], ms: number[] = [];
  let there = true;
  const turn = (words: string, listed = () => true): Turn => ({ words, listed });
  inTurn([turn("One."), turn("Two.", () => there), turn("Three.")], (w) => shown.push(w), (next, after) => { waiting.push(next); ms.push(after); });
  assert.deepEqual(shown, ["One."]);
  there = false;
  waiting.shift()!();
  assert.deepEqual(shown, ["One.", "Three."]);
  assert.ok(ms.every((t) => t >= 3500), "each long enough to read");
}

// the caption's gap: above the lowest controls, in its own column only, and where they fill the page, the least of them
const column = { left: 50, right: 310 };
assert.equal(gapFor(40, column, 600, []), 556);
assert.equal(gapFor(40, column, 600, [{ top: 540, bottom: 600, left: 0, right: 360 }]), 500);
assert.equal(gapFor(40, column, 600, [{ top: 540, bottom: 600, left: 0, right: 40 }]), 556);
// a foot is kept clear before a control is
assert.equal(gapFor(40, column, 100, [{ top: 60, bottom: 100, left: 0, right: 360, weight: 1000 }, { top: 0, bottom: 60, left: 0, right: 360 }]), 20);
assert.equal(gapFor(40, column, 100, [{ top: 0, bottom: 30, left: 0, right: 360 }, { top: 40, bottom: 100, left: 0, right: 360 }]), 28);

// a caption never lies over the store's line or the newest words of the strip, whatever controls that costs it
install();
Object.assign(globalThis, { addEventListener: () => undefined });
Object.assign(fakeDocument.documentElement, { clientHeight: 600 });
const at = (tag: string, name: string, top: number, height: number): FakeEl => {
  const node = new FakeEl(tag);
  node.className = name;
  node.rect = { top, height, bottom: top + height, left: 0, right: 360, width: 360 };
  return node;
};
const lines = at("div", "lines", 440, 160), strip = at("div", "strip", 440, 160);
lines.append(at("p", "said", 440, 60), at("p", "said", 500, 100));
strip.append(lines);
fakeDocument.body.replaceChildren(at("button", "card", 0, 440), at("button", "low-line", 400, 40), strip);
const said = captions();
Object.assign(said.node, { rect: { top: 0, height: 40, bottom: 40, left: 50, right: 310, width: 260 } });
said.node.append(document.createElement("p"));
said.place();
const top = parseFloat(said.node.style.top);
assert.ok(top + 40 <= 400 || (top >= 440 && top + 40 <= 500), `over the store's line or the newest words at ${top}`);
fakeDocument.body.replaceChildren();
