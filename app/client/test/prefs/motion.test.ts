// Motion (SC68): one attribute on the root says it, the device's setting until the player picks, also when that
// setting changes while the page is open.
import assert from "node:assert/strict";
import { choose } from "../../src/prefs/choices";
import { follow } from "../../src/prefs/page";
import { reducedMotion } from "../../src/ui/dom";

const held = new Map<string, string>(), device = { still: true }, hears: (() => void)[] = [];
const root = { dataset: {} as Record<string, string | undefined>, style: { setProperty: () => undefined } };
Object.assign(globalThis, {
  localStorage: { getItem: (k: string) => held.get(k) ?? null, setItem: (k: string, v: string) => { held.set(k, v); }, removeItem: (k: string) => { held.delete(k); } },
  document: { documentElement: root },
  window: { matchMedia: () => ({ get matches() { return device.still; }, addEventListener: (_: string, fn: () => void) => { hears.push(fn); } }) },
});
const turns = (still: boolean): void => { device.still = still; for (const fn of hears) fn(); };

follow();
assert.equal(root.dataset["motion"], "off", "the device asks for less, and nothing is picked");
assert.equal(reducedMotion(), true);
turns(false);
assert.equal(root.dataset["motion"], "on", "the device's setting changed while the page was open");
assert.equal(reducedMotion(), false);

choose("motion", "off");
follow();
assert.equal(root.dataset["motion"], "off", "the pick decides");
turns(true);
turns(false);
assert.equal(root.dataset["motion"], "off", "the device's change undid a pick");

choose("motion", "on");
follow();
turns(true);
assert.equal(root.dataset["motion"], "on");
assert.equal(reducedMotion(), false, "the code still asks the device");
delete root.dataset["motion"];   // the stand-ins stay for the files after this one
