// The page's choices on this device (src/prefs/): only what was picked, only values it knows, and storage that refuses.
import assert from "node:assert/strict";
import { browserSoundSwitch } from "../../src/audio/mute";
import { choose, chosen } from "../../src/prefs/choices";
import { keptOn } from "../../src/prefs/kept";

const held = new Map<string, string>();
const storage = { getItem: (k: string) => held.get(k) ?? null, setItem: (k: string, v: string) => { held.set(k, v); }, removeItem: (k: string) => { held.delete(k); } } as Storage;
const kept = keptOn(() => storage);

assert.deepEqual(chosen(kept), {}, "nothing picked, nothing chosen");
choose("size", 1.4, kept);
choose("journal", "plain", kept);
assert.deepEqual(chosen(kept), { size: 1.4, journal: "plain" });
assert.deepEqual(JSON.parse(held.get("ashfall.prefs")!), { size: 1.4, journal: "plain" }, "more than the picks is kept");

held.set("ashfall.prefs", JSON.stringify({ size: 2, journal: "hand", motion: "sideways", other: 1 }));
assert.deepEqual(chosen(kept), { journal: "hand" }, "a value it doesn't know counts as chosen");
for (const junk of ["{", "null", "7"]) {
  held.set("ashfall.prefs", junk);
  assert.deepEqual(chosen(kept), {}, junk);
}

const refusing = keptOn(() => { throw new Error("blocked"); });
assert.deepEqual(chosen(refusing), {});
choose("motion", "off", refusing);
assert.deepEqual(chosen(refusing), { motion: "off" }, "a choice storage refuses is lost before the page closes");

const full = keptOn(() => ({ ...storage, getItem: () => null, setItem: () => { throw new Error("full"); } }));
choose("size", 1.2, full);
assert.deepEqual(chosen(full), { size: 1.2 }, "a choice that can be read but not written is lost");

// the mute: its key and its meaning as before
held.clear();
const sound = browserSoundSwitch(() => storage);
assert.equal(sound.get(), true);
sound.set(false);
assert.equal(held.get("ashfall.sound"), "0");
sound.set(true);
assert.equal(held.has("ashfall.sound"), false);
const mute = browserSoundSwitch(() => { throw new Error("blocked"); });
mute.set(false);
assert.equal(mute.get(), false, "a mute storage refuses is lost");
