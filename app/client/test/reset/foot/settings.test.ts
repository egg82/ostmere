// Notifications and Sound, two rows of "More" (SC79): for this device, the five kinds, the absence's length or Off in one strip, and the
// hours. The browser's push and the server's two routes are made up; the rows, the sheet and the page are the real ones.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { wordIn, type WordId } from "../../../src/reset/shell/words";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { openMore, page, payload, pressMore, wait, type Page } from "../page";

const { view } = payload<Wire["Shown"]>("quiet");
const word = (id: WordId, blanks?: Record<string, string>): string => wordIn(view, id, blanks);

const FIVE = ["story", "trip", "project", "hands_free", "needs"] as const;
type Kinds = { after_hours: number | null; send_from_hour: number; send_until_hour: number } & Record<(typeof FIVE)[number], boolean>;
const OFF = { story: false, trip: false, project: false, hands_free: false, needs: false };
/** The kinds that a pod of the build before knows, while one answers. */
let before: readonly string[] | null = null;
let down = false;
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
  if (down) return Promise.resolve(reply(503, { code: "save_unavailable" }));
  if (method === "DELETE") { stored = null; return Promise.resolve(reply(204, null)); }
  const knows = before ?? FIVE;
  if (FIVE.some((kind) => kind in body! && !knows.includes(kind))) return Promise.resolve(reply(422, { code: "invalid_decision" }));
  const told = (): Response => reply(200, Object.fromEntries(Object.entries(stored!).filter(([k]) => knows.includes(k) || !(k in OFF))));
  if (!("send_from_hour" in body!)) return Promise.resolve(stored ? told() : reply(404, { code: "not_found" }));
  const { after_hours, send_from_hour, send_until_hour, ...rest } = JSON.parse(init!.body!) as Kinds;
  const kinds = Object.fromEntries(FIVE.filter((kind) => typeof rest[kind] === "boolean").map((kind) => [kind, rest[kind]]));
  stored = { ...OFF, ...stored, after_hours, send_from_hour, send_until_hour, ...kinds };
  return Promise.resolve(told());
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
/** The five rows, in their order. */
const lines = (): FakeEl[] => fakeDocument.body.querySelectorAll(".sm-kinds > .sm-line > .sm-two");
const press = (kind: (typeof FIVE)[number], to: boolean): void => lines()[FIVE.indexOf(kind)]!.children[to ? 0 : 1]!.click();
const on = (): string[] => FIVE.filter((_, i) => lines()[i]!.children[0]!.getAttribute("aria-pressed") === "true");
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
const [any, set] = one(".sm-times .sm-line > .sm-two").children;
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
stored = { ...OFF, after_hours: 168, send_from_hour: 8, send_until_hour: 20 };
await open();
assert.equal(summary(), word("turn_on"));
assert.deepEqual(picked(), [lengths[3]]);

// the five kinds are left alone by the absence, through off and on; the hours are theirs too
held = true;
stored = { ...OFF, after_hours: null, send_from_hour: 8, send_until_hour: 20, hands_free: true, story: true };
await open();
assert.deepEqual(on(), ["story", "hands_free"]);
assert.deepEqual(picked(), [word("turn_off")]);
assert.equal(one(".sm-times").hidden, false);
await pick(2);
assert.deepEqual([stored!.after_hours, stored!.hands_free, stored!.story], [24, true, true]);
await pick(0);
assert.deepEqual([stored!.after_hours, stored!.hands_free, stored!.story], [null, true, true]);
assert.equal(calls.filter((c) => c.method === "DELETE").length, 0);
assert.equal(held, true);
assert.deepEqual(picked(), [word("turn_off")]);

// two kinds pressed at once: the second doesn't take the first back
stored = { ...OFF, after_hours: 24, send_from_hour: 8, send_until_hour: 20 };
await open();
press("trip", true);
press("needs", true);
await wait(20);
assert.deepEqual([on(), FIVE.filter((kind) => stored![kind])], [["trip", "needs"], ["trip", "needs"]]);
press("trip", false);
press("needs", false);
await wait(20);
assert.deepEqual([on(), FIVE.filter((kind) => stored![kind])], [[], []]);

// a press shows at once, and goes back if it doesn't go through
stored = { ...OFF, after_hours: 24, send_from_hour: 8, send_until_hour: 20 };
await open();
down = true;
press("trip", true);
one(".sm-times .sm-line > .sm-two").children[0]!.click();
assert.deepEqual([on(), one(".sm-hours").hidden, said()], [["trip"], true, ""]);
await wait(20);
assert.deepEqual([on(), one(".sm-hours").hidden, said()], [[], false, word("reminders_failed")]);
down = false;

// a pod of the build before takes what it knows from a page that has the other kinds off
before = ["hands_free", "story"];
await pick(3);
assert.deepEqual([said(), stored.after_hours], ["", 72]);
before = null;

// what is on couldn't be read: a press reads it first, and takes nothing back that was on
stored = { ...OFF, after_hours: 24, send_from_hour: 8, send_until_hour: 20, story: true };
down = true;
await open();
down = false;
press("trip", true);
await wait(20);
assert.deepEqual([stored.after_hours, stored.send_from_hour, stored.story, stored.trip], [24, 8, true, true]);

// a pod of the build before answers: what it knows is shown and can be changed, a kind it doesn't know is refused, and nothing is lost
stored = { ...OFF, after_hours: 24, send_from_hour: 8, send_until_hour: 20, project: true };
before = ["hands_free", "story"];
await open();
assert.equal(summary(), word("turn_on"));
await pick(3);
press("story", true);
await wait(20);
assert.equal(said(), "");
press("trip", true);
await wait(20);
assert.equal(said(), word("reminders_failed"));
before = null;
press("trip", true);
await wait(20);
assert.equal(said(), "");
assert.deepEqual([stored.after_hours, on()], [72, ["story", "trip", "project"]]);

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
