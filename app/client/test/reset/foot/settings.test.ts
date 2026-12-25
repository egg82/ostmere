// The settings (reset/foot/settings/): notifications for this device on today's row, with the one kind that works listed (SC79). The
// browser's push and the server's two routes are made up; the row, the sheet and the page are the real ones.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { wordIn, type WordId } from "../../../src/reset/shell/words";
import { FakeEvent, fakeDocument, type FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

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

const sheet = (): FakeEl => {
  const found = fakeDocument.body.querySelector("dialog.settings-sheet");
  assert.ok(found, "no settings sheet");
  return found;
};
const one = (sel: string): FakeEl => {
  const found = sheet().querySelector(sel);
  assert.ok(found, `the sheet has no ${sel}`);
  return found;
};
const said = (): string => one(".reminders-said").textContent;
const puts = (): Record<string, unknown>[] => calls.filter((c) => c.method === "PUT").map((c) => c.body!);
const serverCalls = (): number => calls.filter((c) => c.url === "/page-config.json" || c.url === "/api/reminders").length;

/** The page with the settings opened on a browser as given. */
async function open(browser: { push?: boolean } = {}): Promise<Page> {
  calls.length = 0;
  const p = await page(["quiet"]);
  Object.assign(navigator, { serviceWorker: { register: () => Promise.resolve(), ready: Promise.resolve({ pushManager: manager }) } });
  const Notification = { get permission() { return permission; } };
  Object.assign(globalThis, { Notification });
  for (const name of ["PushManager", "Notification"]) {
    if (browser.push === false) Reflect.deleteProperty(window, name);
    else Object.assign(window, { [name]: Notification });
  }
  const link = p.root.querySelector('.foot-link[data-part="settings"]');
  assert.ok(link, "the foot has no settings");
  assert.equal(link.textContent, word("settings"));
  assert.equal(serverCalls(), 0, "the server is asked before the settings are opened");
  link.click();
  await wait(20);
  return p;
}
const turn = async (on: boolean): Promise<void> => {
  const box = one(".reminders-away-kind input");
  box.checked = on;
  box.dispatchEvent(new FakeEvent("change"));
  await wait(20);
};

// off: one kind listed, nothing asked of the browser yet
await open();
assert.equal(one(".part-heading").textContent, word("heading/reminders_heading"));
assert.equal(sheet().querySelectorAll(".reminders-kind").length, 1);
assert.equal(said(), word("reminders_lead"));
assert.equal(asked, 0, "permission is asked before a tap");
assert.equal(one(".reminders-window").hidden, true);
assert.equal(puts().length, 0);

// on: the browser is asked on the tap, and only the absence is turned on
await turn(true);
assert.equal(asked, 1);
assert.deepEqual([stored!.after_hours, stored!.hands_free, stored!.story, stored!.send_from_hour, stored!.send_until_hour], [24, false, false, 9, 21]);
assert.equal(said(), word("reminders_is_on"));
assert.equal(one(".reminders-window").hidden, false);
const choices = sheet().querySelectorAll(".reminders-choice");
assert.deepEqual(choices.map((c) => c.shown()), [word("reminders_h12", { n: "12" }), word("reminders_h24"), word("reminders_h72", { n: "3" }), word("reminders_h168")]);
const threeDays = choices[2]!.querySelector("input")!;
threeDays.checked = true;
threeDays.dispatchEvent(new FakeEvent("change"));
await wait(20);
assert.equal(stored!.after_hours, 72);

// off again: the row is taken back and the browser lets go
await turn(false);
assert.equal(stored, null);
assert.equal(held, false);
assert.equal(said(), word("reminders_is_off"));

// a device that has it on already shows so
permission = "granted";
held = true;
stored = { after_hours: 168, send_from_hour: 8, send_until_hour: 20, hands_free: false, story: false };
await open();
assert.equal(one(".reminders-away-kind input").checked, true);
assert.equal(said(), word("reminders_is_on"));
assert.equal(sheet().querySelectorAll(".reminders-choice input").find((i) => i.checked)?.value, "168");

// the old game's other two kinds stay as they are stored, through off and on
held = true;
stored = { after_hours: null, send_from_hour: 8, send_until_hour: 20, hands_free: true, story: true };
await open();
assert.equal(one(".reminders-away-kind input").checked, false);
assert.equal(said(), word("reminders_lead"), "a kind that isn't listed reads as on");
await turn(true);
assert.deepEqual([stored!.after_hours, stored!.hands_free, stored!.story], [24, true, true]);
await turn(false);
assert.deepEqual([stored!.after_hours, stored!.hands_free, stored!.story], [null, true, true]);
assert.equal(calls.filter((c) => c.method === "DELETE").length, 0);
assert.equal(held, true);
assert.equal(said(), word("reminders_is_off"));

// denied at the tap
permission = "default";
answer = "denied";
held = false;
stored = null;
await open();
await turn(true);
assert.equal(said(), word("reminders_denied"));
assert.equal(one(".reminders-controls").hidden, true);
assert.equal(puts().length, 0);
// and denied already
await open();
assert.equal(said(), word("reminders_denied"));

// a browser that can't
await open({ push: false });
assert.equal(said(), word("reminders_none"));
assert.equal(one(".reminders-controls").hidden, true);

// closed, the sheet is off the page
one(".quiet-button").click();
assert.equal(fakeDocument.body.querySelectorAll("dialog.settings-sheet").length, 0, "the closed sheet is left on the page");

// the sound's one switch is here (SC65), kept over a reload, and nowhere else on the page
{
  const kept = new Map<string, string>();
  Object.assign(globalThis, { localStorage: { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => { kept.set(k, v); }, removeItem: (k: string) => { kept.delete(k); } } });
  const settings = async (): Promise<FakeEl> => {
    const p = await page(["quiet"]);
    assert.equal(p.root.querySelectorAll(".sound-button").length + fakeDocument.body.querySelectorAll(".sound-button").length, 0, "no button on the page");
    p.root.querySelector('.foot-link[data-part="settings"]')!.click();
    return fakeDocument.body.querySelector(".settings-sheet .settings-sound")!;
  };
  const box = await settings();
  assert.equal(Reflect.get(box, "checked"), true, "on by default");
  assert.equal(box.parentNode!.textContent, word("sound_on"));
  Object.assign(box, { checked: false });
  box.dispatchEvent(new FakeEvent("change"));
  assert.equal(kept.get("ashfall.sound"), "0");
  assert.equal(Reflect.get(await settings(), "checked"), false, "and after a reload");
}
