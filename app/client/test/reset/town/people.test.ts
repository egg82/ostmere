// The town's people as they are drawn (SC72): a row whose day the player sets has an arrow, the mix's name and split, any other has
// none of them; a search finds by name.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { FakeEvent, type FakeEl } from "../../fake-dom";
import { changed, page, payload, wait, type Page } from "../page";

const stored = new Map<string, string>();
Object.assign(globalThis, { localStorage: { getItem: (k: string) => stored.get(k) ?? null, setItem: (k: string, v: string) => { stored.set(k, v); } } });

const hard = payload<Wire["Shown"]>("place/hard").view;
const theirs = hard.days.slice(1).find((d) => d.kind === "person")!;
const on = hard.mixes.find((m) => m.mix === (theirs.running ?? theirs.active))!;
assert.ok(on && on.parts.length > 0, "the case is a day with a mix on it");

const p: Page = await page(["place/hard"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), (v) => ({ ...v, mixes: v.mixes.map((m) => (m.mix !== on.mix ? m : { ...m, parts: m.parts.map((x, i) => (i === 0 && x.kind === "card" ? { ...x, finished: true } : x)) })) })); });
p.root.querySelector('.tab[data-tab="town"]')!.click();
await wait(5);
const all = (sel: string): FakeEl[] => p.root.querySelectorAll(`.townsfolk ${sel}`);
const names = (): string[] => all(".person-name").map((n) => n.textContent);
const rows = all(".place-person");
assert.ok(rows.length > 1);

// the row whose day is set and the one whose is not
const leads = rows.filter((r) => r.querySelector("button.to-person"));
const read = rows.filter((r) => !r.querySelector("button.to-person"));
assert.ok(leads.length > 0 && read.length > 0);
const mine = all(".to-person").find((b) => b.dataset["owner"] === theirs.owner)!;
assert.equal(mine.querySelector(".person-mix")!.textContent, on.name);
assert.deepEqual(mine.querySelector(".mix-split")!.children.map((s) => Number(s.style["flexGrow"])), on.parts.map((x) => x.share / 10000));
// its part of the bar is dimmed where the job can't run, as in the editor
assert.deepEqual(mine.querySelector(".mix-split")!.children.map((s) => s.classList.contains("faded")), on.parts.map((x, i) => i === 0 && x.kind === "card"));
assert.equal(on.parts[0]!.kind, "card");
for (const row of read) {
  assert.ok(row.querySelector(".person-main"));
  assert.equal(row.querySelector(".person-mix"), null, "only what is set says its mix");
}

// a search, by part of a name in either case
const search = p.root.querySelector(".townsfolk .people-search")! as FakeEl & { value: string };
const sought = hard.people.find((x) => (x.doing ?? x.name) !== names().at(-1))!;
search.value = sought.name.slice(1).toUpperCase();
search.dispatchEvent(new FakeEvent("input"));
assert.deepEqual(names(), hard.people.filter((x) => x.name.toUpperCase().includes(search.value)).map((x) => x.doing ?? x.name));
assert.ok(names().length < rows.length);
