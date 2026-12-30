// Sound's row of the settings (SC65, SC62, SC79): its name opens the levels and how often music comes, On and Off mute. A
// level is a native range input that works as it moves, and each choice is kept on this device only once it is made.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { chosen } from "../../../src/prefs/choices";
import { wordIn, type WordId } from "../../../src/reset/shell/words";
import { fakeDocument, FakeEvent, type FakeEl } from "../../fake-dom";
import { openMore, page, payload } from "../page";

const { view } = payload<Wire["Shown"]>("quiet");
const word = (id: WordId, blanks?: Record<string, string>): string => wordIn(view, id, blanks);
const sheet = (): FakeEl => fakeDocument.body.querySelector(".sm-sheet")!;

const held = new Map<string, string>();
const p = await page(["quiet"]);
Object.assign(globalThis, { localStorage: { getItem: (k: string) => held.get(k) ?? null, setItem: (k: string, v: string) => { held.set(k, v); }, removeItem: (k: string) => { held.delete(k); } } });
openMore(p.root);

const row = (): FakeEl => sheet().querySelector(".sm-soundrow")!;
const name = (): FakeEl => row().querySelector(".sm-sname")!;
const body = (): FakeEl => row().querySelector(".sm-levels")!;
const two = (): FakeEl[] => row().querySelectorAll(":scope > .sm-two > .sm-unit");
const inputs = (): (FakeEl & { value: string })[] => body().querySelectorAll("input") as (FakeEl & { value: string })[];
const said = (): string[] => body().querySelectorAll(".sm-much").map((n) => n.textContent);
const often = (): FakeEl[] => body().querySelectorAll(".sm-plays .sm-unit");
const pressed = (): string[] => often().filter((b) => b.getAttribute("aria-pressed") === "true").map((b) => b.textContent);
const drag = (i: number, to: number): void => { inputs()[i]!.value = String(to); inputs()[i]!.dispatchEvent(new FakeEvent("input")); };

assert.equal(name().textContent, word("sound"));
assert.equal(name().getAttribute("aria-expanded"), "false");
assert.equal(body().hidden, true);
assert.equal(two().length, 2, "On and Off beside the name, while it is shut");

name().click();
assert.equal(name().getAttribute("aria-expanded"), "true");
assert.equal(body().hidden, false);
assert.deepEqual(body().querySelectorAll(".sm-lab").map((n) => n.textContent), [word("level_music"), word("level_ambience"), word("level_buttons"), word("music_plays")]);
assert.deepEqual((inputs() as unknown[]).map((i) => { const { type, min, max, step } = i as Record<string, string>; return [type, min, max, step]; }), [["range", "0", "100", "5"], ["range", "0", "100", "5"], ["range", "0", "100", "5"]]);
assert.deepEqual(inputs().map((i) => i.value), ["100", "100", "100"]);
assert.deepEqual(said(), [word("level_now", { n: "100" }), word("level_now", { n: "100" }), word("level_now", { n: "100" })]);
assert.deepEqual(often().map((b) => b.textContent), [word("music_seldom"), word("music_sometimes"), word("music_often")]);
assert.deepEqual(pressed(), [word("music_sometimes")]);
assert.deepEqual(chosen(), {}, "a look at the row chose something");

drag(0, 60);
assert.deepEqual(chosen(), { music: 60 });
assert.equal(said()[0], word("level_now", { n: "60" }));
assert.equal(inputs()[0]!.getAttribute("aria-valuetext"), word("level_now", { n: "60" }));
drag(1, 0);
assert.deepEqual(chosen(), { music: 60, ambience: 0 });
assert.equal(said()[1], word("turn_off"));
assert.equal(inputs()[1]!.getAttribute("aria-valuetext"), word("turn_off"));
often()[2]!.click();
assert.equal(chosen().plays, "often");
assert.deepEqual(pressed(), [word("music_often")]);

// muted: the levels stay where they are
two()[1]!.click();
assert.ok(row().classList.contains("off"));
assert.deepEqual(inputs().map((i) => i.value), ["60", "0", "100"]);
two()[0]!.click();
assert.ok(!row().classList.contains("off"));

// one row open at a time, and shut when the settings open
openMore(p.root, "reading");
assert.equal(body().hidden, true);
name().click();
assert.equal(sheet().querySelector(".sm-reading-row > .sm-head")!.getAttribute("aria-expanded"), "false");
assert.equal(body().hidden, false);
name().click();
assert.equal(body().hidden, true);
