// A new job for others marks the Town tab and its tile, and what points to one leads to Town (SC72).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { thingOf } from "../../../src/reset/talk/things";
import { set, wait, watching, type Page } from "../page";
import { at, up, type Card, type View } from "../work/tiles";

const theirs: Partial<Card> = { theirs: [{ id: "p01", name: "One" }], group: "changed", may_queue: false, queue_as: null };
const goal = { text: "Do it", tallies: [], leads: { to: "card", id: "x1" } } as unknown as View["goal"];
const view = at([{}, { ...theirs, changes: ["first_shown"] }], { others_jobs: ["x1"], goal, notes: [] });

const p = await up(view);
const tab = (pg: Page, id: string): FakeEl => pg.root.querySelectorAll(".tab[data-tab]").find((t) => t.dataset["tab"] === id)!;
const mark = (id: string): string => (tab(p, id).querySelector(".tab-new")!.hidden ? "" : tab(p, id).querySelector(".tab-new")!.textContent);
assert.equal(mark("work"), "", "Tasks' number leaves it out");
assert.equal(mark("town")[0], "1", "a new one marks the Town tab before Town was ever opened");

// a note about it, while Tasks is up, stands by the Town tab
const note: Wire["Note"] = { line: "n", text: "N.", beside: { to: "card", id: "x1" }, links: [], leads: null };
set(p, '.tab[data-tab="town"]', 0, 700, 80, 40);
const by = thingOf(view, note);
assert.equal(by?.at, "tab");
assert.ok((by!.thing as unknown as FakeEl) === tab(p, "town"));

tab(p, "town").click();
assert.ok(p.root.querySelector(".others_jobs .work-card")!.classList.contains("marked"), "and its tile");
watching.forEach((w) => w.sees(...w.on));
tab(p, "work").click();
assert.equal(mark("town"), "", "looked at, it is new no longer");

// the goal's way leads there and brings the tile into sight
const g = await up(view);
g.root.querySelector(".goal-line")!.click();
await wait();
assert.equal(tab(g, "town").getAttribute("aria-current"), "page");
assert.ok(g.root.querySelector(".others_jobs .work-card")!.classList.contains("glow"), "the tile it points to glows");
