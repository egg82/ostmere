// The mark and the word go with them: on the card that a tap on the picture gives, and on the page of the place they are at (SC72).
import assert from "node:assert/strict";
import { wait } from "../page";
import { name, town, who, why, word } from "./view";

const p = await town({ them: true, me: false });
const marked = (sel: string): void => {
  const row = p.root.querySelectorAll(sel).find((r) => r.querySelector(".person-name")!.textContent === name)!;
  assert.ok(row, `${sel}: their name, not a sentence that says idle too`);
  assert.ok(row.querySelector(".face")!.classList.contains("idle-mark"), sel);
  assert.equal(row.querySelector(".person-idle")!.textContent, `${word("idle")} \u00b7 ${why}`, sel);
};
p.root.querySelectorAll(".looking .figure-tap").find((b) => b.dataset["person"] === who)!.click();
marked(".who-card .who");
p.root.querySelector('.tab[data-tab="map"]')!.click();
await wait(5);
p.root.querySelector('.place-row[data-place="l1"]')!.click();
await wait(5);
marked(".place-page .place-person");
