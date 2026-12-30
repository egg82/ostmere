// A change to a setting is reported once it is let go, as its id and its new value, with the piece that was playing (SC79).
import assert from "node:assert/strict";
import { notePiece } from "../../../src/telemetry";
import { fakeDocument, FakeEvent, type FakeEl } from "../../fake-dom";
import { openMore, page } from "../page";
import { device, MIN, SEC, tunes } from "../sound/device";

const held = new Map<string, string>();
const p = await page(["quiet"]);
Object.assign(globalThis, { localStorage: { getItem: (k: string) => held.get(k) ?? null, setItem: (k: string, v: string) => { held.set(k, v); }, removeItem: (k: string) => { held.delete(k); } } });
const events: [string, unknown][] = [];
p.root.querySelector('.tab[data-tab="book"]')!.click();   // the settings are there, and turning to it is reported itself
Object.assign(window, { umami: { track: (name: string, data: unknown) => { events.push([name, data]); } } });
const told = (): unknown[] => events.splice(0).map(([name, data]) => { assert.equal(name, "setting"); return data; });

openMore(p.root, "reading");
const sheet = (): FakeEl => fakeDocument.body.querySelector(".sm-sheet")!;
const units = (line: string): FakeEl[] => sheet().querySelectorAll(`.sm-${line} .sm-unit`);

// what is already picked, chosen or by default, reports nothing
units("size")[0]!.click();
units("journal")[0]!.click();
units("motion")[0]!.click();
assert.deepEqual(told(), []);
units("size")[2]!.click();
units("journal")[1]!.click();
units("motion")[1]!.click();
units("size")[2]!.click();
assert.deepEqual(told(), [{ setting: "size", value: 1.4, piece: null }, { setting: "journal", value: "plain", piece: null }, { setting: "motion", value: "off", piece: null }]);

// a level: once, as it is let go, and not where it is let go where it was
sheet().querySelector(".sm-soundrow .sm-sname")!.click();
const input = (i: number) => sheet().querySelectorAll(".sm-levels input")[i] as FakeEl & { value: string };
const drag = (i: number, ...to: number[]): void => {
  for (const level of to) { input(i).value = String(level); input(i).dispatchEvent(new FakeEvent("input")); }
  assert.deepEqual(told(), [], "reported as it moved");
  input(i).dispatchEvent(new FakeEvent("change"));
};
notePiece("one");
drag(0, 80, 60, 40);
assert.deepEqual(told(), [{ setting: "music", value: 40, piece: "one" }]);
drag(1, 50, 100);
assert.deepEqual(told(), []);
drag(1, 0);
assert.deepEqual(told(), [{ setting: "ambience", value: 0, piece: "one" }]);
drag(2, 70);
assert.deepEqual(told(), [{ setting: "buttons", value: 70, piece: "one" }]);

units("plays")[1]!.click();
assert.deepEqual(told(), []);
units("plays")[2]!.click();
assert.deepEqual(told(), [{ setting: "plays", value: "often", piece: "one" }]);

// the mute too
const two = (): FakeEl[] => sheet().querySelectorAll(".sm-soundrow > .sm-two > .sm-unit");
two()[0]!.click();
assert.deepEqual(told(), []);
two()[1]!.click();
two()[1]!.click();
two()[0]!.click();
assert.deepEqual(told(), [{ setting: "sound", value: "off", piece: "one" }, { setting: "sound", value: "on", piece: "one" }]);

// the piece is the one that is playing, and none once it ends
{
  notePiece(null);
  const d = device({ draws: [0, 0] });
  const sounding = await d.visit([tunes]);
  await sounding.pass(8 * MIN + SEC);
  two()[1]!.click();
  assert.deepEqual(told(), [{ setting: "sound", value: "off", piece: "one" }]);
  await sounding.pass(3 * MIN);
  two()[0]!.click();
  assert.deepEqual(told(), [{ setting: "sound", value: "on", piece: null }]);
}
