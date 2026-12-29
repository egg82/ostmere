// "Another device" (reset/foot/device/), a row of "More", on payloads of fixtures/reset and a made-up account.
import assert from "node:assert/strict";
import { CODE, WORDS } from "../../../fixtures/reset-account";
import type { Wire } from "../../../src/api/reset";
import { ApiFailure } from "../../../src/api/api";
import { dateOf } from "../../../src/game/page/format";
import { wordIn, type WordId } from "../../../src/reset/shell/words";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { openMore, page, payload, pressMore, wait, type Page } from "../page";

const { view } = payload<Wire["Shown"]>("quiet");
const word = (id: WordId, blanks?: Record<string, string>): string => wordIn(view, id, blanks);
const refused = (code: "network" | "rate_limited" | "not_found") => () => Promise.reject(new ApiFailure(code, "made up"));

// no countdown runs once the row is shut
const running = new Set<number>();
let clock = 0, reloads = 0, ticks: (() => void) | null = null, next = 0;
performance.now = () => clock;
const stored: string[] = [];

/** What the row opened to, kept: once shut it is off the page, and what it holds is still to be read. */
let device!: FakeEl;
let up!: Page;
const sheet = (): FakeEl => device;
function show(): void {
  device = openMore(up.root, "device").querySelector(".sm-device")!;
}
const close = (): void => { pressMore(up.root); };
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
  up = p;
  show();
  await wait(5);
  return p;
}

/** Everything a node holds: its text, fields' values and attributes. */
function holds(n: FakeEl): string {
  return [n.value, ...n.attrValues(), ...n.kids.map((k) => (typeof k === "string" ? k : holds(k)))].join("|");
}
function assertNoSecret(): void {
  const all = holds(fakeDocument.body) + holds(device) + stored.join("|");
  for (const secret of [CODE, ...WORDS.split("-")]) assert.ok(!all.includes(secret), "a secret is left behind");
}

// a code is made as the sheet opens, with its QR code and the time it has left; time up, it is gone and another can be made
await open();
assert.equal(part(".device-code-text").textContent, CODE);
assert.equal(sheet().querySelectorAll("svg").length, 1);
assert.ok(said(".device-code").includes(word("code_left", { d: "10m 0s" })));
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
assert.ok(holds(device).includes(CODE), "the search for secrets finds none while one is up");
close();
assert.equal(running.size, 0, "a countdown runs with the sheet closed");
assertNoSecret();

// another row opened in its place: the same
await open();
openMore(up.root, "feedback");
assert.equal(running.size, 0, "a countdown runs behind another row");
assertNoSecret();
close();

// a code refused, or unanswered, says so and offers another
for (const [code, id] of [["rate_limited", "make_limited"], ["network", "no_answer"]] as const) {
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
close();
answer();
await wait(5);
assert.equal(running.size, 0, "a countdown started behind a closed sheet");
assertNoSecret();

// words: made on a tap, shown once, to save or to copy; gone when the row is opened again, which now asks before replacing them
let made = 0;
await open((q) => {
  const real = q.account.makeWords;
  q.account.makeWords = () => { made += 1; return real(); };
});
assert.equal(made, 0, "words were made unasked");
button(".device-words", "words_make_short").click();
await wait(5);
assert.equal(made, 1);
assert.deepEqual(part(".devices-words-list").children.map((s) => s.textContent), WORDS.split("-"));
assert.ok(said(".device-words").includes(word("words_once")));
button(".device-words", "words_save");
assert.equal(Reflect.get(part(".devices-wordsform"), "action"), "/made-up");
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
close();
assertNoSecret();
show();
await wait(5);
assert.equal(sheet().querySelector(".devices-wordsform"), null, "the words are shown again");

// a double tap on Replace changes nothing: the button under the finger says Keep by then, and Replace stands to its left
const replace = button(".device-words", "words_replace");
replace.click();
replace.click();
await wait(5);
assert.equal(made, 1, "words were replaced by a double tap");
assert.equal(replace.textContent, word("words_replace"));
replace.click();
assert.equal(replace.textContent, word("ask_keep"));
assert.equal(replace.hidden, false);
const yes = button(".device-words", "words_replace");
assert.deepEqual(replace.parentNode!.children.indexOf(yes), replace.parentNode!.children.indexOf(replace) - 1);
assert.ok(said(".device-words").includes(word("words_replace_costs")));
yes.click();
await wait(5);
assert.equal(made, 2);
close();

// words refused; whether there are any unknown; closed while they are on their way
await open((q) => { q.account.makeWords = refused("rate_limited"); });
button(".device-words", "words_make_short").click();
await wait(5);
assert.ok(said(".device-words").includes(word("make_limited")));
assert.equal(button(".device-words", "words_make_short").disabled, false);
close();
await open((q) => { q.account.me = refused("network"); });
assert.ok(said(".device-words").includes(word("no_answer")));
assert.deepEqual(sheet().querySelectorAll(".device-words button").map((b) => b.hidden), [true, true], "words can be replaced unasked, not knowing there are some");
close();
await open((q) => {
  const real = q.account.makeWords;
  q.account.makeWords = () => new Promise((done) => { answer = () => { void real().then(done); }; });
});
button(".device-words", "words_make_short").click();
close();
answer();
await wait(5);
assertNoSecret();

// the browsers: shut at first, with how many; each with when it was last used, this one named
const rows = (): FakeEl[] => sheet().querySelectorAll(".device-row");
const names = (): string[] => sheet().querySelectorAll(".device-name").map((n) => n.textContent);
const own = (row: number): FakeEl => rows()[row]!.querySelector(".quiet-button")!;
const yesOf = (row: number): FakeEl => rows()[row]!.querySelector(".main-button")!;
const asks = (): boolean => sheet().querySelectorAll(".device-row .main-button").some((b) => !b.hidden);
let removed: number[] = [];
const counting = (q: Page): void => {
  const real = q.account.removeDevice;
  q.account.removeDevice = (id) => { removed.push(id); return real(id); };
};
await open(counting);
const list = (): FakeEl => part(".device-browsers > .sm-body");
assert.equal(list().hidden, true, "the list is open unasked");
assert.equal(part(".device-browsers > .sm-head > .sm-state").textContent, "2");
part(".device-browsers > .sm-head").click();
assert.equal(list().hidden, false);
assert.deepEqual(names(), ["Firefox on Linux", "Safari on a phone"]);
assert.ok(rows()[0]!.shown().includes(word("devices_list_this")));
assert.ok(!rows()[1]!.shown().includes(word("devices_list_this")));
assert.ok(rows()[1]!.shown().includes(word("devices_list_seen", { seen: dateOf("2026-02-03T04:05:06Z") })), "no date");
assert.equal(asks(), false);

// a double tap on Remove changes nothing: the button under the finger says Keep by then, and Remove stands to its left
const remove = own(1);
assert.equal(remove.textContent, word("devices_list_remove"));
remove.click();
remove.click();
await wait(5);
assert.deepEqual(removed, [], "a double tap removed a browser");
assert.equal(asks(), false);
remove.click();
assert.equal(remove.textContent, word("ask_keep"));
assert.equal(remove.hidden, false);
assert.equal(yesOf(1).textContent, word("devices_list_remove"));
assert.equal(yesOf(1).hidden, false);
assert.equal(remove.parentNode!.children.indexOf(yesOf(1)), remove.parentNode!.children.indexOf(remove) - 1);
assert.ok(rows()[1]!.shown().includes(word("devices_signs_out")));
remove.click();
assert.equal(asks(), false);
assert.ok(!rows()[1]!.shown().includes(word("devices_signs_out")));
remove.click();
yesOf(1).click();
await wait(5);
assert.deepEqual(removed, [2]);
assert.deepEqual(names(), ["Firefox on Linux"]);
assert.equal(reloads, 0);

// this one: the page starts again
own(0).click();
assert.ok(rows()[0]!.shown().includes(word("devices_signs_out_this")));
yesOf(0).click();
await wait(5);
assert.deepEqual(removed, [2, 1]);
assert.equal(reloads, 1);
close();

// the list refused; a removal refused, or unanswered, leaves the row and says so; one gone already is just gone
await open((q) => { q.account.devices = refused("network"); });
assert.ok(said(".device-browsers").includes(word("no_answer")));
assert.equal(rows().length, 0);
assert.equal(list().hidden, false, "what went wrong is left shut away");
close();
for (const [code, id] of [["rate_limited", "try_again"], ["network", "no_answer"]] as const) {
  reloads = 0;
  await open((q) => { q.account.removeDevice = refused(code); });
  own(0).click();
  yesOf(0).click();
  await wait(5);
  assert.equal(reloads, 0, "the page started again though the removal was refused");
  assert.equal(rows().length, 2);
  assert.ok(said(".device-browsers").includes(word(id)));
  close();
}
await open((q) => {
  const real = q.account.removeDevice;
  q.account.removeDevice = async (id) => { await real(id); return refused("not_found")(); };
});
own(1).click();
yesOf(1).click();
await wait(5);
assert.equal(rows().length, 1);
assert.ok(!said(".device-browsers").includes(word("try_again")));
close();

// this browser removed with the sheet closed before the answer: the page still starts again
reloads = 0;
await open((q) => {
  const real = q.account.removeDevice;
  q.account.removeDevice = (id) => new Promise((done) => { answer = () => { void real(id).then(done); }; });
});
own(0).click();
yesOf(0).click();
close();
answer();
await wait(5);
assert.equal(reloads, 1);
