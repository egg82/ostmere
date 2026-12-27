// Every row of the table of taps whose page is built (SC1), on the hardest payload, from the home screen. A tap is only made on
// what is on screen. The count is the same on a phone and a desktop: one DOM.
import assert from "node:assert/strict";
import type { Wire } from "../../src/api/reset";
import type { FakeEl } from "../fake-dom";
import { page, payload, wait, type Page } from "./page";

const hard = payload<Wire["Shown"]>("place/hard").view;
const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const seen = (n: FakeEl | null): boolean => n === null || (!n.hidden && seen(n.parent));
const shown = (p: Page, sel: string): FakeEl => { const n = all(p, sel).find(seen); assert.ok(n, `no ${sel} on screen`); return n; };
const nameOf = (id: string): string => (id === "town" ? hard.town : hard.places.find((x) => x.place === id)!.name);
const title = (p: Page, sel: string): string => shown(p, `${sel} .screen-title`).textContent.replace(/ New$/, "");

/** Where a place's page stands: the town's is the Town tab, any other is over the tab. */
const pageAt = (id: string): string => (id === "town" ? ".place-page" : ".visit-page");

/** A fresh home screen, a tap counter, and the check against the table. */
async function from(row: string, most: number, on = "place/hard"): Promise<{ p: Page; tap: (sel: string, words?: string) => void; done: () => void }> {
  const p = await page([on]);
  let taps = 0;
  return {
    p,
    tap: (sel, words) => {
      const n = all(p, sel).find((x) => seen(x) && (words === undefined || x.textContent === words));
      assert.ok(n, `${row}: no ${sel} ${words ?? ""} on screen`);
      taps += 1;
      n.click();
    },
    done: () => { assert.ok(taps <= most, `${row}: ${taps} taps, the table gives ${most}`); },
  };
}

// the newest question: there to see, one tap to answer it
let t = await from("newest question", 1);
shown(t.p, ".question-row");
t.tap(".question-row");
shown(t.p, ".question-screen [data-answer]");
t.done();

// your own mix, open for editing
t = await from("own mix", 1);
t.tap(".th-edit");
shown(t.p, ".mix-page");
t.done();

// another person's day, each of them
for (const d of hard.days.slice(1)) {
  t = await from("another's day", 2);
  t.tap('.tab[data-tab="town"]');
  if (d.kind === "person") {
    // their day is on their sheet
    t.tap(`.town-tile .person-main[data-person="${d.person ?? d.owner}"]`);
    shown(t.p, ".person-sheet .person-day .person-mix");
  } else {
    t.tap(`.to-person[data-owner="${d.owner}"]`);
    shown(t.p, ".mix-page");
  }
  t.done();
}

// the stores
t = await from("stores", 1);
t.tap('.head-tile[data-card="stores"]');
shown(t.p, ".game .store-row");
t.done();

// the place a card names, and the one the question names
const c03 = hard.cards.find((c) => c.card === "c03")!;
t = await from("a place a card names", 1);
t.tap(".card-place .way", nameOf(c03.at_place!.id));
assert.equal(title(t.p, ".visit-page"), nameOf(c03.at_place!.id));
t.done();

const asked = hard.questions.at(-1)!.links.find((l) => l.to === "place")!.id;
t = await from("a place the question names", 2);   // its row has one line
t.tap(".question-row");
t.tap(".question-text .way", hard.questions.at(-1)!.links.find((l) => l.id === asked)!.words);
assert.equal(title(t.p, pageAt(asked)), nameOf(asked));
t.done();

// the place you were last at, however you got to it: picked on the map's tab, or opened by a name. Its page is under the list. Only the
// way back is counted.
const click = (on: Page, sel: string): void => { shown(on, sel).click(); };

t = await from("last place, picked", 1);
click(t.p, '.tab[data-tab="map"]');
click(t.p, '.place-row[data-place="l4"]');
click(t.p, ".visit-page > .foot-bar > button");
await wait(10);
click(t.p, '.tab[data-tab="work"]');
t.tap('.tab[data-tab="map"]');
assert.equal(title(t.p, ".places-tab"), nameOf("l4"));
t.done();

t = await from("last place, by a name", 1);
click(t.p, '.tab[data-tab="map"]');
click(t.p, '.tab[data-tab="work"]');
all(t.p, ".card-place .way").find((w) => w.textContent === nameOf(c03.at_place!.id))!.click();
click(t.p, ".visit-page > .foot-bar > button");
await wait(10);
t.tap('.tab[data-tab="map"]');
assert.equal(title(t.p, ".places-tab"), nameOf(c03.at_place!.id));
t.done();

// any other place
for (const place of hard.places) {
  t = await from(`place ${place.place}`, 2);
  t.tap('.tab[data-tab="map"]');
  t.tap(`.place-row[data-place="${place.place}"]`);
  assert.equal(title(t.p, pageAt(place.place)), nameOf(place.place));
  t.done();
}

// the drawn map: a place on it is as few taps as one in the list
const drawn = payload<Wire["Shown"]>("map/one").view.map[0]!.marks;
for (const mark of drawn) {
  t = await from(`drawn map ${mark.place}`, 2, "map/one");
  t.tap('.tab[data-tab="map"]');
  t.tap(`.map-name[data-place="${mark.place}"]`);
  assert.equal(title(t.p, pageAt(mark.place)), mark.name);
  t.done();
}

// the season and the goal: the short form with no tap, the whole with one
t = await from("season", 1);
assert.ok(shown(t.p, '.head-tile[data-card="season"]').textContent.includes(hard.season!.name!));
t.tap('.head-tile[data-card="season"]');
assert.ok(shown(t.p, ".season-panel").textContent.includes(hard.season!.effects[0]!));
t.done();
t = await from("goal", 1);
assert.ok(shown(t.p, ".goal-line").textContent.includes(hard.goal!.text));

// a new page in the Book: two taps at most, and it opens on that page
const b = await page(["book/visit", "book/visit_words"]);
shown(b, '.tab[data-tab="book"]').click();
await wait(5);
assert.equal(shown(b, ".leaf-title").textContent, "The green door", "a new page: 1 tap, and it opens on that page");
