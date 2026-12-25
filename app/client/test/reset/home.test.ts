// The coming home, and the town while the server works through the time away (SC54, SC55).
import assert from "node:assert/strict";
import { BRIEF_MS } from "../../src/reset/shell/asitwas";
import type { Wire } from "../../src/api/reset";
import type { Reply } from "../../src/reset/shell/server";
import { fakeDocument, type FakeEl } from "../fake-dom";
import { page, payload, wait, type Page } from "./page";

type Shown = Wire["Shown"];
type CatchingUp = Wire["CatchingUp"];
const home = payload<Shown>("home/hard");
const word = (id: string): string => home.view.own_words.find((w) => w.word === id)!.text;
const up = payload<CatchingUp>("catching_up"), half = payload<CatchingUp>("catching/half");
const SAID = "Catching up on the time away… 60%";

const all = (p: Page, sel: string): FakeEl[] => p.root.querySelectorAll(sel);
const one = (p: Page, sel: string): FakeEl => { const n = p.root.querySelector(sel); assert.ok(n, `no ${sel}`); return n; };
const tab = (p: Page): string | undefined => all(p, ".tab").find((t) => t.getAttribute("aria-current") === "page")?.dataset["tab"];
/** Plays the scene that is up to its end and goes on. */
const through = async (p: Page): Promise<void> => {
  for (let i = 0; i < 20 && p.root.querySelector(".scene-screen"); i++) {
    p.main().click();
    await wait(5);
  }
  assert.ok(p.root.querySelector(".home-screen, .visit-page"), "the scene never ended");
};

// every line at once, each part under its heading in order, and none over the opener
let p = await page(["home/hard"]);
assert.deepEqual(p.lines().map((l) => l.dataset["line"]), home.view.home.map((l) => l.line));
assert.deepEqual(all(p, ".home-part").map((h) => h.textContent), ["heading/finished", "heading/still_waiting", "heading/lost"].map(word));
assert.equal(all(p, ".said, .home-part")[0]!.className.includes("home-part"), false, "a heading over the opener");

// a link followed while a scene is still to play lands after it
await through(p);
assert.equal(tab(p), "work", "control: with no link followed the work tab is up");
p = await page(["home/hard"]);
const link = all(p, ".way").find((w) => w.textContent === "the mill");
assert.ok(link, "no link to the place");
link.click();
await wait(80);
assert.ok(p.root.querySelector(".scene-screen"), "the scene didn't come first");
await through(p);
assert.ok(one(p, ".visit-page .screen-title").textContent.length > 0);
one(p, ".visit-page > .foot-bar > button").click();
await wait(5);
assert.equal(tab(p), "work", "back is on the page that was under it");

// a link to what has no page is plain text, and one to what has a page is not
const bookward: Shown = { ...home, view: { ...home.view, home: home.view.home.map((l) => (l.line === "xh3" ? { ...l, links: [{ to: "road" as const, id: "r1", words: "north shed" }] } : l)) } };
p = await page(["home/hard"], (s) => { s.open = () => Promise.resolve(bookward); });
const said = (line: string): FakeEl => one(p, `[data-line="${line}"]`);
assert.equal(said("xh3").querySelector("button"), null);
assert.ok(said("xh3").textContent.includes("The north shed has both its coats."));
assert.ok(said("xh5").querySelector("button"), "control: a link with a page is to tap");

// catching up says nothing for 1200 ms (SAID_AFTER_MS, shell/asitwas.ts), then how far it is
let release: (r: Reply) => void = () => undefined;
const replies: Promise<Reply>[] = [Promise.resolve(up), Promise.resolve(half), new Promise((done) => { release = done; })];
const opening = page(["home/hard"], (s) => { s.open = () => replies.shift()!; });
const away = (): string | undefined => fakeDocument.body.querySelector(".away-said")?.textContent;
await wait(1000);
assert.equal(away(), "");
await wait(400);
assert.equal(away(), SAID);
release(home);
p = await opening;
assert.equal(p.root.querySelector(".as-it-was"), null);

// an open question survives a catching-up answer (any new view asks for a new pick)
p = await page(["talk/hard"]);
p.server.open = () => new Promise(() => undefined);
const hard = payload<Shown>("talk/hard");
one(p, ".question-row").click();
one(p, "[data-answer]").click();
const question = one(p, ".question-screen");
p.held.take(up);
p.held.take(half);
await wait(BRIEF_MS + 50);
assert.ok(p.root.querySelector(".as-it-was"), "the town isn't up");
assert.equal(one(p, ".game").hidden, true);
p.held.take(hard);
assert.equal(p.root.querySelector(".as-it-was"), null);
assert.equal(one(p, ".question-screen"), question);
assert.equal(question.hidden, false);
assert.equal(p.root.querySelectorAll(".home-screen").length, 0, "the question was closed");

// and so does a mix not yet saved
const mixes = payload<Shown>("largest_mix");
p = await page(["largest_mix"]);
one(p, ".mix-entry button").click();
const shares = (): string[] => all(p, ".row-share").map((s) => String(Reflect.get(s, "value")));
const before = shares();
const step = all(p, "button").find((b) => b.textContent === "+");
assert.ok(step, "nothing to step a share with");
step.click();
const edited = shares();
assert.ok(edited.join() !== before.join(), "control: the step changed no share");
p.held.take(up);
await wait(BRIEF_MS + 50);
p.held.take(mixes);
assert.deepEqual(shares(), edited);

// a scene that ends while the server is catching up shows the town
p = await page(["home/hard"]);
p.main().click();   // past the coming home, on to the scene
await wait(80);
for (let i = 0; i < 20 && p.server.asked.length === 0; i++) { p.main().click(); await wait(5); }
assert.equal(p.server.asked[0]?.action.kind, "scene_shown");
p.held.take(up);
assert.equal(p.root.querySelector(".as-it-was"), null, "the scene was taken from under the player");
p.main().click();
await wait(BRIEF_MS + 50);
assert.ok(p.root.querySelector(".as-it-was"), "the town isn't up");

// the server is told it was shown when the player goes on from it, by the button or by a link, and not before
const heard = (): { page: Promise<Page>; told: (readonly string[])[] } => {
  const told: (readonly string[])[] = [];
  return { told, page: page(["home/hard"], (s) => { s.look = (r) => { if (r.talk_ids?.length) told.push(r.talk_ids); return Promise.resolve(); }; }) };
};
const homeLines = home.view.home.map((l) => l.line);
const byButton = heard();
p = await byButton.page;
const comings = (): (readonly string[])[] => byButton.told.filter((ids) => ids.some((id) => homeLines.includes(id)));
assert.deepEqual(comings(), [], "told before the player went on");
p.main().click();
await wait(5);
assert.deepEqual(comings(), [homeLines]);
const byLink = heard();
p = await byLink.page;
all(p, ".way").find((w) => w.textContent === "the mill")!.click();
await wait(5);
assert.deepEqual(byLink.told.filter((ids) => ids.some((id) => homeLines.includes(id))), [homeLines]);
