// A day's page of "What happened" (SC52): its lines fetched as it is opened, in the order said, today's shown at its end and
// given each line that comes while it is up; and the way to it from the room at the top of Work.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FixtureServer } from "../../../fixtures/reset-server";
import { FakeEl } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

const visit = payload<Wire["Shown"]>("book/visit");
// the room at the top of Work is the opening's
visit.view.opened = payload<Wire["Shown"]>("first_day").view.opened;
const words = payload<Wire["BookShown"]>("book/visit_words");
const said = payload<Wire["DayShown"]>("book/day").lines;
const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel).filter(seen);
const one = (p: Page, sel: string): FakeEl => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel} on screen`); return n; };
const title = (p: Page): string | null => all(p, ".leaf-title")[0]?.textContent ?? null;
const lines = (p: Page): string[] => all(p, ".book-line").map((l) => l.textContent);
const busy = (p: Page): string | null => p.root.querySelector(".book-open")!.getAttribute("aria-busy");
const open = async (p: Page, sel: string): Promise<void> => { one(p, sel).click(); await wait(5); };

/** What the server holds of each day, and the askings it has yet to answer while `slow` is on. */
interface Held { days: Map<string, Wire["DayShown"]["lines"]>; slow: boolean; down: boolean; answer: (() => void)[] }
const held = (): Held => ({ days: new Map([["said_0", said.slice(0, 1)], ["said_1", [...said]]]), slow: false, down: false, answer: [] });
const serving = (h: Held) => (server: FixtureServer): void => {
  server.day = ({ page_id }) => {
    server.days.push(page_id);
    if (h.down) return Promise.reject(new Error("no answer"));
    const got: Wire["DayShown"] = { kind: "day", page_id, lines: [...h.days.get(page_id) ?? []] };
    return h.slow ? new Promise((done) => { h.answer.push(() => { done(got); }); }) : Promise.resolve(got);
  };
};
const ownScroll = FakeEl.prototype.scrollIntoView;
const ended: number[] = [];   // how many lines stood on the page each time its end was scrolled to
const scrolled: number[] = [];
async function start(h: Held, shown = visit): Promise<Page> {
  const p = await page(["book/visit", "book/visit_words"], (s) => { serving(h)(s); s.open = () => Promise.resolve(shown); });
  Object.assign(window, { scrollTo: (_x: number, y: number) => { scrolled.push(y); }, scrollY: 0 });
  await open(p, '.tab[data-tab="work"]');   // the tab the last page was on is remembered
  return p;
}
function watchEnd(p: Page): void {
  FakeEl.prototype.scrollIntoView = function (this: FakeEl, o?: unknown): void {
    if ((o as { block?: string }).block === "end" && this.classList.contains("book-open")) ended.push(lines(p).length);
  };
}
const more = (line: string, text: string): Wire["DayShown"]["lines"][number] => ({ ...said[0]!, line, text });
/** The next view, as after any request. */
const next = async (p: Page, book = (p.held.latest as Wire["Shown"]).view.book): Promise<void> => {
  const got = structuredClone(p.held.latest!) as Wire["Shown"];
  got.view.book = book;
  p.held.take(got);
  await wait(5);
};
const toPart = async (p: Page): Promise<void> => {
  await open(p, '.tab[data-tab="book"]');
  await open(p, ".book-bar .quiet-button");
  await open(p, '.book-part[data-part="happened"]');
};

// no lines are asked for until a day's page is opened, and then only that day's; while it is on the way the page is busy
let h = held();
let p = await start(h);
watchEnd(p);
await toPart(p);
assert.deepEqual(all(p, ".book-row").map((r) => r.dataset["page"]), ["said_1", "said_0"], "the newest first");
assert.deepEqual(p.server.days, []);
h.slow = true;
await open(p, '.book-row[data-page="said_1"]');
assert.deepEqual(p.server.days, ["said_1"]);
assert.equal(busy(p), "true");
assert.deepEqual(lines(p), []);
assert.deepEqual(ended, [], "an empty page has no end to go to");
h.answer.shift()!();
await wait(5);
assert.equal(busy(p), "false");
h.slow = false;

// in the order said, and today's shown at its end, once its lines are on it
assert.equal(lines(p).length, said.length);
said.forEach((l, i) => { assert.ok(lines(p)[i]!.includes(l.text), `line ${i} out of its place`); });
assert.deepEqual(ended, [said.length]);

// a line that comes while today's page is up is added at its end, and the page doesn't move
h.days.get("said_1")!.push(more("xd_more", "A line that came later."));
await next(p);
assert.equal(lines(p).length, said.length + 1);
assert.ok(lines(p).at(-1)!.includes("A line that came later."));
assert.deepEqual(ended, [said.length]);

// opened again after more was said: its end is where the newest line is, not where the last one held was
await open(p, ".book-bar .quiet-button");
h.days.get("said_1")!.push(more("xd_last", "The last one."));
ended.length = 0;
await open(p, '.book-row[data-page="said_1"]');
assert.equal(ended.at(-1), said.length + 2, `scrolled to the end at ${ended.join(", ")} lines`);

// an older day opens at its start
await open(p, ".book-bar .quiet-button");
ended.length = 0;
await open(p, '.book-row[data-page="said_0"]');
assert.equal(lines(p).length, 1);
assert.deepEqual(ended, []);
const asked = p.server.days.length;
await next(p);
assert.equal(p.server.days.length, asked, "a day that is over is not asked for again");

// no answer: it says so, and trying again brings the lines
await open(p, ".book-bar .quiet-button");
h = held();
p = await start(h);
watchEnd(p);
await toPart(p);
h.down = true;
ended.length = 0;
await open(p, '.book-row[data-page="said_1"]');
assert.equal(all(p, ".book-lost").length, 1);
assert.equal(busy(p), "false");
assert.deepEqual(lines(p), []);
await next(p);
assert.equal(p.server.days.length, 1, "it waits to be told to try again");
h.down = false;
await open(p, ".book-lost .quiet-button");
assert.equal(all(p, ".book-lost").length, 0);
assert.equal(lines(p).length, said.length);
assert.deepEqual(ended, [said.length]);

// the room at the top of Work opens today's page at its end, by a tap on it and by its own button, and Back is Work again
for (const how of [".work-said", ".said-open"]) {
  h = held();
  p = await start(h);
  watchEnd(p);
  ended.length = 0;
  Object.assign(window, { scrollY: 240 });
  const room = one(p, how);
  room.focus();
  await open(p, how);
  assert.equal(title(p), words.chapters.find((c) => c.part === "happened")!.pages.at(-1)!.title, how);
  assert.deepEqual(p.server.days, ["said_1"]);
  assert.deepEqual(ended, [said.length]);
  scrolled.length = 0;
  one(p, ".book-bar .quiet-button").click();
  await wait(5);
  assert.equal(all(p, ".work-page").length, 1, `back at Work (${how})`);
  assert.equal(scrolled.at(-1), 240, "where it was");
}

// a new day: the words are asked for again, and today is the new day
h = held();
p = await start(h);
const moved = structuredClone(words);
moved.revision = "a-day-on";
const part = moved.chapters.find((c) => c.part === "happened")!;
part.pages.push({ ...part.pages.at(-1)!, page: "said_2", title: "Day 4" });
const first = p.server.book.bind(p.server);
await open(p, ".work-said");
await open(p, ".book-bar .quiet-button");
h.days.set("said_2", said.slice(0, 2));
p.server.book = () => ((p.held.latest as Wire["Shown"]).view.book.revision === moved.revision ? Promise.resolve(moved) : first());
await next(p, { revision: moved.revision, new_page_ids: [] });
await open(p, ".work-said");
assert.equal(title(p), "Day 4");
assert.equal(p.server.days.at(-1), "said_2");
assert.equal(lines(p).length, 2);

// before the Book has opened there is nowhere to go: no button, and the tap does nothing
const shut = structuredClone(visit);
shut.view.opened = { ...shut.view.opened!, open_parts: [] };
h = held();
p = await start(h, shut);
assert.equal(all(p, ".said-open").length, 0);
await open(p, ".work-said");
assert.equal(all(p, ".work-page").length, 1);
assert.deepEqual([p.server.books, p.server.days], [[], []]);
FakeEl.prototype.scrollIntoView = ownScroll;
