// A copy of the game with no reminders (its page-config.json names none): the Notifications row of "More" is still and says so from
// the moment More opens, and never opens and shuts (SC79). Its own file: the page's config is asked for once.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { wordIn, type WordId } from "../../../src/reset/shell/words";
import { fakeDocument, type FakeEl } from "../../fake-dom";
import { openMore, page, payload, wait } from "../page";

const { view } = payload<Wire["Shown"]>("quiet");
const word = (id: WordId): string => wordIn(view, id);
const asked: string[] = [];
/** The config is held back until the test lets it go. */
let letGo = (): void => undefined;
const held = new Promise<void>((done) => { letGo = done; });
globalThis.fetch = ((url: string) => {
  asked.push(url);
  return held.then(() => new Response("{}", { status: 200 }));
}) as typeof fetch;
let permissionRead = 0;
const Notification = { get permission() { permissionRead += 1; return "default"; } };
Object.assign(globalThis, { Notification });

const one = (sel: string): FakeEl => {
  const found = fakeDocument.body.querySelector(`.sm-sheet ${sel}`);
  assert.ok(found, `the sheet has no ${sel}`);
  return found;
};
const still = (): void => {
  assert.equal(one(".sm-notify-row > .sm-head").disabled, true, "the row can be pressed");
  assert.equal(one(".sm-notify-row > .sm-body").hidden, true, "the row is open");
};

// before the config has answered the row can't be pressed, so it can't open and then shut
let p = await page(["quiet"]);
openMore(p.root);
still();
letGo();
await wait(20);
still();
assert.equal(one(".sm-notify-row > .sm-head > .sm-state").textContent, word("not_here"));

// known before More is opened: it says so at once, with nothing waited for
p = await page(["quiet"]);
await wait(5);
openMore(p.root);
still();
assert.equal(one(".sm-notify-row > .sm-head > .sm-state").textContent, word("not_here"));

// and on a wide page the row is still when the settings are first opened
p = await page(["quiet"], () => { Object.assign(window, { matchMedia: () => ({ matches: true, addEventListener: () => undefined }) }); });
await wait(5);
p.root.querySelector(".foot > .sm-cell")!.click();
assert.equal(one(".sm-notify-row > .sm-head").disabled, true);
assert.equal(one(".sm-notify-row > .sm-head > .sm-state").textContent, word("not_here"));

assert.deepEqual(asked.filter((url) => url !== "/page-config.json"), [], "the server is asked about a setting that can't be had");
