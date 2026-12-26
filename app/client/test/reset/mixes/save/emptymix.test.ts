// A mix with nothing in it is only the day it was saved for: the head's list, a rule's "use" and Next offer it nowhere else (790).
import assert from "node:assert/strict";
import type { Wire } from "../../../../src/api/reset";
import { changed, page, payload, wait } from "../../page";
import { pick, press, rows, rulesPage, withRules, type View } from "../rules";

const EMPTY: Wire["Mix"] = { mix: "none", name: "Nothing", retired: null, parts: [] };
const withEmpty = (on: boolean) => (v: View): View => ({
  ...v, mixes: [...v.mixes, EMPTY], days: on ? [{ ...v.days[0]!, active: "none", running: "none" }, ...v.days.slice(1)] : v.days,
});
const listed = (p: Awaited<ReturnType<typeof page>>): string[] => p.root.querySelectorAll(".th-head .tq-row .tq-name").map((n) => n.textContent);

for (const on of [false, true]) {
  const p = await page(["mixes/small"], (server) => {
    const open = server.open.bind(server);
    server.open = async () => changed(await open(), withEmpty(on));
  });
  assert.equal(listed(p).includes("Nothing"), on, "the head's list has it only for the day that has it on");
}

const p = await rulesPage((v) => withEmpty(false)(withRules([{ kind: "mix", and_when: null, when: { kind: "otherwise" }, mix: "m1" }])(v)));
press(p.root.querySelector(".rule-make")!);
const made = rows(p).find((r) => r.classList.contains("open"))!;
pick(made, "when", `store ${p.held.view!.stores[0]!.store}`);
const uses = made.querySelector(".rule-use")!.parentNode!.querySelectorAll(".mix-tile").map((t) => t.getAttribute("data-value"));
assert.ok(uses.includes("mix m1") && !uses.includes("mix none"), uses.join());

const first = payload<Wire["Shown"]>("first_day");
const part: Wire["Part"] = { kind: "card", card: "c01", share: 5000, name: null, finished: false };
const next = await page(["first_day"], (server) => {
  const mixes = [{ mix: "m1", name: "Weekdays", retired: null, parts: [part] }, EMPTY, { mix: "m3", name: "Sundays", retired: null, parts: [part] }];
  server.open = () => Promise.resolve(changed(first, (v) => ({ ...v, mixes, queued: [], queued_on: null })));
});
next.root.querySelector(".th-edit")!.click();
await wait(5);
next.root.querySelector(".plan-open")!.click();
await wait(5);
assert.deepEqual(next.root.querySelectorAll(".plan-mix").map((n) => n.textContent), ["Weekdays", "Sundays"]);
