// After the opening, every job that isn't an everyday one stands under one heading, the begun first; one being done moves none (SC22).
import assert from "node:assert/strict";
import { at, type Card, send, up } from "../tiles";

const bar = { since: 0, done_ms: 1000, gain_ms: 0, whole_ms: 6000 };
const cards: Partial<Card>[] = [{ group: "could_start" }, { group: "under_way", nobody_on: true, progress: bar }, { group: "could_start" }, { group: "could_start", stages: [{ stage: 1, done: true, takes: [], waits: [] }] }];
const p = await up(at([...cards]));
const shown = () => p.root.querySelectorAll(".work-group").filter((g) => !g.hidden).map((g) => [g.querySelector(".group-title")!.textContent, g.querySelectorAll(".card-more").map((m) => m.dataset["card"])]);

assert.deepEqual(shown(), [["Projects 4", ["x1", "x3", "x0", "x2"]]]);
send(p, at([{ group: "under_way", ready_at: 1e9 }, ...cards.slice(1)]));
assert.deepEqual(shown()[0]![1], ["x1", "x3", "x0", "x2"]);
