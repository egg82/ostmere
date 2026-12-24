// The chronicle (SC52): one running page, a heading for each day over its lines and what brought each, open at its end; the
// days before fetched as its top comes near, with nothing on screen moved; and the way to it from the room at the top of Work.
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import type { FixtureServer } from "../../../fixtures/reset-server";
import { FakeEl, fakeDocument, FakeEvent } from "../../fake-dom";
import { page, payload, wait, type Page } from "../page";

type Said = Wire["DayShown"]["said"];
const visit = payload<Wire["Shown"]>("book/read");
// the room at the top of Work is the opening's
visit.view.opened = payload<Wire["Shown"]>("first_day").view.opened;
const words = payload<Wire["BookShown"]>("book/visit_words");
const said = payload<Wire["DayShown"]>("book/day").said;
const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel).filter(seen);
const one = (p: Page, sel: string): FakeEl => { const n = all(p, sel)[0]; assert.ok(n, `no ${sel} on screen`); return n; };
const lines = (p: Page): string[] => all(p, ".chron-text").map((l) => l.textContent);
const days = (p: Page): string[] => all(p, ".chron-stretch").map((d) => d.dataset["page"]!);
const open = async (p: Page, sel: string): Promise<void> => { one(p, sel).click(); await wait(5); };

// The page's box laid out as a browser would: a line is 50 tall, a heading 40, and the box shows 300 of it.
const LINE = 50, HEAD = 40, BOX = 300;
const isBox = (n: FakeEl): boolean => n.classList.contains("chron-all") && n.isConnected && seen(n);
const tall = (n: FakeEl): number => n.querySelectorAll(".chron-line").length * LINE + n.querySelectorAll(".chron-stretch").length * HEAD;
const tops = new WeakMap<FakeEl, number>();
Object.defineProperties(FakeEl.prototype, {
  clientHeight: { configurable: true, get(this: FakeEl) { return isBox(this) ? BOX : 0; } },
  scrollHeight: { configurable: true, get(this: FakeEl) { return isBox(this) ? Math.max(BOX, tall(this)) : 0; } },
  scrollTop: {
    configurable: true,
    get(this: FakeEl) { return tops.get(this) ?? 0; },
    set(this: FakeEl, to: number) {
      const at = isBox(this) ? Math.max(0, Math.min(to, Math.max(BOX, tall(this)) - BOX)) : 0;
      if (at === tops.get(this)) return;
      tops.set(this, at);
      setTimeout(() => this.dispatchEvent(new FakeEvent("scroll")));
    },
  },
});
type Box = FakeEl & { scrollTop: number; scrollHeight: number; tabIndex: number };
const box = (p: Page): Box => one(p, ".chron-all") as Box;
const atEnd = (p: Page): boolean => box(p).scrollTop === box(p).scrollHeight - BOX;
/** How far under the box's top a day's heading stands. */
function under(p: Page, day: string): number {
  let y = -box(p).scrollTop;
  for (const d of all(p, ".chron-stretch")) { if (d.dataset["page"] === day) return y; y += HEAD + d.querySelectorAll(".chron-line").length * LINE; }
  throw new Error(`no ${day}`);
}

const line = (id: string, text: string): Said[number] => ({ ...said[0]!, line: id, text, brought_by: null });
/** A Book of `n` days with four lines on each. */
function run(n: number): { book: Wire["BookShown"]; lines: Map<string, Said> } {
  const book = structuredClone(words), part = book.chapters.find((c) => c.part === "happened")!, like = part.pages[0]!;
  part.pages = Array.from({ length: n }, (_, d) => ({ ...like, page: `said_${d}`, title: `Day ${d + 1}` }));
  return { book, lines: new Map(part.pages.map((q, d) => [q.page, [0, 1, 2, 3].map((l) => line(`d${d}_${l}`, `Day ${d + 1}, line ${l}.`))])) };
}
interface Held { book: Wire["BookShown"]; days: Map<string, Said>; slow: boolean; down: boolean; answer: (() => void)[] }
const held = (n?: number): Held => {
  const { book, lines: of } = n === undefined ? { book: words, lines: new Map([["said_0", said.slice(0, 1)], ["said_1", [...said]]]) } : run(n);
  return { book, days: of, slow: false, down: false, answer: [] };
};
async function start(h: Held, shown = visit): Promise<Page> {
  const serving = (server: FixtureServer): void => {
    server.open = () => Promise.resolve(shown);
    const real = server.book.bind(server);
    server.book = async () => { await real(); return h.book; };
    server.day = ({ page_id }) => {
      server.days.push(page_id);
      if (h.down) return Promise.reject(new Error("no answer"));
      const got: Wire["DayShown"] = { kind: "day", page_id, said: [...h.days.get(page_id) ?? []] };
      return h.slow ? new Promise((done) => { h.answer.push(() => { done(got); }); }) : Promise.resolve(got);
    };
  };
  const p = await page(["book/read", "book/visit_words"], serving);
  Object.assign(window, { scrollY: 0 });
  await open(p, '.tab[data-tab="work"]');   // the tab the last page was on is remembered
  return p;
}
const next = async (p: Page, book = (p.held.latest as Wire["Shown"]).view.book): Promise<void> => {
  const got = structuredClone(p.held.latest!) as Wire["Shown"];
  got.view.book = book;
  p.held.take(got);
  await wait(5);
};
const BOOK = '.tab[data-tab="book"]';

// with nothing new the Book opens on it: every day in one page, each under its heading, in the order said, and no list to tap
let h = held();
let p = await start(h);
assert.deepEqual(p.server.days, []);
h.slow = true;
await open(p, BOOK);
assert.equal(one(p, '.book-part[data-part="happened"]').getAttribute("aria-pressed"), "true");
assert.equal(box(p).getAttribute("aria-busy"), "true");
assert.deepEqual(p.server.days, ["said_1"], "the newest day first");
h.slow = false;
h.answer.shift()!();
await wait(10);
assert.equal(box(p).getAttribute("aria-busy"), "false");
assert.deepEqual(days(p), ["said_0", "said_1"]);
assert.deepEqual(all(p, ".chron-stretch > h2").map((n) => n.textContent), words.chapters[0]!.pages.map((q) => q.title));
[said[0]!, ...said].forEach((l, i) => { assert.ok(lines(p)[i]!.includes(l.text), `line ${i} out of its place`); });
assert.equal(all(p, ".book-row").length, 0);
assert.ok(atEnd(p));

// what brought a line stands under it, and a line without a cause shows none
const today = all(p, ".chron-stretch")[1]!.querySelectorAll(".chron-line");
assert.deepEqual(today.map((l) => l.querySelector(".chron-cause")?.textContent ?? null), said.map((l) => l.brought_by?.words ?? null));
assert.ok(said.some((l) => l.brought_by) && said.some((l) => !l.brought_by), "control: both kinds");

// thirty days: only what fills the page is asked for, and the keyboard can be on it to scroll
h = held(30);
p = await start(h);
await open(p, BOOK);
await wait(20);
assert.ok(days(p).length < 6, `${days(p).length} days at once`);
assert.equal(days(p).at(-1), "said_29");
assert.ok(atEnd(p));
assert.equal(box(p).tabIndex, 0);

// scrolled up, the day before comes, and what is on screen doesn't move, however late the answer and whatever was scrolled since
h.slow = true;
const top = days(p)[0]!, had = days(p).length;
box(p).scrollTop = 120;
await wait(5);
assert.equal(h.answer.length, 1, "one asking at a time");
box(p).scrollTop = 70;
await wait(5);
assert.equal(h.answer.length, 1);
const stood = under(p, top);
h.answer.shift()!();
await wait(5);
assert.equal(days(p).length, had + 1);
assert.equal(under(p, top), stood, "the page jumped");
h.slow = false;
h.answer.splice(0).forEach((f) => { f(); });

// to its very top again and again: every day comes once, and then no more is asked
for (let i = 0; i < 40; i++) { box(p).scrollTop = 0; await wait(2); }
await wait(20);
assert.deepEqual(days(p), Array.from({ length: 30 }, (_, d) => `said_${d}`));
assert.equal(new Set(p.server.days).size, 30);
assert.equal(p.server.days.length, 30, "a day that is over is asked for once");

// a line that comes: at the end, the page stays at its end; further up, it stays where it is
box(p).scrollTop = 500;
await wait(5);
h.days.get("said_29")!.push(line("more", "A line that came later."));
await next(p);
assert.equal(lines(p).at(-1), "A line that came later.");
assert.equal(box(p).scrollTop, 500);
box(p).scrollTop = 1e6;
await wait(5);
h.days.get("said_29")!.push(line("last", "The last one."));
await next(p);
assert.equal(lines(p).at(-1), "The last one.");
assert.ok(atEnd(p));

// away and back to the same place by another part; the part, or the tab, tapped goes to the newest
box(p).scrollTop = 500;
await wait(5);
await open(p, '.book-part[data-part="happened"]');
assert.ok(atEnd(p));
box(p).scrollTop = 500;
await wait(5);
await open(p, BOOK);
assert.ok(atEnd(p));

// a new day, come while another part is up: the day that was today is asked for once more, since it may have got a line since
h = held(3);
p = await start(h);
await open(p, BOOK);
await open(p, '.book-part[data-part="journal"]');
h.days.get("said_2")!.push(line("late", "Said at the day's end."));
h.days.set("said_3", [line("dawn", "A new day.")]);
h.book = structuredClone(h.book);
h.book.revision = "a-day-on";
h.book.chapters[0]!.pages.push({ ...h.book.chapters[0]!.pages[0]!, page: "said_3", title: "Day 4" });
await next(p, { revision: "a-day-on", new_page_ids: [] });
await open(p, '.book-part[data-part="happened"]');
await wait(10);
assert.deepEqual(lines(p).slice(-2), ["Said at the day's end.", "A new day."]);
assert.deepEqual(all(p, ".chron-stretch.newest").map((d) => d.dataset["page"]), ["said_3"]);

// no answer: it says so and waits to be told; trying again brings the lines
h = held();
p = await start(h);
h.down = true;
await open(p, BOOK);
assert.equal(all(p, ".book-lost").length, 1);
assert.equal(box(p).getAttribute("aria-busy"), "false");
await next(p);
assert.equal(p.server.days.length, 1);
h.down = false;
await open(p, ".book-lost .quiet-button");
await wait(10);
assert.equal(all(p, ".book-lost").length, 0);
assert.equal(lines(p).length, said.length + 1);
assert.ok(atEnd(p));

// a town with no day yet says so
h = held(0);
p = await start(h);
await open(p, BOOK);
assert.equal(one(p, ".book-chronicle .book-empty").textContent, visit.view.own_words.find((w) => w.word === "happened_empty")!.text);
assert.deepEqual(p.server.days, []);

// the room at the top of Work leads to its end, by a tap on it and by its own button, and Back is Work again where it was
for (const how of [".strip", ".said-open"]) {
  h = held();
  p = await start(h);
  Object.assign(window, { scrollY: 240 });
  one(p, how).focus();
  await open(p, how);
  await wait(10);
  assert.ok(atEnd(p), how);
  assert.equal(fakeDocument.activeElement, box(p), "the keyboard is on the page");
  one(p, ".book-bar .quiet-button").click();
  await wait(5);
  assert.equal(all(p, ".work-page").length, 1, `back at Work (${how})`);
  assert.equal(window.scrollY, 240, "where it was");
  await open(p, BOOK);
  assert.equal(all(p, ".book-bar .quiet-button").length, 0, "come to by its tab, there is nothing to go back to");
}

// before the Book has opened there is nowhere to go: no button, and the tap does nothing
const closed = structuredClone(visit);
closed.view.opened = { ...closed.view.opened!, open_parts: [] };
h = held();
p = await start(h, closed);
assert.equal(all(p, ".said-open").length, 0);
await open(p, ".strip");
assert.equal(all(p, ".work-page").length, 1);
assert.deepEqual([p.server.books, p.server.days], [[], []]);

// who says a line leads to where they are, as every name does (SC2)
{
  const { people, places } = visit.view, who = people.find((x) => x.at_place && places.some((l) => l.place === x.at_place!.id))!;
  const spoken = { ...said[0]!, voice: "person" as const, person: who.person, name: who.name, text: "Said by one." };
  p = await page(["book/read"], (s) => {
    s.open = () => Promise.resolve(visit);
    s.book = () => Promise.resolve(words);
    s.day = () => Promise.resolve({ kind: "day", said: [spoken] } as unknown as Wire["DayShown"]);
  });
  await open(p, ".strip");
  await wait(30);
  const name = one(p, ".chron-text .book-who .way");
  assert.equal(name.textContent, who.name);
  name.click();
  await wait(10);
  assert.equal(p.root.querySelectorAll(".visit-page").length, 1);
}
