// The countdown on the head: the wording that was sent and the time left, nothing without one or in a scene, and a fresh view once it has come.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { ComingLine } from "../../../src/reset/head/coming";
import { turned } from "../../../src/reset/head/rates";
import type { ScreenContext } from "../../../src/reset/shell/screen";
import { type WordId, wordIn } from "../../../src/reset/shell/words";
import { page, payload } from "../page";

const p = await page(["first_day"]), { view } = payload<Wire["Shown"]>("first_day");
const coming = view.coming;
assert.ok(coming);
const shown = p.root.querySelector(".coming-line");
assert.ok(shown && !shown.hidden && shown.textContent.startsWith("something new · in "));

let now = coming.at - 420;
const line = new ComingLine({ now: () => now, word: (id: WordId, blanks?: Record<string, string>) => wordIn(view, id, blanks) } as ScreenContext);
line.draw(view, true);
assert.equal(line.node.textContent, "something new · in 7 minutes");
now = coming.at - 45;
line.draw(view, true);
assert.equal(line.node.textContent, "something new · in 45s");
line.draw({ ...view, coming: { at: now + 2 * 86_400, later: true } }, true);
assert.equal(line.node.textContent, "further on · in 2 days");
line.draw(view, false);
assert.ok(line.node.hidden);
line.draw({ ...view, coming: null }, true);
assert.ok(line.node.hidden);

const still = { ...view, stores: [], camp: null };
assert.deepEqual([turned(still, coming.at - 1), turned(still, coming.at), turned({ ...still, coming: null }, coming.at)], [false, true, false]);
