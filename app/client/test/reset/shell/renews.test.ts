// The page renews itself after a release, by today's self-update, and never while a reload would cut something.
import assert from "node:assert/strict";
import { fixtureAccount } from "../../../fixtures/reset-account";
import { fixtureArt } from "../../../fixtures/reset-art";
import type { AccountServer } from "../../../src/reset/foot/device/account";
import { fixtureServer, type FixtureServer } from "../../../fixtures/reset-server";
import type { Wire } from "../../../src/api/reset";
import { POLL_MS, QUIET_MS } from "../../../src/app/selfupdate";
import { Actions } from "../../../src/reset/shell/actions";
import { Held } from "../../../src/reset/shell/held";
import { renewing } from "../../../src/reset/renew";
import { Shell } from "../../../src/reset/shell/shell";
import { FakeEvent, fakeDocument, install, type FakeEl } from "../../fake-dom";
import { page, payload, wait } from "../page";

await page(["quiet"]);   // the stand-in browser's globals, once; open() below keeps its storage from page to page

let served: string | null = "one", reloads = 0, clock = 1_000_000, check: () => void = () => undefined;
let servable = (): Promise<void> => Promise.resolve();
const input: (() => void)[] = [];
Date.now = () => clock;
Object.assign(globalThis, {
  setInterval: (f: () => void) => { check = f; return 0; },
  addEventListener: (_type: string, f: () => void) => { input.push(f); },
  requestAnimationFrame: (f: () => void) => { f(); return 0; },
  location: { href: "/new", reload: () => { reloads += 1; } },
  fetch: async (url: string) => {
    if (url !== "/page-config.json") { await servable(); return { ok: true }; }
    return served === null ? { ok: false } : { ok: true, json: async () => ({ version: served }) };
  },
});

interface Up { root: FakeEl; server: FixtureServer; account: AccountServer; actions: Actions; click(selector: string): void }

/** A page booted on build "one", put together as index.ts puts it. */
async function open(names: string[], change: (server: FixtureServer) => void = () => undefined, own: AccountServer = fixtureAccount()): Promise<Up> {
  served = "one";
  reloads = 0;
  servable = () => Promise.resolve();
  sessionStorage.removeItem("ashfall.update.tries");
  sessionStorage.removeItem("ashfall.update.back");
  while (history.state && (history.state as { ostmere?: number }).ostmere) { history.back(); await wait(); }
  fakeDocument.body.replaceChildren();
  const made = document.createElement("div");
  document.body.append(made);
  const root = fakeDocument.body.children[0]!;
  const server = fixtureServer(names.map((n) => payload(n)), payload<Wire["Shown"]>("quiet"));
  change(server);
  const renewal = renewing(server, own);
  const held = new Held();
  const actions = new Actions(renewal.server, held);
  renewal.watch(new Shell(made, held, actions, fixtureArt, renewal.server.feedback, renewal.account));
  await actions.open();
  await wait(80);
  return { root, server, account: renewal.account, actions, click: (s) => { const n = root.querySelector(s); assert.ok(n, `nothing is ${s}`); n.click(); } };
}

/** A release, and a quiet moment long after it. */
async function released(): Promise<void> {
  served = "two";
  clock += POLL_MS + 1;
  check();
  await wait(5);
  check();
  await wait(5);
}

/** Held while `cut` is so, and renewed once it isn't. */
async function holds(what: string, finish: () => void | Promise<void>): Promise<void> {
  await released();
  assert.equal(reloads, 0, `reloaded over ${what}`);
  await finish();
  await wait(5);
  clock += QUIET_MS;
  check();
  await wait(5);
  assert.equal(reloads, 1, `no reload once ${what} was done with`);
}

// the same build is left alone; a new one reloads a page at rest, once
let p = await open(["quiet"]);
clock += POLL_MS + 1;
check();
await wait(5);
assert.equal(reloads, 0);
await released();
await released();
assert.equal(reloads, 1);

// a page that couldn't ask at its start still learns its build, and renews at the release after
p = await open(["quiet"], () => { served = null; });
served = "one";
clock += POLL_MS + 1;
check();
await wait(5);
await released();
assert.equal(reloads, 1, "a page that missed its first answer never renews");

// a scene being read, and the end screen
for (const name of ["scene_day", "edge_end"]) {
  p = await open([name]);
  await holds(name, async () => {   // read to the end and gone past
    for (let n = 0; n < 60 && p.root.querySelector(".scene-screen, .end-screen"); n += 1) {
      p.root.querySelector(".scene-screen .main-button, .end-screen .main-button")?.click();
      await wait(90);
    }
    assert.equal(p.root.querySelector(".scene-screen, .end-screen"), null);
  });
}

// something the player opened: a day's mix, with its draft; a question, with an answer picked and not sent
p = await open(["mixes/small", "mixes/small_after"]);
p.click(".to-day");
p.click(".mix-tile");
p.click(".dock-nudge");
await holds("a mix being edited", () => { p.click(".mix-page .quiet-button"); });
assert.equal(p.root.querySelector(".mix-page"), null);

p = await open(["questions"]);
p.click(".question-row");
p.click('[data-answer="a7"]');
assert.equal(p.server.asked.length, 0);
await holds("an answer not yet sent", async () => { history.back(); await wait(5); });

// a dialog
p = await open(["quiet"]);
const dialog = document.createElement("dialog");
dialog.setAttribute("open", "");
document.body.append(dialog);
await holds("a dialog", () => { dialog.remove(); });

// a finger down, however long it stays
p = await open(["quiet"]);
fakeDocument.fire(new FakeEvent("pointerdown", { target: fakeDocument.body }), true);
await holds("a finger down", () => { fakeDocument.fire(new FakeEvent("pointerup"), true); });

// an action on its way, and one waiting its turn behind a look at the server
for (const behind of [false, true]) {
  let answer = (): void => undefined;
  p = await open(["quiet"]);
  const { server, actions } = p;
  const slow = behind ? "open" : "act";
  const real = server[slow] as (r?: unknown) => Promise<unknown>;
  Object.assign(server, { [slow]: (r: unknown) => new Promise((done) => { answer = () => { void real(r).then(done); }; }) });
  if (behind) void actions.open();
  void actions.act({ kind: "run_mix", owner: "player", mix: "m1" });
  await wait(5);
  await holds(behind ? "an action waiting its turn" : "an action on its way", async () => { answer(); await wait(5); });
}

// words on their way to the maker, with the sheet they were typed in closed again
{
  let answer = (): void => undefined;
  p = await open(["quiet"], (s) => { s.feedback = () => new Promise((done) => { answer = done; }); });
  p.click(".foot-link");
  const sheet = fakeDocument.body.querySelectorAll("dialog").find((d) => !d.classList.contains("card-sheet"))!;
  const field = sheet.querySelector("textarea")!;
  field.value = "On its way";
  field.dispatchEvent(new FakeEvent("input"));
  sheet.querySelector(".main-button")!.click();
  sheet.querySelector(".quiet-button")!.click();
  assert.equal(sheet.open, false);
  await holds("words being sent", () => { answer(); });
}

// each ask about the account on its way, with "Another device" closed again
for (const slow of ["me", "makeCode", "makeWords", "devices", "removeDevice"] as const) {
  let answer = (): void => undefined;
  const own = fixtureAccount();
  const real = own[slow] as (r?: unknown) => Promise<unknown>;
  Object.assign(own, { [slow]: (r: unknown) => new Promise((done) => { answer = () => { void real(r).then(done); }; }) });
  p = await open(["quiet"], undefined, own);
  p.root.querySelectorAll(".foot-link")[1]!.click();
  const sheet = fakeDocument.body.querySelectorAll("dialog").find((d) => !d.classList.contains("card-sheet"))!;
  await wait(5);
  if (slow === "makeWords") sheet.querySelector(".device-words button")!.click();
  if (slow === "removeDevice") {
    sheet.querySelectorAll(".device-row button")[1]!.click();   // another browser: removing this one starts the page again itself
    sheet.querySelector(".device-row .main-button")!.click();
  }
  sheet.close();
  await holds(`${slow} on its way`, () => { answer(); });
}

// something begun while the server was being asked whether it can serve the page
p = await open(["quiet"]);
let there = (): void => undefined;
servable = () => new Promise((done) => { there = done; });
await released();
fakeDocument.fire(new FakeEvent("pointerdown", { target: fakeDocument.body }), true);
there();
await wait(5);
assert.equal(reloads, 0, "reloaded under a finger put down while the page was being checked");
fakeDocument.fire(new FakeEvent("pointerup"), true);
servable = () => Promise.resolve();
clock += QUIET_MS;
check();
await wait(5);
assert.equal(reloads, 1);

// after the reload the player is on the tab they were on
p = await open(["map/all"]);
p.click('.tab[data-tab="map"]');
await released();
assert.equal(reloads, 1);
p = await open(["map/all"]);
assert.equal(p.root.querySelector('.tab[aria-current="page"]')?.dataset["tab"], "map");
