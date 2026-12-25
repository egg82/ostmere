// The editor's rows, keys, stores past the rows, goal line, kept draft and focus (SC39, SC40).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { fakeDocument } from "../../../fake-dom";
import { changed, page, wait, type Page } from "../../page";
import { add, adding, all, button, fromMore, idle, names, newMix, nudge, one, open, openAt, press, rows, shareIn, shares, undo } from "./helpers";

const trying: Wire["PreviewRequest"]["trying"][] = [];
let moved = false;
/** Two stores that no card makes, and a goal that lands sooner once something is tried. */
const up = (): Promise<Page> => page(["mixes/small", "mixes/small_after"], (server) => {
  const opened = server.open.bind(server), preview = server.preview.bind(server);
  server.open = async () => changed(await opened(), (v) => {
    const like = v.stores.find((s) => s.now)!;
    const extra = ["fall", "rise"].map((id) => ({ ...like, store: id, name: id, fills_at: null, empties_at: null, now: { ...like.now!, rate: 0 } }));
    return { ...v, stores: [...v.stores, ...extra], landings: [{ card: "goal", name: "Goal", lands_at: v.at + 10800, short_of: { id: "rise", name: "rise" } }] };
  });
  server.preview = async (request) => {
    trying.push(request.trying);
    const got = await preview(request) as Wire["Preview"];
    const after = (store: string, rate: number): Wire["StoreAfter"] => ({ store, rate: moved ? rate : 0, fills_at: null, empties_at: null, untimed: null });
    return { ...got, stores_after: [...got.stores_after, after("fall", -2), after("rise", 3)], landings: [{ card: "goal", name: "Goal", lands_at: got.until_at + (moved ? 7200 : 10800), short_of: { id: "rise", name: "rise" } }] };
  };
});
const openRows = (p: Page): number => rows(p).filter((r) => r.classList.contains("open")).length;
const field = (p: Page, i: number): string => shareIn(rows(p)[i]!);

let p = await up();
press(all(p, ".th-edit")[0]!);
await wait(400);

// one row is open at a time
assert.equal(openRows(p), 1);
const other = openAt(p) === 0 ? 1 : 0;
open(p, other);
assert.deepEqual([openRows(p), openAt(p)], [1, other]);

// 33 is a third, and its own key is the one marked
const third = open(p, 0).querySelectorAll(".mt-keys button").find((b) => b.textContent === "33")!;
press(third);
await wait(600);
const sentShares = (): number[] => trying.at(-1)!.flatMap((a) => (a.kind === "save_mix" ? a.parts.map((part) => part.share) : []));
assert.equal(sentShares()[0], 3333, `${field(p, 0)}: ${sentShares().join()}`);
assert.equal(third.getAttribute("aria-pressed"), "true");

// what goes past the rows: the goal's line, a store that falls, and the others behind one button
moved = true;
nudge(p, 0, "more");
await wait(600);
assert.equal(one(p, ".mt-goal").hidden, false, "its time moved");
const plain = (): string[] => all(p, "li.mt.plain").filter((n) => !n.classList.contains("idle")).map((n) => n.querySelector(".mt-tap")!).map((n) => n.textContent);
assert.ok(plain().some((t) => t.startsWith("fall")), "a falling store has a line unasked");
assert.ok(!plain().some((t) => t.startsWith("rise")));
const behind = Number(/^Stores \((\d+)\)$/.exec(one(p, ".mt-stores").textContent)![1]), unasked = plain().length;
press(one(p, ".mt-stores"));
assert.equal(plain().length, unasked + behind);
assert.ok(plain().some((t) => t.startsWith("rise")));
// the store that limits the goal brings out what makes it, and a second press puts it away (SC40)
press(one(p, ".mt-short"));
assert.equal(one(p, ".mt-short").getAttribute("aria-expanded"), "true");
press(one(p, ".mt-short"));
assert.equal(one(p, ".mt-short").getAttribute("aria-expanded"), "false");

// Out leaves its share idle, and more comes from idle time first
const before = shares(p);
press(open(p, 0).querySelectorAll(".mt-keys button")[0]!);
assert.deepEqual(shares(p).slice(1), before.slice(1), "no other job takes it");
assert.notEqual(idle(p), null);
nudge(p, 1, "more");
assert.deepEqual(shares(p).filter((_, i) => i !== 1), ["0%", ...before.slice(2)]);

// left unsaved it is kept, and undo still steps back
const left = shares(p);
press(button(p, "\u2039"));
press(all(p, ".th-edit")[0]!);
assert.deepEqual(shares(p), left);
undo(p);
assert.notDeepEqual(shares(p), left);

// Save as new leaves the focus on More, where it was asked from
fromMore(p, "Save as new");
await wait(40);
assert.equal(fakeDocument.activeElement, one(p, ".mt-more-open"));

// a mix that isn't on is forecast as if it were, and the tiles stay out after a job is added
newMix(p);
add(p);
await wait(600);
assert.ok(trying.at(-1)!.some((a) => a.kind === "run_mix"));
assert.ok(adding(p));
assert.equal(names(p).length, 1);
