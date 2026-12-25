// The note about reminders (SC79): it stands by the settings button, the account's flag is set as it is shown, and it stays up on this
// page after the server has stopped sending it. It goes when the button is used.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload, pressed, set, upNote, wait } from "../page";

const quiet = payload<Wire["Shown"]>("quiet");
const note: Wire["Note"] = { line: "n-remind", text: "A made-up note.", beside: { to: "part", id: "settings" }, links: [] };
const sent: string[] = [];
globalThis.fetch = ((url: string, init?: { method?: string; body?: string }) => {
  if (url === "/api/me/presentation") sent.push(init!.body!);
  return Promise.reject(new TypeError("made up"));
}) as typeof fetch;

let held = false;
const p = await page(["quiet"], (s) => {
  const open = s.open.bind(s);
  s.open = async () => changed(held ? quiet : await open(), (v) => ({ ...v, notes: held ? [] : [note] }));
});
set(p, '.foot-link[data-part="settings"]');
await pressed();
assert.equal(upNote(), "n-remind");
assert.deepEqual(sent.map((b) => (JSON.parse(b) as { reminder_mentioned: boolean }).reminder_mentioned), [true]);

// the next view has it no more: it is still up, and the flag isn't written again
held = true;
await p.actions.open();
await wait(80);
await pressed();
assert.equal(upNote(), "n-remind", "the note went when the server stopped sending it");
assert.equal(sent.length, 1);

// the button is its thing: using it dismisses the note
p.root.querySelector('.foot-link[data-part="settings"]')!.click();
await wait(80);
assert.deepEqual(p.server.looked.filter((id) => id === "n-remind"), ["n-remind"]);
