// The mark, the job and why it can't run go with them: on their tile, on the card that a tap on the picture gives, and on the page of the place they are at (SC72).
import assert from "node:assert/strict";
import { wait } from "../page";
import { cant, type Idle, lacks, name, said, town, unfelt, who } from "./view";

const p = await town({ them: true, me: false });
const marked = (sel: string): void => {
  const row = p.root.querySelectorAll(sel).find((r) => r.querySelector(".person-name")!.textContent === name)!;
  assert.ok(row, `${sel}: their name, not a sentence that says idle too`);
  assert.ok(row.querySelector(".face")!.classList.contains("idle-mark"), sel);
  assert.equal(row.querySelector(".person-idle")!.textContent, said, sel);
};
p.root.querySelectorAll(".looking .figure-tap").find((b) => b.dataset["person"] === who)!.click();
marked(".who-card .who");
p.root.querySelector('.tab[data-tab="map"]')!.click();
await wait(5);
p.root.querySelector('.place-row[data-place="l1"]')!.click();
await wait(5);
marked(".place-page .place-person");

// a need that nobody has and a store that is short, as their tile says them; that they can't do the job goes before both
for (const [why, words] of [
  [{}, said], [{ blocked: { unfelt: "tired" } }, unfelt], [{ blocked: { short: [{ store: "s", name: "roots", one: null, units: 3 }] } }, lacks],
  [{ blocked: { unfelt: "tired" }, cannot: ["c00"] }, cant],
] satisfies [Partial<Idle>, string][]) {
  const { root } = await town({ them: true, me: false, ...why });
  assert.equal(root.querySelector(`.townsfolk .person-main[data-person="${who}"] .person-idle`)!.textContent, words);
}
