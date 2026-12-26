// Notifications and Sound, two rows of "More" (SC79): for this device, the one kind that works, its length or Off in one strip, and the
// hours. The browser's push and the server's two routes are made up; the rows, the sheet and the page are the real ones.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { wordIn, type WordId } from "../../../src/reset/shell/words";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { openMore, page, payload, pressMore, wait, type Page } from "../page";

const { view } = payload<Wire["Shown"]>("quiet");
const word = (id: WordId, blanks?: Record<string, string>): string => wordIn(view, id, blanks);

type Kinds = { after_hours: number | null; send_from_hour: number; send_until_hour: number; hands_free: boolean; story: boolean };
let permission = "default";
/** What the browser does when the page subscribes: asks, and this is what the player answers. */
let answer = "granted";
let held = false, asked = 0;
let stored: Kinds | null = null;
const calls: { method: string; url: string; body: Record<string, unknown> | null }[] = [];

const sub = {
  toJSON: () => ({ endpoint: "https://push.made.up/1", keys: { p256dh: "made-p", auth: "made-a" } }),
  unsubscribe: () => { held = false; return Promise.resolve(true); },
};
const manager = {
  getSubscription: () => Promise.resolve(held ? sub : null),
  subscribe: () => {
    asked += 1;
    permission = answer;
    if (answer !== "granted") return Promise.reject(new Error("refused"));
    held = true;
    return Promise.resolve(sub);
  },
};
const reply = (status: number, body: unknown): Response => new Response(body === null ? null : JSON.stringify(body), { status });

globalThis.fetch = ((url: string, init?: { method?: string; body?: string }) => {
  const method = init?.method ?? "GET";
  const body = init?.body ? (JSON.parse(init.body) as Record<string, unknown>) : null;
  calls.push({ method, url, body });
  if (url === "/page-config.json") return Promise.resolve(reply(200, { reminders: { public_key: "BMFk", after_hours: [12, 24, 72, 168] } }));
  if (url !== "/api/reminders") return Promise.reject(new Error(`nothing answers ${url}`));
  if (method === "DELETE") { stored = null; return Promise.resolve(reply(204, null)); }
  if (body!["after_hours"] === null && body!["hands_free"] === null) return Promise.resolve(stored ? reply(200, stored) : reply(404, { code: "not_found" }));
  const { after_hours, send_from_hour, send_until_hour, hands_free, story } = JSON.parse(init!.body!) as Kinds;
  stored = { after_hours, send_from_hour, send_until_hour, hands_free, story };
  return Promise.resolve(reply(200, stored));
}) as typeof fetch;

let up: Page;
const one = (sel: string): FakeEl => {
  const found = fakeDocument.body.querySelector(`.sm-sheet ${sel}`);
  assert.ok(found, `the sheet has no ${sel}`);
  return found;
};
const said = (): string => one(".sm-notify > .sm-note").shown();
const summary = (): string => one(".sm-notify-row > .sm-head > .sm-state").textContent;
/** The strip: Off, then each length. */
const strip = (): FakeEl[] => one(".sm-kinds > .sm-two").children;
const picked = (): string[] => strip().filter((b) => b.getAttribute("aria-pressed") === "true").map((b) => b.textContent);
const puts = (): Record<string, unknown>[] => calls.filter((c) => c.method === "PUT").map((c) => c.body!);
const serverCalls = (): number => calls.filter((c) => c.url === "/api/reminders").length;

/** The page with the row opened on a browser as given. */
async function open(browser: { push?: boolean } = {}): Promise<Page> {
  calls.length = 0;
  up = await page(["quiet"], () => {
    Object.assign(navigator, { serviceWorker: { register: () => Promise.resolve(), ready: Promise.resolve({ pushManager: manager }) } });
    const Notification = { get permission() { return permission; } };
    Object.assign(globalThis, { Notification });
    for (const name of ["PushManager", "Notification"]) {
      if (browser.push === false) Reflect.deleteProperty(window, name);
      else Object.assign(window, { [name]: Notification });
    }
  });
  openMore(up.root);
  await wait(20);
  assert.equal(serverCalls(), 0, "the server is asked before the row is opened");
  openMore(up.root, "notify");
  await wait(20);
  return up;
}
const pick = async (n: number): Promise<void> => {
  strip()[n]!.click();
  await wait(20);
};
const lengths = [word("reminders_h12", { n: "12" }), word("reminders_h24"), word("reminders_h72", { n: "3" }), word("reminders_h168")];

// off: nothing asked of the browser yet
await open();
assert.equal(summary(), word("turn_off"));
assert.deepEqual(strip().map((b) => b.textContent), [word("turn_off"), ...lengths]);
assert.deepEqual(picked(), [word("turn_off")]);
assert.equal(said(), "");
assert.equal(asked, 0, "permission is asked before a tap");
assert.equal(one(".sm-times").hidden, true);
assert.equal(puts().length, 0);

// a length: the browser is asked on the tap, and only the absence is turned on
await pick(2);
assert.equal(asked, 1);
assert.deepEqual([stored!.after_hours, stored!.hands_free, stored!.story, stored!.send_from_hour, stored!.send_until_hour], [24, false, false, 9, 21]);
assert.equal(summary(), word("turn_on"));
assert.deepEqual(picked(), [lengths[1]]);
assert.equal(one(".sm-times").hidden, false);
await pick(3);
assert.equal(stored!.after_hours, 72);

// the hours: picked from the page's own lists, or any time at all
const hour = (which: number, value: number): void => {
  one(".sm-hours").querySelectorAll(".pick-button")[which]!.click();
  one(".sm-hours").querySelectorAll(".pick-list")[which]!.querySelectorAll(".pick-option").find((o) => o.getAttribute("data-value") === String(value))!.click();
};
hour(0, 7);
hour(1, 22);
await wait(20);
assert.deepEqual([stored!.send_from_hour, stored!.send_until_hour], [7, 22]);
const [any, set] = one(".sm-notify .sm-line > .sm-two").children;
any!.click();
await wait(20);
assert.equal(stored!.send_from_hour, stored!.send_until_hour);
assert.equal(one(".sm-hours").hidden, true);
set!.click();
await wait(20);
assert.deepEqual([stored!.send_from_hour, stored!.send_until_hour], [7, 22]);

// off again: the row is taken back and the browser lets go
await pick(0);
assert.equal(stored, null);
assert.equal(held, false);
assert.equal(summary(), word("turn_off"));
assert.equal(one(".sm-times").hidden, true);

// a device that has it on already shows so
permission = "granted";
held = true;
stored = { after_hours: 168, send_from_hour: 8, send_until_hour: 20, hands_free: false, story: false };
await open();
assert.equal(summary(), word("turn_on"));
assert.deepEqual(picked(), [lengths[3]]);

// the old game's other two kinds stay as they are stored, through off and on; the hours are theirs too
held = true;
stored = { after_hours: null, send_from_hour: 8, send_until_hour: 20, hands_free: true, story: true };
await open();
assert.deepEqual(picked(), [word("turn_off")]);
assert.equal(one(".sm-times").hidden, false);
await pick(2);
assert.deepEqual([stored!.after_hours, stored!.hands_free, stored!.story], [24, true, true]);
await pick(0);
assert.deepEqual([stored!.after_hours, stored!.hands_free, stored!.story], [null, true, true]);
assert.equal(calls.filter((c) => c.method === "DELETE").length, 0);
assert.equal(held, true);
assert.deepEqual(picked(), [word("turn_off")]);

// denied at the tap
permission = "default";
answer = "denied";
held = false;
stored = null;
await open();
await pick(2);
assert.equal(said(), word("reminders_denied"));
assert.equal(one(".sm-kinds").hidden, true);
assert.equal(puts().length, 0);
// and denied already
await open();
assert.equal(said(), word("reminders_denied"));

// a browser that can't: the row says so and is still
await open({ push: false });
assert.equal(summary(), word("not_here"));
assert.equal(one(".sm-notify-row > .sm-head").disabled, true);
assert.equal(one(".sm-notify-row > .sm-body").hidden, true);

// Sound is two presses, More and Off, kept over a reload; no other switch is on the page (SC65)
{
  const kept = new Map<string, string>();
  Object.assign(globalThis, { localStorage: { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => { kept.set(k, v); }, removeItem: (k: string) => { kept.delete(k); } } });
  const pressedOf = (): (string | null)[] => one(".sm-soundrow > .sm-two").children.map((b) => b.getAttribute("aria-pressed"));
  const rail = (): string | null => up.root.querySelector(".foot > .sm-sound")!.getAttribute("aria-pressed");
  up = await page(["quiet"]);
  openMore(up.root);
  assert.equal(up.root.querySelectorAll(".sound-button").length + fakeDocument.body.querySelectorAll(".sound-button").length, 0, "no button on the page");
  assert.deepEqual(one(".sm-soundrow > .sm-two").children.map((b) => b.textContent), [word("turn_on"), word("turn_off")]);
  assert.deepEqual(pressedOf(), ["true", "false"], "on by default");
  one(".sm-soundrow > .sm-two").children[1]!.click();
  assert.deepEqual(pressedOf(), ["false", "true"]);
  assert.equal(kept.get("ashfall.sound"), "0");
  pressMore(up.root);
  up = await page(["quiet"]);
  openMore(up.root);
  assert.deepEqual(pressedOf(), ["false", "true"], "and after a reload");
  assert.equal(rail(), "false");
}
