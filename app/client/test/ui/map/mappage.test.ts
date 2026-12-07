// The Map tab on a real Screen (contract/town/map.txt, "MAP", acceptance 4, 7 and 13): its room kept but nothing shown and
// nothing fetched until a place is revealed; then the tab, the stamps' manifest asked for, the tab dotted for a place revealed
// later, the named places listed with the town first, an unnamed one a walk goes to listed by its walk, and a row's tap
// sending nothing. A walk's card is on the Map under its place and not on the Tasks page, tapped there as anywhere, and a
// walk newly listed dots the Map's tab, not Tasks'. And the map's lesson: on the tab's first showing, two steps, kept,
// never again.
import { install } from "../../fake-dom";
import { fixtureContent } from "../../../fixtures/content";
import { placesView, withPlaces } from "../../../fixtures/game/book/places";
import { fixtureStep } from "../../../fixtures/steps";
import type { Decision, View } from "../../../src/api/types";
import { Catalog } from "../../../src/game/page/catalog";
import { FIRST_MIX, FIRST_RULE, JOURNAL, JOURNAL_NUMBERS, MAP } from "../../../src/game/lessons/lessons";
import { Glow } from "../../../src/ui/feedback/fresh";
import { PHONE } from "../../../src/ui/layout";
import { Lessons } from "../../../src/ui/lessons/lessons";
import { Screen } from "../../../src/ui/screen";
import { keepsOf, NEW_FLAT, type Flat } from "../../kept";

install();
Object.assign(globalThis, { ResizeObserver: class { observe(): void { /* no layout here */ } } });
Object.assign(window, { innerWidth: 400, innerHeight: 800, matchMedia: (q: string) => ({ matches: q === PHONE, addEventListener: () => {} }) });
const requests: string[] = [];
Object.assign(globalThis, { fetch: (url: string) => { requests.push(url); return new Promise(() => undefined); } });

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const catalog = new Catalog(withPlaces(fixtureContent));
const QUIET = [FIRST_MIX, FIRST_RULE, JOURNAL, JOURNAL_NUMBERS];

function rig(lessons: string[], decide: (d: Decision) => void = () => { throw new Error("the map decided something"); }) {
  const sent: Flat[] = [];
  const keeps = keepsOf({ ...NEW_FLAT, lessons }, sent);
  const screen = new Screen(catalog, decide, () => Promise.resolve(null), keeps);
  document.body.replaceChildren(screen.root);
  let at = 100;
  const show = (revealed: number, also: string[] = [], edit: (v: View) => View = (v) => v): void => {
    at += 10;
    const s = fixtureStep("town", at);
    screen.show({ ...s, view: edit(placesView(s.view, revealed, also)) });
  };
  const q = (sel: string): HTMLElement | null => screen.root.querySelector<HTMLElement>(sel);
  const tab = (): HTMLElement => q('.tabs [data-tab="map"]')!;
  const dot = (name: string): boolean => q(`.tabs [data-tab="${name}"] .new-dot`) !== null;
  return { screen, keeps, sent, show, q, tab, dot };
}

{  // 4: no place, no tab; then the tab; a later place dots it
  const r = rig([...QUIET, MAP]);
  r.show(0);
  expect("the Map's tab keeps its room but does not show with no place revealed", r.tab().style.visibility, "hidden");
  expect("nothing asked of the stamps", requests.filter((u) => u.includes("/assets/art/map/")), []);
  r.show(1);
  expect("the Map's tab shows", r.tab().style.visibility, "");
  expect("between Rules and Book", [...r.screen.root.querySelectorAll<HTMLElement>(".tabs [data-tab]")].map((n) => n.dataset["tab"]), ["cards", "town", "rules", "map", "book"]);
  expect("the stamps' manifest is asked for once", requests.filter((u) => u.includes("/assets/art/map/")), ["/assets/art/map/manifest.json"]);
  r.tab().click();
  expect("the tab shows its panel", r.q(".map-page")!.hidden, false);
  expect("no dot once the Map is open", r.dot("map"), false);
  r.q('.tabs [data-tab="cards"]')!.click();
  r.show(3);
  expect("a place revealed later dots the Map's tab", r.dot("map"), true);
  const rows = (): string[] => [...r.screen.root.querySelectorAll<HTMLElement>(".map-row .map-name")].map((n) => n.textContent ?? "");
  const town = catalog.townTitle(placesView(fixtureStep("town", 0).view, 0));
  expect("a place named after a later unlock is not named before it; the field-less one is", rows(), [town, "The Old Mill"]);
  r.show(3, ["pl_bridge"]);
  expect("the place takes its name when that unlock is held", rows(), [town, "The Old Mill", "Ford of the Long Shallows"]);
  r.show(3);
  expect("and is unnamed again where the unlock is not held (the name follows the view)", rows(), [town, "The Old Mill"]);
  r.show(3, ["pl_dusk"]);
  expect("places revealed together: the named one is listed, the unnamed one over a stamp is not", rows(), [town, "The Old Mill", "The Beacon"]);
  r.show(6);
  const cold = (): string[] => [...r.screen.root.querySelectorAll<HTMLElement>(".map-row.cold")].map((n) => n.dataset["place"] ?? "");
  expect("no row is cold while no cold change is held", cold(), []);
  r.show(6, ["pl_chill"]);
  expect("a place whose cold change is held has a cold row", cold(), ["pl_watch"]);
  r.show(3, ["pl_bridge"]);
  r.tab().click();
  const before = [requests.length, r.sent.length];
  r.q('.map-row[data-place="pl_ford"]')!.click();
  expect("a row's tap marks it", r.q('.map-row[data-place="pl_ford"]')!.getAttribute("aria-pressed"), "true");
  expect("and sends nothing", [requests.length, r.sent.length], before);
  r.q('.tabs [data-tab="cards"]')!.click();
  r.screen.tick(0);
  expect("leaving the tab drops the mark", r.q('.map-row[data-place="pl_ford"]')!.getAttribute("aria-pressed"), "false");
  r.show(2);
  expect("an unrevealed place is not listed", rows().includes("Ford of the Long Shallows"), false);
  const walks = (): string[][] => [...r.screen.root.querySelectorAll<HTMLElement>(".map-walk")].map((n) =>
    [n.closest("li")!.querySelector<HTMLElement>(".map-row")!.dataset["place"] ?? "", n.dataset["card"] ?? "", n.querySelector(".map-walk-terms")?.textContent ?? ""]);
  expect("an unnamed place a walk goes to is listed by its walk, with the walk's terms", walks(), [["pl_woods", "gather", "5 s · no fight"]]);
  expect("and its row has no name but its walks'", [r.q('.map-row[data-place="pl_woods"] .map-name'), r.q('.map-row[data-place="pl_woods"]')!.textContent],
    [null, catalog.cardLabel("gather")]);
}

{  // 13: a walk's card on the Map, not on Tasks; the same card and tap; a newly listed walk dots the Map's tab
  const decided: Decision[] = [];
  const r = rig([...QUIET, MAP], (d) => decided.push(d));
  const onTasks = (card: string): boolean => r.q(`.deck .card[data-card="${card}"]`) !== null;
  const onMap = (card: string): HTMLElement | null => r.q(`.map-walk[data-card="${card}"] > .card[data-card="${card}"]`);
  r.show(1);
  expect("while its place is not revealed, the walk's card is on Tasks and not on the Map", [onTasks("gather"), onMap("gather")], [true, null]);
  r.q('.tabs [data-tab="rules"]')!.click();   // neither Tasks nor the Map open: either could take a dot
  r.show(2);
  expect("once its place is revealed, the card is on the Map, under its place, and off Tasks", [onTasks("gather"), onMap("gather") !== null], [false, true]);
  expect("the Map's tab is dotted for it, Tasks' is not", [r.dot("map"), r.dot("cards")], [true, false]);
  const deck = [...r.screen.root.querySelectorAll<HTMLElement>(".deck .card")].map((n) => n.dataset["card"]);
  expect("the cards no revealed place lists stay on Tasks", deck.length > 0 && !deck.includes("gather"), true);
  r.tab().click();
  expect("the dot clears when the Map is opened", r.dot("map"), false);
  onMap("gather")!.querySelector<HTMLElement>(".card-tap")!.click();
  expect("its tap is the card's own", decided, [{ kind: "tap_card", card: "gather" }]);
  r.show(2);
  expect("drawn again, it stays seated under its place", onMap("gather") !== null, true);
  expect("and the card's bar and foot come with it", [onMap("gather")!.querySelector(".card-fill") !== null, onMap("gather")!.querySelector(".card-foot") !== null], [true, true]);
  const without = (v: View): View => ({ ...v, cards: v.cards.filter((c) => c.card !== "gather") });
  const fresh = (v: View): View => ({ ...v, cards: v.cards.map((c) => (c.card === "gather" ? { ...c, completions: 0 } : c)) });
  r.show(2, [], without);
  expect("a walk the view no longer holds leaves the Map", onMap("gather"), null);
  const now = performance.now.bind(performance);
  Object.assign(performance, { now: () => now() + 60_000 });   // past the finished card's hold: the panel lets its row go
  r.screen.tick(0);
  r.q('.tabs [data-tab="rules"]')!.click();
  r.show(2, [], fresh);
  expect("a new card that arrives as a walk: on the Map, and the Map's tab dotted, not Tasks'", [onMap("gather") !== null, onTasks("gather"), r.dot("map"), r.dot("cards")], [true, false, true, false]);
  Object.assign(performance, { now });
}

{  // 7: the lesson on the Map tab's first showing
  const r = rig(QUIET);
  const RECT = { left: 10, top: 10, width: 80, height: 30, right: 90, bottom: 40 };
  const NONE = { left: 0, top: 0, width: 0, height: 0, right: 0, bottom: 0 };
  let clock = 0;
  const shown = (n: HTMLElement): boolean => { for (let x: HTMLElement | null = n; x; x = x.parentElement) if (x.hidden) return false; return true; };
  const runner = new Lessons({ catalog, glow: new Glow(), keeps: r.keeps }, document.body, () => undefined, document, () => clock);
  const line = (): string => (runner.root.hidden ? "" : runner.root.querySelector(".lesson-line")?.textContent ?? "");
  const tick = (t: number): void => {
    for (const sel of ['[data-teach="map"]', ".map-sheet"])
      for (const n of document.querySelectorAll<HTMLElement>(sel)) Object.assign(n, { rect: shown(n) ? RECT : NONE });   // the fake DOM lays nothing out
    clock = t;
    runner.tick();
  };
  r.show(0);
  runner.update(fixtureStep("town", 0).view);
  tick(0);
  expect("no lesson with no Map tab", runner.current, null);
  r.show(1);
  tick(1);
  expect("starts on the Map's own tab", [runner.current, line()], [MAP, catalog.text.get("ui.lesson.map_open")]);
  r.tab().click();
  tick(2);
  expect("then on the sheet", line(), catalog.text.get("ui.lesson.map_places"));
  runner.root.querySelector<HTMLElement>(".lesson-next")!.click();
  tick(3);
  expect("kept", [runner.current, r.keeps.lessonKept(MAP)], [null, true]);
  tick(60_000);
  expect("never again", runner.current, null);
}
