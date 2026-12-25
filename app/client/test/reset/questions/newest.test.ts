// The newest question over the cards: on Tasks alone, the count of all that wait at its end, a mark on the Tasks tab until it has been on
// screen there, and nothing under a finger moves as it comes or goes.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { page, payload, wait, watching, type Page } from "../page";

type View = Wire["View"];
const base = payload<Wire["Shown"]>("place/hard").view;
const q = base.questions.at(-1)!;
const asks = (...news: boolean[]): View => ({ ...base, questions: news.map((n, i) => ({ ...q, question: `q${i}`, new: n })) });
let now = 0;
const up = (v: View): Promise<Page> => { watching.length = 0; now = 0; return page(["place/hard"], (s) => { s.open = async () => ({ kind: "view", view: v }); }, () => now); };
const take = async (p: Page, v: View): Promise<void> => { p.held.take({ kind: "view", view: v }); await wait(20); };
const tab = (p: Page, id: string): FakeEl => p.root.querySelector(`.tab[data-tab="${id}"]`)!;
const count = (p: Page): number => Number.parseInt(tab(p, "work").querySelector(".tab-new")!.textContent, 10) || 0;
const box = (p: Page): FakeEl => p.root.querySelector(".newest")!;
const see = (): void => { for (const w of watching) for (const n of [...w.on]) if (n.className === "newest-question") w.sees(n); };

// one question has no count; two have it, in the one box
let p = await up(asks(false));
assert.equal(box(p).querySelectorAll("button").length, 1);
p = await up(asks(false, false));
assert.equal(box(p).querySelector(".newest-question > .all-waiting")!.textContent, "2");
assert.ok(/\w 2$/.test(box(p).querySelector(".all-waiting")!.getAttribute("aria-label")!));

// on Tasks alone
tab(p, "town").click();
assert.equal(box(p).hidden, true, "a question over Town");
tab(p, "work").click();
assert.equal(box(p).hidden, false);

// marked on the tab until it has been on screen there, wherever the player is
p = await up(asks(false));
const none = count(p);
tab(p, "town").click();
await take(p, asks(false, true));
assert.equal(count(p), none + 1);
see();
assert.equal(count(p), none + 1, "seen from Town");
tab(p, "work").click();
assert.equal(count(p), none + 1, "seen for being in the page");
see();
assert.equal(count(p), none);
await take(p, asks(false, true));
assert.equal(count(p), none, "marked again");

// one that comes just after a tap waits for the finger
p = await up(asks());
assert.equal(box(p).children.length, 0);
tab(p, "work").dispatchEvent(new FakeEvent("pointerdown"));
tab(p, "work").dispatchEvent(new FakeEvent("pointerup"));
await wait(60);   // the press and its click are over
await take(p, asks(true));
assert.equal(box(p).children.length, 0, "it came under the finger");
now = 2000;
await take(p, asks(true));
assert.equal(box(p).children.length, 1);
