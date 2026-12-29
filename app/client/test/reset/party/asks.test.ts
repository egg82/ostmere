// What the server says of a party, or of a mix, when it is still catching up, when it knows of somebody the page doesn't, and of
// somebody hurt (SC27).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { Forecast } from "../../../src/reset/mixes/forecast";
import { Actions } from "../../../src/reset/shell/actions";
import type { FakeEl } from "../../fake-dom";
import { openSheetOf, page, payload, wait, type Page } from "../page";

const behind: Wire["CatchingUp"] = { kind: "catching_up", town: "Lower Example", picture: null, reached_at: 0, until_at: 1, own_words: payload<Wire["Shown"]>("quiet").view.own_words };
const card = (p: Page, id: string): FakeEl => p.root.querySelectorAll(".card-more").find((h) => h.dataset["card"] === id)!.closest(".work-card")!;
const open = async (p: Page, id: string): Promise<FakeEl> => { const c = card(p, id); c.querySelector(".card-more")!.click(); await wait(); return openSheetOf(p); };
const send = (c: FakeEl): FakeEl => c.querySelector(".party-foot")!.querySelector(".main-button")!;
const note = (c: FakeEl): string => c.querySelector(".party-note")!.textContent;
const row = (c: FakeEl, id: string): FakeEl => c.querySelectorAll(".candidate").find((b) => b.dataset["person"] === id)!;
const why = (c: FakeEl, id: string): string => row(c, id).querySelector(".why-kept")!.textContent;

// still catching up: with no answer to that either, the player can try again; once it has caught up the odds are there by themselves
let up = false;
let p = await page(["sending/board"], (s) => {
  const { party } = s;
  s.party = (r) => (up ? party(r) : Promise.resolve(behind));
});
const { server } = p;
const opens = server.open;
server.open = () => Promise.reject(new Error("offline"));
let c = await open(p, "c21");
assert.deepEqual([send(c).textContent, send(c).getAttribute("aria-disabled")], ["Try again", null]);
server.open = () => { up = true; return opens(); };
send(c).click();
await wait(20);
c = openSheetOf(p);
assert.deepEqual([send(c).textContent, c.querySelectorAll(".outcome-n").every((n) => n.textContent.endsWith("%"))], ["Send Sunniva Attercliffe", true]);

// until an answer has named the one who goes, the button names nobody
p = await page(["sending/board"], (s) => { s.party = () => new Promise(() => undefined); });
assert.equal(send(await open(p, "c21")).textContent, "Send them");

// a mix's forecast is asked for again as well, though the count of actions is the same once the server has caught up
const after = payload<Wire["Preview"]>("preview");
const said: (Wire["Preview"] | Wire["CatchingUp"])[] = [behind, after];
let opened = 0;
p = await page(["quiet"], (s) => { s.preview = () => Promise.resolve(said.shift()!); });
const reopen = p.server.open;
p.server.open = () => { opened += 1; return reopen(); };
const forecast = new Forecast(new Actions(p.server, p.held), () => undefined);
forecast.try([{ kind: "delete_mix", mix: "m1" }]);
await wait(20);
assert.deepEqual([forecast.after, forecast.waiting, opened], [after, false, 1]);

// the server's reason comes before the page's own count, which doesn't know of somebody the player hasn't met
p = await page(["sending/board"], (s) => {
  const { party } = s;
  s.party = async (r) => {
    const got = await party(r);
    return got.kind === "party" ? { ...got, party: { ...got.party, blocked: { reason: "2 more needed", short: [], unmet: [], halves: [], waits_for: [], unfelt: null } } } : got;
  };
});
c = await open(p, "c25");
assert.deepEqual([note(c), send(c).getAttribute("aria-disabled")], ["2 more needed", "true"]);

// somebody hurt: up from bed and then a full day, or a full day alone once they are up; the same is said of one who is picked
p = await page(["sending/board"]);
c = await open(p, "c20");
assert.equal(why(c, "p16"), "Hurt, up in 2 days. Can work a full day in 5 days.");
assert.equal(why(c, "p31"), "Can work a full day in 3 days.");
assert.equal(why(c, "p01"), "In bed until Thursday, with a paint tin's dent in one foot.", "no hurt of theirs is sent, so the written reason stands");
const hurt = payload<Wire["Shown"]>("sending/board");
hurt.view.cards = hurt.view.cards.map((x) => (x.card === "c21" ? { ...x, usual: ["p16"] } : x));
p = await page([], (s) => {
  s.open = () => Promise.resolve(hurt);
  s.party = () => Promise.resolve({ kind: "party", party: { ...hurt.view.cards[0]!.if_empty!, card: "c21", going: [{ id: "p16", name: "Sixteenth" }],
    blocked: { reason: "That can't be done now.", short: [], unmet: [], halves: [], waits_for: [], unfelt: null }, cannot_go: [{ person: "p16", name: "Sixteenth", because: "That can't be done now." }] } });
});
c = await open(p, "c21");
assert.equal(note(c), "That can't be done now. Sixteenth: Hurt, up in 2 days. Can work a full day in 5 days.");
