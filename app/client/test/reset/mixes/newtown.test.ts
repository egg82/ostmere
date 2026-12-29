// A new town mix from Town (SC72): those switched on are moved to it, and nobody else.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FakeEl } from "../../fake-dom";
import { changed, page, payload, wait } from "../page";

const shown = payload<Wire["Shown"]>("forty_people");
const three = shown.view.people.slice(0, 3).map((p) => p.person);
const TOWN = { kind: "town_mix" as const, owner: "tm_1", name: "First" };
const withTown = changed(shown, (v) => ({
  ...v,
  days: [v.days[0]!, { ...v.days[0]!, owner: "tm_1", kind: "town_mix", name: "First", person: null, person_ids: three, active: null, running: null, job: null, job_parts: [], rules: [] }],
  people: v.people.map((p) => (three.includes(p.person) ? { ...p, can_go: ["tm_1"], in_group: TOWN } : p)),
}));

const p = await page(["forty_people"], (server) => { server.open = () => Promise.resolve(withTown); });
const all = (sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const sent: Wire["ActRequest"]["action"][] = [];
p.server.act = ({ action }) => {
  sent.push(action);
  if (action.kind !== "new_town_mix") return Promise.resolve({ ...payload<Wire["Refused"]>("refused/short"), view: null } as never);
  return Promise.resolve(changed(withTown, (v) => ({
    ...v, actions: v.actions + 1,
    days: [...v.days, { ...v.days[1]!, owner: "tm_2", name: "Second", active: action.mix }],
    mixes: [...v.mixes, { ...v.mixes[0]!, mix: action.mix, name: "Made", parts: action.parts.map((x) => ({ ...v.mixes[0]!.parts[0]!, ...x })) }],
    people: v.people.map((x) => (x.person === action.person_id ? { ...x, in_group: { ...TOWN, owner: "tm_2" } } : x)),
  })));
};

all(".tab").find((t) => t.dataset["tab"] === "town")!.click();
all(".new-town")[0]!.click();
await wait(30);
const tiles = (): FakeEl[] => all(".could-go .candidate");
const pressed = (): string[] => tiles().filter((t) => t.getAttribute("aria-pressed") === "true").map((t) => t.dataset["who"]!);
const save = (): FakeEl => all(".mt-foot .main-button")[0]!;
assert.equal(tiles().length, 3);
assert.deepEqual(pressed(), []);
all(".mix-tile")[0]!.click();
assert.ok(!save().hidden, "Save stands there with a job and nobody");
assert.equal(save().getAttribute("aria-disabled"), "true");
assert.equal(all(".mt-add")[0]!.getAttribute("aria-expanded"), "true");
save().click();
await wait(10);
assert.equal(all(".mt-who > .refused")[0]!.textContent, "Nobody is on it yet.");
assert.equal(all(".mt-add")[0]!.getAttribute("aria-expanded"), "false");
assert.deepEqual(sent, []);
tiles()[0]!.click();
tiles()[2]!.click();
assert.deepEqual(pressed(), [three[0], three[2]]);
assert.ok(!save().hidden);
assert.equal(save().getAttribute("aria-disabled"), "false");
assert.equal(all(".mt-who > .refused")[0]!.textContent, "");
save().click();
await wait(50);
assert.deepEqual(sent.map((a) => a.kind), ["new_town_mix", "place_people"]);
assert.equal(sent[0]!.kind === "new_town_mix" && sent[0]!.person_id, three[0]);
assert.deepEqual(sent[1], { kind: "place_people", person_ids: [three[2]], goes_to: "tm_2" });
