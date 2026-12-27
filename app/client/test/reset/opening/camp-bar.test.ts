// The camp's level on the head: the level and what the next brings in the view's own words, the bar from the store's motion,
// and held, full and marked with `held_says` said instead.
import assert from "node:assert/strict";
import { CampBar } from "../../../src/reset/head/camp";
import { turned } from "../../../src/reset/head/rates";
import type { View } from "../../../src/reset/shell/screen";
import { install } from "../../fake-dom";

install();
const camp = { title: "Burrow level 1", now: { since: 0, value: 10, rate: 1, limit: null }, level_from: 10, level_to: 30, next: "next", held_at: null, held_says: null };
const bar = new CampBar(), root = bar.node;
const one = (s: string): HTMLElement => { const n = root.querySelector<HTMLElement>(s); assert.ok(n, s); return n; };
const draw = (c: object | null, now: number, whole = true): void => { bar.draw({ camp: c } as View, whole, now); };

draw(null, 0);
assert.ok(root.hidden);
draw(camp, 5);
assert.ok(!root.hidden);
assert.deepEqual([one(".camp-title").textContent, one(".camp-said").textContent, one(".camp-fill").style.transform], ["Burrow level 1", "next", "scaleX(0.25)"]);
draw(camp, 90);
assert.equal(one(".camp-fill").style.transform, "scaleX(1)");
const held = { ...camp, now: { since: 0, value: 10, rate: 1, limit: 29 }, held_at: 29, held_says: "waits" };
draw(held, 18);
assert.deepEqual([one(".camp-said").textContent, one(".camp-track").classList.contains("camp-held")], ["next", false]);
draw(held, 90);
assert.deepEqual([one(".camp-said").textContent, one(".camp-track").classList.contains("camp-held"), one(".camp-fill").style.transform], ["waits", true, "scaleX(1)"]);
draw(camp, 0, false);
assert.ok(root.hidden);

// a level reached bursts once: not on the first draw, nor as the clock goes on, and one reached during a scene when the bar is back
const bursts = (c: object | null, whole = true): boolean => { root.classList.remove("burst"); draw(c, 0, whole); return root.classList.contains("burst"); };
const next = { ...camp, level_from: 30, level_to: 50 };
const fresh = new CampBar();
fresh.draw({ camp: camp as object } as View, true, 0);
assert.ok(!fresh.node.classList.contains("burst"));
fresh.draw({ camp: next as object } as View, true, 0);
assert.ok(fresh.node.classList.contains("burst"));
assert.ok(!bursts(camp));
assert.ok(!bursts(next, false));
assert.ok(bursts(next));
assert.ok(!bursts(next));
assert.ok(!bursts(null));
assert.ok(bursts(camp));

// the clock brings the store to its level: what the game says of it now is asked for, once it is there and never while it is held short
const seen = (c: object, now: number): boolean => turned({ at: 5, stores: [] as object[], skills: [] as object[], felt: [] as object[], camp: c, coming: null } as View, now);
assert.deepEqual([seen(camp, 19), seen(camp, 20), seen(held, 90), seen({ ...camp, level_to: null }, 90), seen({ ...camp, level_to: 12 }, 90)], [false, true, false, false, false]);
