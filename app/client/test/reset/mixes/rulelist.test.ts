// The day's rules on the mix page (SC75): every rule in its place, a tap rule by the card's name, a passed one marked.
import assert from "node:assert/strict";
import { FakeEvent } from "../../fake-dom";
import { changed, page, wait } from "../page";

const p = await page(["largest_mix"], (server) => {
  const open = server.open.bind(server);
  server.open = async () => changed(await open(), (v) => ({ ...v, days: v.days.map((d, i) => (i ? d : { ...d, passed: [3], rules: d.rules.map((r) => (r.when.kind === "store"
    ? { ...r, when: { ...r.when, level_units: 2 * 3_600_000, until_units: 4 * 3_600_000 } } : r)) })) }));
});
p.root.querySelector('.tab[data-tab="rules"]')!.dispatchEvent(new FakeEvent("click", { detail: 0 }));
await wait();
const rows = p.root.querySelectorAll(".rule-row").map((r) => r.querySelectorAll("span").map((s) => s.textContent));
assert.equal(rows.length, 4);
assert.deepEqual(rows[0], ["When red paint is under 2, until it's back to 4: Sundays"]);
assert.deepEqual(rows[1], ["The long wet: Weekdays, with the long fence"]);
assert.ok(/^Otherwise: /.test(rows[2]![0]!));
assert.deepEqual(rows[3], ["When red paint is under 2, until it's back to 4: Repaint the north shed (2)",
  "Repaint the north shed (2) can't run, so this rule is passed over."]);
