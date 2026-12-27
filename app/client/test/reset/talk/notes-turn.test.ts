// Only a note that could come now, or that waits for room in sight, holds the next one back (925). One whose place is scrolled out of
// sight lets the others go first, keeps its turn, and hasn't waited a visit through for it.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { noteBox, page, payload, pressed, set, upNote, type Page } from "../page";
import type { FakeEl } from "../../fake-dom";

const quiet = payload<Wire["Shown"]>("quiet");
const card = quiet.view.cards[0]!.card;
const CARD = `[data-card="${card}"]`;
const note = (line: string, to: "card" | "part", id: string): Wire["Note"] => ({ line, text: `About ${line}.`, beside: { to, id }, links: [], leads: null });
const kept = new Map<string, string>();
const storage = { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => { kept.set(k, v); }, removeItem: (k: string) => { kept.delete(k); } };
let clock = 0;

const view: Wire["View"] = { ...quiet.view, questions: [], notes: [note("a", "card", card), note("b", "part", "mix")], opened: { open_parts: ["mix", "book"], open_skills: [] } };
const p: Page = await page(["quiet"], (s) => {
  Object.assign(window, { localStorage: storage, innerHeight: 740 });
  s.open = () => Promise.resolve({ ...quiet, view });
}, () => (clock += 10_000));
const [b, a] = [".th", CARD];
let roomless = true;
Object.defineProperty(noteBox(), "offsetHeight", { configurable: true, get: () => (roomless && noteBox().textContent.includes("About a.") ? 800 : 60) });
const none = (sel: string): void => { for (const n of p.root.querySelectorAll(sel)) (n as FakeEl).rect = { left: 0, top: 0, width: 0, height: 0, right: 0, bottom: 0 }; };

// in sight with no room: the next waits behind it
set(p, b, 10, 300);
set(p, a, 0, 100, 360, 2000);
await pressed();
assert.equal(upNote(), null, "the next one passed one that waits for room in sight");

// scrolled above the screen, with no room at the edge either: the next goes first
set(p, a, 10, -900);
set(p, ".strip", 0, 0, 360, 300);
await pressed();
assert.equal(upNote(), "b", "one out of sight holds the next back");

// in sight again: its turn, though the other one is up
set(p, a, 0, 320, 360, 2000);
await pressed();
assert.equal(upNote(), null, "it has lost its turn");
roomless = false;
set(p, a, 10, 500, 100, 40);
await pressed();
assert.equal(upNote(), "a");

// one that was never in sight and found no room hasn't waited for it
noteBox().querySelector(".cross")!.click();
view.notes.splice(0, 2, note("c", "card", card));
roomless = true;
Object.defineProperty(noteBox(), "offsetHeight", { configurable: true, get: () => 800 });
set(p, a, 10, -900);
set(p, ".strip", 0, 0, 360, 732);
await pressed();
assert.equal(upNote(), null);
assert.ok(!(kept.get("ostmere.waited") ?? "").includes('"c"'), "counted as waiting at a place nobody scrolled to");
