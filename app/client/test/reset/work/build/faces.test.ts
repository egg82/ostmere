// The darker ground is the player's own hands alone. Whoever else is on a build stands on its tile as a face, three and then how many more (SC23).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { payload } from "../../page";
import { at, row, send, up } from "../tiles";

const base = payload<Wire["Shown"]>("thirty_cards").view;
const stages = [{ stage: 1, done: false, takes: [], waits: [] }];
const person = (n: number, card: string | null): Wire["Person"] => ({ ...base.people[0]!, person: `p${n}`, name: `Name ${n}`, face: null, card });
const day = { ...base.days[0]!, owner: "player", job: "x0" };
const cards = [{ stages, ready_at: 1e9 }, { stages, ready_at: 1e9 }, { ready_at: 1e9 }];
const view = (people: Wire["Person"][]) => at(cards, { days: [day], people });
const p = await up(view([person(1, "x1"), person(2, "x2")]));
const faces = (id: string) => row(p, id).querySelectorAll(".card-who .face").map((f) => f.textContent);
const hands = () => ["x0", "x1", "x2"].map((id) => row(p, id).classList.contains("hands"));

assert.deepEqual(hands(), [true, false, false]);
assert.deepEqual([faces("x0"), faces("x1"), faces("x2")], [[], ["N"], []], "builds alone have faces");
assert.equal(row(p, "x2").querySelector(".card-who")!.hidden, true);
assert.equal(row(p, "x0").querySelector(".card-who")!.hidden, false, "a build keeps their room with nobody on it");
send(p, view([1, 2, 3, 4, 5].map((n) => person(n, "x1"))));
assert.equal(faces("x1").length, 3);
assert.equal(row(p, "x1").querySelector(".who-more")!.textContent, "+2");
assert.equal(row(p, "x1").querySelector(".card-who .heard-only")!.textContent, "Name 1, Name 2, Name 3, Name 4, Name 5");
send(p, view([]));
assert.deepEqual(faces("x1"), []);
