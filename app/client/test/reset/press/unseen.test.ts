// A card closed before the answer to its button came: the refusal is read on the closed card, and is in its place once reopened.
import assert from "node:assert/strict";
import type { Reply } from "../../../src/reset/shell/server";
import type { FakeEl } from "../../fake-dom";
import { openSheetOf, page, wait } from "../page";

let answer: (got: Reply) => void = () => undefined;
const p = await page(["quiet"], (server) => {
  server.act = () => new Promise((done) => { answer = done; });
});
const inBody = (n: FakeEl | null): boolean => n !== null && (n.className === "card-body" || inBody(n.parent));
const row = p.root.querySelectorAll(".work-card").find((r) => r.querySelector(".card-more")!.dataset["card"] === "c01")!;
const head = row.querySelector(".card-more")!;
const said = (): FakeEl[] => p.root.querySelectorAll(".refused").filter((n) => n.textContent !== "");

head.click();
openSheetOf(p).querySelector(".card-start .main-button")!.click();
openSheetOf(p).querySelector(".sheet-actions button")!.click();   // closed with the answer still to come
await wait();
answer({ kind: "refused", why: "greyed", blocked: null, cannot_go: [], view: null });
await wait(20);
assert.equal(said().length, 1, "the refusal isn't said");
assert.equal(inBody(said()[0]!), false, "it is said inside the closed card, where nobody sees it");

head.click();
assert.equal(said().length, 1);
assert.equal(said()[0]!.parent!.className, "card-start", "open again, it stands by its button");

// one read while the card was open stays with the card
head.click();
assert.equal(inBody(said()[0]!), true);
