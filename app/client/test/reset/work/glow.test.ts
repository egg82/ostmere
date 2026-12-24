// The ring on the one card that the engine says glows.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload, wait, type Page } from "../page";

type Shown = Wire["Shown"];
const day = payload<Shown>("first_day").view;
const lit = (p: Page): (string | undefined)[] => p.root.querySelectorAll(".work-card.glow").map((n) => n.querySelector(".card-title")?.textContent);
const glowing = day.cards.filter((c) => c.glows).map((c) => c.name);
const take = async (p: Page, change: (v: Wire["View"]) => Wire["View"]): Promise<void> => {
  p.held.take(changed({ kind: "view", view: day } as Shown, change));
  await wait();
};

// the card that glows has it, and no other
assert.equal(glowing.length, 1);
const p = await page(["first_day"]);
assert.deepEqual(lit(p), glowing);

// opened, it has it still: only the engine's next view takes it
p.root.querySelector(".work-card.glow")!.querySelector(".card-more")!.click();
assert.deepEqual(lit(p), glowing);

// a question that waits hides it, and once answered it is back
const questions = payload<Shown>("asked/three").view.questions;
assert.ok(questions.length > 0);
await take(p, (v) => ({ ...v, questions }));
assert.deepEqual(lit(p), []);
await take(p, (v) => v);
assert.deepEqual(lit(p), glowing);

// it moves on the row that was there before
await take(p, (v) => ({ ...v, cards: v.cards.map((c, i) => ({ ...c, glows: i === 1 })) }));
assert.deepEqual(lit(p), [day.cards[1]!.name]);
