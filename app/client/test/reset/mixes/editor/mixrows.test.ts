// The mix editor's rows as they are used (issue 949, ruling 588): one row a job, a held press, idle time's own row, sharing evenly, what could
// be added, the wide page's borders, and the plan's place.
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { heldWait } from "../../../../src/reset/mixes/shares";
import { FakeEvent, type FakeEl } from "../../../fake-dom";
import { page, payload, wait, type Page } from "../../page";
import { all, button, fromMore, idle, nudge, one, open, openAt, press, rows, shareIn, shares, undo } from "./helpers";

const shown = payload<Wire["Shown"]>("mixes/small");
const [a, b] = shown.view.cards.filter((x) => x.most === 0).map((x) => x.card) as [string, string];
const opened = (...parts: [string, number][]): Promise<Page> => openedWith({}, ...parts);
const openedWith = async (bar: Partial<Wire["DayBar"]>, ...parts: [string, number, boolean?][]): Promise<Page> => {
  const got = structuredClone(shown);
  Object.assign(got.view.bar, bar);
  const mix = got.view.mixes.find((m) => m.mix === got.view.days[0]!.active)!;
  mix.parts = parts.map(([card, share, finished = false]) => ({ kind: "card", card, share, name: got.view.cards.find((c) => c.card === card)!.name, finished }));
  const p = await page(["mixes/small", "mixes/small_after"], (server) => { server.open = () => Promise.resolve(got); });
  press(one(p, ".th-edit"));
  return p;
};

// between two jobs one plus is the whole change: the other gives, and says so; one undo takes it back
let p = await opened([a, 5000], [b, 5000]);
const gave = (row: FakeEl): string => row.querySelector(".mt-r > span > .change > .was")?.textContent ?? "";
assert.deepEqual([shares(p), idle(p)], [["50%", "50%"], null]);
nudge(p, 0, "more");
assert.deepEqual([shares(p), idle(p)], [["55%", "45%"], null]);
assert.equal(gave(rows(p)[1]!), "50", "the one that gave says what it had");
undo(p);
assert.deepEqual([shares(p), gave(rows(p)[1]!)], [["50%", "50%"], ""]);

// a minus gives to idle time, whose row comes last and goes with the last of it
nudge(p, 1, "less");
assert.deepEqual([shares(p), idle(p)], [["50%", "45%"], "5%"]);
assert.ok(one(p, ".mix-rows").children.at(-1)!.querySelector(".mt.idle"), "idle time comes last");
nudge(p, 0, "more");
assert.deepEqual([shares(p), idle(p)], [["55%", "45%"], null]);

// a job whose share nothing can take is empty on the bar, and the idle row and the words have the server's figure, also until an edit's
// forecast comes; a mix that isn't the running one has its own (SC43)
const empties = (p: Page): boolean[] => all(p, ".mix-seg").map((s) => s.className.split(" ").includes("empty"));
p = await openedWith({ idle: 6000, empty: [a] }, [a, 6000], [b, 4000]);
assert.deepEqual([empties(p), idle(p), one(p, ".day-words > .heard-only").textContent], [[true, false], "60%", "idle 60%"]);
assert.equal(all(p, ".mix-grip").length, 2, "its borders can still be dragged");
nudge(p, 1, "less");
assert.deepEqual([empties(p), idle(p)], [[true, false], "60%"]);
p = await openedWith({ idle: 1000, empty: [] }, [a, 5000], [b, 4000]);
assert.deepEqual([empties(p), idle(p)], [[false, false], "10%"]);

// a finished job says its share is idle while nothing in the mix can take it, also until an edit's forecast comes
const marks = (p: Page): string[] => all(p, "li.mt.finished").flatMap((r) => r.querySelectorAll(r.classList.contains("open") ? ".mt-top > .tile-mark" : ".mt-tap .tile-mark")).map((n) => n.textContent);
p = await openedWith({ idle: 6000, empty: [a] }, [a, 6000, true], [b, 4000]);
assert.deepEqual(marks(p), ["Finished. Its share is idle until you give it to another job."]);
nudge(p, 1, "less");
assert.deepEqual(marks(p), ["Finished. Its share is idle until you give it to another job."]);
// on its own row the sentence has a line after the buttons, and what the share was stays beside the name
nudge(p, 0, "less");
assert.equal(one(p, ".mt.open .mt-name").textContent.trim().endsWith("was 60%"), true, one(p, ".mt.open .mt-name").textContent);
assert.equal(all(p, ".mt.open .mt-name .tile-mark").length, 0);
assert.equal(one(p, ".mt.open .mt-top").children.at(-1)!.textContent, "Finished. Its share is idle until you give it to another job.");
p = await openedWith({ idle: 0, empty: [] }, [a, 6000, true], [b, 4000]);
assert.equal(marks(p).length, 1);
assert.ok(!marks(p)[0]!.includes("idle"), marks(p)[0]);

// minus, the percent and plus are one thing on the open row, so none of them goes to a line alone
p = await opened([a, 5000], [b, 5000]);
assert.deepEqual(open(p, 0).querySelector(".mt-set")?.children.map((c) => c.className.split(" ").at(-1)), ["row-less", "row-field", "row-more"]);

// held: it goes on by itself, the click at its end adds nothing, one undo takes all of it back, and it stops at the end of its range
p = await opened([a, 8000], [b, 2000]);
const more = open(p, 0).querySelector(".row-more")!;
more.dispatchEvent(new FakeEvent("pointerdown", { button: 0 }));
await wait(heldWait(0) + heldWait(1) * 1.5);
more.dispatchEvent(new FakeEvent("pointerup"));
more.dispatchEvent(new FakeEvent("click", { detail: 1 }));
assert.deepEqual(shares(p), ["90%", "10%"]);
await wait(heldWait(1) * 2);
assert.deepEqual(shares(p), ["90%", "10%"], "let go, it stops");
undo(p);
assert.deepEqual(shares(p), ["80%", "20%"]);
more.dispatchEvent(new FakeEvent("pointerdown", { button: 0 }));
await wait(heldWait(0) + heldWait(1) * 6);
assert.deepEqual([shares(p), more.getAttribute("aria-disabled")], [["100%", "0%"], "true"]);
more.dispatchEvent(new FakeEvent("pointerup"));

// share evenly takes in the one at nothing, is one step back, and isn't offered when there is nothing for it to do
fromMore(p, "Share evenly");
assert.deepEqual(shares(p), ["50%", "50%"]);
press(one(p, ".mt-more-open"));
assert.equal(button(p, "Share evenly").hidden, true);
press(button(p, "Close"));
undo(p);
assert.deepEqual(shares(p), ["100%", "0%"]);

// the rows stay the very same ones while they change, or a held press would lose its button
assert.equal(rows(p)[0]!.querySelector(".row-more"), more);

// a border on the wide page's bar: a drag is one step back, and one that changes nothing isn't a step
p = await opened([a, 5000], [b, 4000]);
nudge(p, 1, "more");
Object.assign(one(p, ".mix-track"), { rect: { left: 100, right: 500, top: 0, bottom: 24, width: 400, height: 24 } });
const drag = (...to: number[]): void => {
  const grip = all(p, ".mix-grip")[0]!;
  grip.dispatchEvent(new FakeEvent("pointerdown", { button: 0, clientX: 300 }));
  for (const clientX of to) grip.dispatchEvent(new FakeEvent("pointermove", { clientX }));
  grip.dispatchEvent(new FakeEvent("pointerup"));
};
drag(300, 340, 380);
assert.deepEqual(shares(p), ["70%", "25%"]);
undo(p);
assert.deepEqual(shares(p), ["50%", "45%"]);

// a tap on a job's part of the bar opens its row, also on a border that wasn't dragged; a drag's own click opens nothing more, nor does the
// part of the day that no job has
{
  const tap = (clientX: number, on = ".mix-track"): void => { all(p, on)[0]!.dispatchEvent(new FakeEvent("click", { clientX })); };
  const grip = all(p, ".mix-grip")[0]!;
  tap(120);
  assert.equal(openAt(p), 0);
  tap(310);
  assert.equal(openAt(p), 1);
  tap(495);
  assert.equal(openAt(p), 1);
  grip.dispatchEvent(new FakeEvent("pointerdown", { button: 0, clientX: 298 }));
  grip.dispatchEvent(new FakeEvent("pointerup"));
  tap(298, ".mix-grip");
  assert.equal(openAt(p), 0);
  assert.deepEqual(shares(p), ["50%", "45%"]);
  drag(300, 340);
  tap(350, ".mix-grip");
  assert.deepEqual([openAt(p), shares(p)], [0, ["60%", "35%"]]);
  undo(p);
}

// the plan has a place in it, in the opening alone as on the work page
assert.equal(one(p, ".mix-body > .plan").hidden, shown.view.opened === null);

// a finished job keeps its name and share, greyed, and sharing evenly leaves it out
{
  const got = structuredClone(shown);
  const mix = got.view.mixes.find((m) => m.mix === got.view.days[0]!.active)!;
  mix.parts = [{ kind: "card", card: a, share: 5000, name: "Gone off screen", finished: true }, { kind: "card", card: b, share: 3000, name: "Still on", finished: false }];
  got.view.cards = got.view.cards.filter((x) => x.card !== a);
  const q = await page(["mixes/small", "mixes/small_after"], (server) => { server.open = () => Promise.resolve(got); });
  press(one(q, ".th-edit"));
  const [done, on] = rows(q) as [FakeEl, FakeEl];
  assert.ok(done.className.split(" ").includes("finished") && !on.className.split(" ").includes("finished"));
  assert.ok(done.querySelector(".mt-name > span")!.textContent === "Gone off screen", done.textContent);
  assert.ok(done.textContent.includes("Finished. Its share goes to the others."), done.textContent);
  assert.deepEqual(shares(q), ["50%", "30%"]);
  fromMore(q, "Share evenly");
  assert.deepEqual(shares(q), ["0%", "100%"]);
}
