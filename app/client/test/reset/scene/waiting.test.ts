// What is waiting of the coming home is tapped anywhere and goes where it leads (SC2, SC54).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

type Shown = Wire["Shown"];
const home = payload<Shown>("home/hard");
const waiting = home.view.home.find((l) => l.home_part === "waiting")!;
const through = async (p: Page): Promise<void> => {
  for (let i = 0; i < 20 && p.root.querySelector(".scene-screen"); i++) {
    p.main().click();
    await wait(5);
  }
};
/** The coming home with its first waiting line leading to `leads`. */
async function led(leads: Wire["Beside"]): Promise<{ p: Page; line: FakeEl }> {
  const view: Wire["View"] = { ...home.view, home: home.view.home.map((l) => (l.line === waiting.line ? { ...l, leads } : l)) };
  const p = await page(["home/hard"], (s) => { s.open = () => Promise.resolve({ ...home, view }); });
  return { p, line: p.root.querySelector(`[data-line="${waiting.line}"]`)! };
}

let { p, line } = await led({ to: "tab", id: "rules" });
const row = line.querySelector("button.goes");
assert.equal(row?.textContent, waiting.text, "the whole line is the one button");
assert.equal(line.querySelectorAll("button").length, 1);
row!.click();
await wait(80);
await through(p);   // a scene still to play comes first
assert.equal(p.root.querySelectorAll(".tab").find((t) => t.getAttribute("aria-current") === "page")?.dataset["tab"], "rules");

({ p, line } = await led({ to: "place", id: home.view.places.find((x) => x.place !== "town")!.place }));
line.querySelector("button.goes")!.click();
await wait(80);
await through(p);
assert.equal(p.root.querySelectorAll(".visit-page").length, 1);

// what it leads to isn't on any page there is: plain words, and no other name in it takes its place
({ line } = await led({ to: "card", id: "no_such_card" }));
assert.equal(line.querySelectorAll("button").length, 0);
assert.equal(line.querySelector("p.words")?.textContent, waiting.text);
