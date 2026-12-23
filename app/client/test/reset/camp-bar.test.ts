// The camp's level on the head: the level and what the next brings in the view's own words, the bar from the store's motion,
// and held, full and marked with `held_says` said instead.
import assert from "node:assert/strict";
import { CampBar } from "../../src/reset/head/camp";
import type { View } from "../../src/reset/shell/screen";
import { install, type FakeEl } from "../fake-dom";

install();
const camp = { title: "Burrow level 1", now: { since: 0, value: 10, rate: 1, limit: null }, level_from: 10, level_to: 30, next: "next", held_at: null, held_says: null };
const bar = new CampBar(), root = bar.node as unknown as FakeEl;
const one = (s: string): FakeEl => { const n = root.querySelector(s); assert.ok(n, s); return n; };
const draw = (c: object | null, now: number, whole = true): void => { bar.draw({ camp: c } as View, whole, now); };

draw(null, 0);
assert.ok(root.hidden);
draw(camp, 5);
assert.ok(!root.hidden);
assert.deepEqual([one(".camp-title").textContent, one(".camp-said").textContent, one(".camp-fill").style["transform"]], ["Burrow level 1", "next", "scaleX(0.25)"]);
draw(camp, 90);
assert.equal(one(".camp-fill").style["transform"], "scaleX(1)");
const held = { ...camp, now: { since: 0, value: 10, rate: 1, limit: 29 }, held_at: 29, held_says: "waits" };
draw(held, 18);
assert.deepEqual([one(".camp-said").textContent, one(".camp-track").classList.contains("camp-held")], ["next", false]);
draw(held, 90);
assert.deepEqual([one(".camp-said").textContent, one(".camp-track").classList.contains("camp-held"), one(".camp-fill").style["transform"]], ["waits", true, "scaleX(1)"]);
draw(camp, 0, false);
assert.ok(root.hidden);
