// "Jobs for others" at the top of Town (SC72): the Tasks tile, with the faces of who would go and no plus, only while there is one.
// A tap does what it does on Tasks.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { wait, type Page } from "../page";
import { at, send, up, type Card } from "../work/tiles";

const theirs: Partial<Card> = { theirs: [{ id: "p01", name: "One" }], group: "changed", may_queue: false, queue_as: null };
const cards: Partial<Card>[] = [{}, { ...theirs, changes: ["first_shown"] }, { ...theirs, most: 2, least: 1 }, { ...theirs, group: null, one_tap: null, most: 1 }];
const view = at(cards, { others_jobs: ["x1", "x2"] });

const p = await up(view);
const tab = (pg: Page, id: string): FakeEl => pg.root.querySelectorAll(".tab[data-tab]").find((t) => t.dataset["tab"] === id)!;
const ids = (part: string): string[] => p.root.querySelectorAll(`.place-page .${part} .work-card .card-tap`).map((t) => t.dataset["card"]!);
const row = (id: string): FakeEl => p.root.querySelectorAll(".place-page .others_jobs .work-card").find((r) => r.querySelector(".card-tap")!.dataset["card"] === id)!;

tab(p, "town").click();
assert.deepEqual(ids("others_jobs"), ["x1", "x2"]);
assert.deepEqual(ids("work_here"), [], "neither the waiting ones twice, nor the player's own");
const top = p.root.querySelector(".place-page")!;
assert.ok(top.children.indexOf(p.root.querySelector(".place-part.others_jobs")!) < top.children.indexOf(p.root.querySelector(".place-part.here")!), "above the people");
assert.equal(row("x1").querySelector(".card-who")!.hidden, false, "the faces of who would go");
assert.equal(row("x1").querySelector(".card-who .heard-only")!.textContent, "One");
assert.equal(row("x1").querySelector(".card-whose")!.textContent, "");
assert.equal(row("x1").querySelector(".card-tap")!.disabled, false);
assert.equal(row("x1").querySelector(".card-more")!.hidden, false);

row("x2").querySelector(".card-tap")!.click();
await wait();
assert.ok(row("x2").querySelector(".card-sheet") === null, "where people are picked the tap opens it");
assert.deepEqual(p.server.asked, []);
p.root.querySelectorAll(".game > .card-sheet").find((s) => s.modal)!.close();

// begun: it leaves the group, and with the last of them the group goes
send(p, { ...view, others_jobs: ["x2"], cards: view.cards.map((c) => (c.card === "x1" ? { ...c, group: null, changes: [], one_tap: null } : c)) } as Wire["View"]);
assert.deepEqual(ids("others_jobs"), ["x2"]);
send(p, { ...view, others_jobs: [] });
assert.equal(p.root.querySelector(".place-part.others_jobs")!.hidden, true);

const t = await up(view);
tab(t, "town").click();
t.root.querySelector(".others_jobs .card-tap")!.click();
await wait();
assert.deepEqual(t.server.asked.map((x) => x.action), [{ kind: "send", card: "x1", person_ids: [] }], "a tap starts it, as on Tasks");

// one person to pick: there is nothing to pick, so the tap starts it
const only = await up(at([{ ...theirs, most: 1, least: 1, usual: [] }], { others_jobs: ["x0"] }));
tab(only, "town").click();
only.root.querySelector(".others_jobs .card-tap")!.click();
await wait();
assert.ok(only.root.querySelector(".others_jobs .card-sheet") === null);
assert.deepEqual(only.server.asked.map((x) => x.action), [{ kind: "send", card: "x0", person_ids: [] }]);
