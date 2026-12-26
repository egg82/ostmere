// The card that says why the goal's work is waiting stands ahead of the three groups, in none of them, and offers nothing: a tap only opens it (SC23, SC24).
import assert from "node:assert/strict";
import { at, row, up } from "./tiles";

const p = await up(at([{ group: "could_start" }, { group: "goal", in_sight: true, paragraphs: ["One side waits."], links: [], changes: ["first_shown"], mixable: false, queue_as: null, one_tap: null }]));
const goal = p.root.querySelector(".work-goal")!, boxes = p.root.querySelectorAll(".work-group");
assert.ok(goal.querySelector(".work-card") === row(p, "x1"));
assert.ok(p.root.querySelector(".work-page")!.querySelector(".work-card") === row(p, "x1"), "it isn't first");
assert.ok(goal.querySelector(".group-title")!.hidden);
assert.deepEqual(boxes.filter((b) => !b.hidden).map((b) => b.querySelector(".group-n")!.textContent), ["1"]);
const card = row(p, "x1");
assert.ok(card.classList.contains("unready") && card.classList.contains("marked"));
assert.ok(!card.querySelector(".card-tap")!.disabled);
assert.ok(card.querySelector(".card-more")!.hidden);
assert.ok(!row(p, "x0").querySelector(".card-tap")!.disabled && !row(p, "x0").querySelector(".card-more")!.hidden);
