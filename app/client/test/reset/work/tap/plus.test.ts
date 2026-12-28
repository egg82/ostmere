// "Add to Next" is one narrow cell on every tile: a plus, the count under it, its words to a screen reader and on hover (SC23).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { at, row, up } from "../tiles";

const many = { kind: "run" as const, card: "x1", name: "card 1", times: 20, before_rules: false, after_job: null, held: null, kept_stores: [], lacks: [], left_s: null, work: 5, done_work: 0 };
const p = await up(at([{ queue_as: "run" }, { queue_as: "run", in_next: 20 }], { queued: [many] }));
const way = (id: string) => row(p, id).querySelector(".card-queue")!;
const said = (id: string): unknown[] => [way(id).textContent, way(id).getAttribute("title"), way(id).getAttribute("aria-label")];
assert.deepEqual(said("x0"), ["", "Add to Next", "Add to Next: card 0"]);
assert.deepEqual(said("x1"), ["20", "Next ×20", "Next ×20: card 1"]);

// every tile has the cell, at every width, with a button in it or not: all are one width
const css = readFileSync("src/reset/css/work.css", "utf8");
assert.ok(/^\.work-card \{[^}]*grid-template-columns: minmax\(0, 1fr\) 48px 48px;/m.test(css));
assert.ok(/^\.work-card > \.card-queue \{[^}]*width: 44px;[^}]*margin: 0 0 0 4px;/m.test(css));
assert.ok(/^\.work-card > \.card-queue::before \{ content: "\+";/m.test(css));
assert.ok(!/\.card-tap \{ grid-column: 1 \/ 3|\.card-queue \{ grid-area: 2/.test(css));
