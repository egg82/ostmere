// "Another device" (reset/foot/device/), on payloads of fixtures/reset and a made-up account.
import assert from "node:assert/strict";
import { CODE, WORDS } from "../../../fixtures/reset-account";
import type { Wire } from "../../../src/api/reset";
import { ApiFailure } from "../../../src/api/api";
import { dateOf } from "../../../src/game/page/format";
import { wordIn, type WordId } from "../../../src/reset/shell/words";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { page, payload, until, wait, type Page } from "../page";

const { view } = payload<Wire["Shown"]>("quiet");
const word = (id: WordId, blanks?: Record<string, string>): string => wordIn(view, id, blanks);
const refused = (code: "network" | "rate_limited" | "not_found") => () => Promise.reject(new ApiFailure(code, "made up"));

// no countdown runs once the sheet is closed
const running = new Set<number>();
let clock = 0, reloads = 0, ticks: (() => void) | null = null, next = 0;
performance.now = () => clock;
const stored: string[] = [];

const sheet = (): FakeEl => fakeDocument.body.querySelector("dialog.device-sheet")!;
const part = (selector: string): FakeEl => {
  const found = sheet().querySelector(selector);
  assert.ok(found, `the sheet has no ${selector}`);
  return found;
};
const button = (within: string, id: WordId): FakeEl => {
  const found = sheet().querySelectorAll(`${within} button`).find((b) => b.textContent === word(id) && !b.hidden);
  assert.ok(found, `${within} has no button ${id}`);
  return found;
};
const said = (within: string): string => part(within).shown();

async function open(change: (p: Page) => void = () => undefined): Promise<Page> {
  const p = await page(["quiet"]);
  Object.assign(window, {
    setInterval: (f: () => void) => { ticks = f; running.add(next += 1); return next; },
    clearInterval: (n: number) => { running.delete(n); },
  });
  Object.assign(globalThis, { location: { pathname: "/made-up", reload: () => { reloads += 1; } } });
  Object.assign(navigator, { clipboard: { writeText: () => Promise.resolve() } });
  const keeping = { getItem: () => null, removeItem: () => undefined, setItem: (_k: string, v: string) => { stored.push(v); } };
  Object.assign(globalThis, { localStorage: keeping, sessionStorage: keeping });
  change(p);
  const link = p.root.querySelectorAll(".foot-link")[1];
  assert.ok(link, "the foot has no second link");
  assert.equal(link.textContent, word("devices_open"));
  link.click();
  await wait(5);
  return p;
}

/** Everything a node holds: its text, fields' values and attributes. */
function holds(n: FakeEl): string {
  const attrs = [...(n as unknown as { attrs: Map<string, string> }).attrs.values()];
  return [n.value, ...attrs, ...n.kids.map((k) => (typeof k === "string" ? k : holds(k)))].join("|");
}
function assertNoSecret(): void {
  const all = holds(fakeDocument.body) + stored.join("|");
  for (const secret of [CODE, ...WORDS.split("-")]) assert.ok(!all.includes(secret), "a secret is left behind");
}

// a code is made as the sheet opens, with its QR code and the time it has left; time up, it is gone and another can be made
await open();
assert.equal(part(".device-code-text").textContent, CODE);
assert.equal(sheet().querySelectorAll("svg").length, 1);
assert.ok(said(".device-code").includes(word("code_note", { d: "10m 0s" })));
assert.equal(running.size, 1);
clock += 600_000;
ticks!();
assert.equal(part(".device-code-text").textContent, "");
assert.equal(sheet().querySelectorAll("svg").length, 0);
assert.ok(said(".device-code").includes(word("code_gone")));
assert.equal(running.size, 0);
button(".device-code", "code_new").click();
await wait(5);
assert.equal(part(".device-code-text").textContent, CODE);

// closed: no countdown, and nothing of the code left
assert.ok(holds(fakeDocument.body).includes(CODE), "the search for secrets finds none while one is up");
button(".sheet-actions", "close").click();
assert.equal(running.size, 0, "a countdown runs with the sheet closed");
assertNoSecret();

// a code refused, or unanswered, says so and offers another
for (const [code, id] of [["rate_limited", "try_again"], ["network", "no_answer"]] as const) {
  await open((p) => { p.account.makeCode = refused(code); });
  assert.ok(said(".device-code").includes(word(id)));
  button(".device-code", "code_new");
}

// closed while the code is on its way: it is not shown, and no countdown starts
let answer = (): void => undefined;
await open((p) => {
  const real = p.account.makeCode;
  p.account.makeCode = () => new Promise((done) => { answer = () => { void real().then(done); }; });
});
sheet().close();
answer();
await wait(5);
assert.equal(running.size, 0, "a countdown started behind a closed sheet");
assertNoSecret();

// words: made on a tap, shown once, to save or to copy; gone when the sheet is opened again, which now asks before replacing them
let p = await open((q) => {
  const real = q.account.makeWords;
  q.account.makeWords = () => { made += 1; return real(); };
});
let made = 0;
assert.equal(made, 0, "words were made unasked");
button(".device-words", "words_make").click();
await wait(5);
assert.equal(made, 1);
assert.deepEqual(part(".devices-words-list").children.map((s) => s.textContent), WORDS.split("-"));
assert.ok(said(".device-words").includes(word("words_note")));
button(".device-words", "words_save");
assert.equal((part(".devices-wordsform") as unknown as { action: string }).action, "/made-up");
let copied = "";
Object.assign(navigator, { clipboard: { writeText: (t: string) => { copied = t; return Promise.resolve(); } } });
button(".device-words", "words_copy").click();
await wait(5);
assert.equal(copied, WORDS);
assert.ok(said(".device-words").includes(word("words_copied")));
Object.assign(navigator, { clipboard: { writeText: () => Promise.reject(new Error("denied")) } });
button(".device-words", "words_copy").click();
await wait(5);
assert.ok(said(".device-words").includes(word("words_copy_failed")));
sheet().close();
assertNoSecret();
p.root.querySelectorAll(".foot-link")[1]!.click();
await wait(5);
assert.equal(sheet().querySelector(".devices-wordsform"), null, "the words are shown again");
button(".device-words", "words_remake").click();
await wait(5);
assert.equal(made, 1, "words were replaced on one tap");
assert.ok(said(".device-words").includes(word("words_replace_ask")));
button(".device-words", "words_remake").click();
await wait(5);
assert.equal(made, 2);
sheet().close();

// words refused; whether there are any unknown; closed while they are on their way
await open((q) => { q.account.makeWords = refused("rate_limited"); });
button(".device-words", "words_make").click();
await wait(5);
assert.ok(said(".device-words").includes(word("try_again")));
assert.equal(button(".device-words", "words_make").disabled, false);
sheet().close();
await open((q) => { q.account.me = refused("network"); });
assert.ok(said(".device-words").includes(word("no_answer")));
assert.equal(part(".device-words button").hidden, true, "words can be replaced unasked, not knowing there are some");
sheet().close();
await open((q) => {
  const real = q.account.makeWords;
  q.account.makeWords = () => new Promise((done) => { answer = () => { void real().then(done); }; });
});
button(".device-words", "words_make").click();
sheet().close();
answer();
await wait(5);
assertNoSecret();

// the browsers: each with when it was last used, this one named; Remove asks first
const rows = (): FakeEl[] => sheet().querySelectorAll(".device-row");
const names = (): string[] => sheet().querySelectorAll(".device-name").map((n) => n.textContent);
const tap = (row: number, id: WordId): void => {
  const found = rows()[row]!.querySelectorAll("button").find((b) => b.textContent === word(id));
  assert.ok(found, `row ${row} has no button ${id}`);
  found.click();
};
let removed: number[] = [];
const counting = (q: Page): void => {
  const real = q.account.removeDevice;
  q.account.removeDevice = (id) => { removed.push(id); return real(id); };
};
await open(counting);
assert.deepEqual(names(), ["Firefox on Linux", "Safari on a phone"]);
assert.ok(rows()[0]!.textContent.includes(word("devices_list_this")));
assert.ok(!rows()[1]!.textContent.includes(word("devices_list_this")));
for (const [n, when] of ["2026-03-04T05:06:07Z", "2026-02-03T04:05:06Z"].entries()) assert.ok(rows()[n]!.textContent.includes(word("devices_list_seen", { seen: dateOf(when) })), "no date");
tap(1, "devices_list_remove");
assert.ok(rows()[1]!.textContent.includes(word("devices_list_remove_ask")));
assert.deepEqual(removed, []);
tap(1, "devices_list_remove_no");
assert.ok(!sheet().textContent.includes(word("devices_list_remove_ask")));
tap(1, "devices_list_remove");
tap(1, "devices_list_remove_yes");
await wait(5);
assert.deepEqual(removed, [2]);
assert.deepEqual(names(), ["Firefox on Linux"]);
assert.equal(reloads, 0);

// this one: the page starts again
tap(0, "devices_list_remove");
tap(0, "devices_list_remove_yes");
await wait(5);
assert.deepEqual(removed, [2, 1]);
assert.equal(reloads, 1);
sheet().close();

// the list refused; a removal refused, or unanswered, leaves the row and says so; one gone already is just gone
await open((q) => { q.account.devices = refused("network"); });
assert.ok(said(".device-browsers").includes(word("no_answer")));
assert.equal(rows().length, 0);
sheet().close();
for (const [code, id] of [["rate_limited", "try_again"], ["network", "no_answer"]] as const) {
  reloads = 0;
  await open((q) => { q.account.removeDevice = refused(code); });
  tap(0, "devices_list_remove");
  tap(0, "devices_list_remove_yes");
  await wait(5);
  assert.equal(reloads, 0, "the page started again though the removal was refused");
  assert.equal(rows().length, 2);
  assert.ok(said(".device-browsers").includes(word(id)));
  sheet().close();
}
await open((q) => {
  const real = q.account.removeDevice;
  q.account.removeDevice = async (id) => { await real(id); return refused("not_found")(); };
});
tap(1, "devices_list_remove");
tap(1, "devices_list_remove_yes");
await wait(5);
assert.equal(rows().length, 1);
assert.ok(!said(".device-browsers").includes(word("try_again")));
sheet().close();

// this browser removed with the sheet closed before the answer: the page still starts again
reloads = 0;
await open((q) => {
  const real = q.account.removeDevice;
  q.account.removeDevice = (id) => new Promise((done) => { answer = () => { void real(id).then(done); }; });
});
tap(0, "devices_list_remove");
tap(0, "devices_list_remove_yes");
sheet().close();
answer();
await wait(5);
assert.equal(reloads, 1);
