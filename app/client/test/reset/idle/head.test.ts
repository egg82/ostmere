// The head of the mix of somebody idle names the first job and says why it can't run (SC43), and carries the dot.
import assert from "node:assert/strict";
import { wait } from "../page";
import { said as words, town, who } from "./view";

const p = await town({ them: true, me: false });
p.root.querySelector(`.townsfolk .person-main[data-person="${who}"]`)!.click();
p.root.querySelector(".rules-page .rule-mix")!.click();
await wait(5);
const said = p.root.querySelector(".mix-head .mt-idle")!;
assert.equal(said.hidden, false);
assert.equal(said.textContent, words);
assert.ok(said.classList.contains("idle-said"));
