// The head of the mix of somebody idle says "idle", with the reason the first job gives (SC43), and carries the dot.
import assert from "node:assert/strict";
import { wait } from "../page";
import { town, who, why, word } from "./view";

const p = await town({ them: true, me: false });
p.root.querySelector(`.townsfolk .person-main[data-person="${who}"]`)!.click();
p.root.querySelector(".person-sheet .to-person")!.click();
await wait(5);
const said = p.root.querySelector(".mix-head .mt-idle")!;
assert.equal(said.hidden, false);
assert.equal(said.textContent, `${word("idle")} \u00b7 ${why}`);
assert.ok(said.classList.contains("idle-said"));
