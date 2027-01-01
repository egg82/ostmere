// The top of the opening's work page says whichever came last: a scene's line or what jobs said (ruling 559).
import assert from "node:assert/strict";
import type { Wire } from "../../../src/api/reset";
import { changed, page, payload, type Page } from "../page";

type View = Wire["View"];
type Line = Wire["Line"];
const base = payload<Wire["Shown"]>("first_day").view;
const line = (id: string, more: Partial<Line> = {}): Line =>
  ({ voice: "telling", person: null, name: null, face: null, struck: false, tap: null, links: [], leads: null, line: id, text: `said ${id}`, ...more });
const ended = (id: string, replaced: boolean): Wire["Ended"] => ({ card: "c1", name: "the job", result: null, lines: [line(id)], hurts: [], brought: [], left_undone: false, replaced, at: 0, unheard: false });
const at = (more: Partial<View>): View => ({ ...base, opened: { open_parts: [], open_skills: [] }, scene: null, ended: [], top_line: null, stood: [], ...more });
const up = (v: View): Promise<Page> => page(["first_day"], (s) => { const { open } = s; s.open = async () => changed(await open.call(s), () => v); });
const room = (p: Page) => p.root.querySelector(".strip")!;
/** What the strip reads out as it comes: all it says but what a scene's own screen has read. */
const read = (p: Page): string => room(p).querySelectorAll("[role]").find((n) => n.getAttribute("role") === "log")!.children.filter((n) => n.getAttribute("aria-live") !== "off").map((n) => n.textContent).join(" ");

let p = await up(at({}));
assert.equal(room(p).hidden, false, "the room is kept before anything is said, so that no card moves");

p = await up(at({ ended: [ended("old", true), ended("new", false)] }));
assert.ok(/said new/.test(read(p)));
assert.ok(!/said old/.test(room(p).textContent));

const person = line("scene", { voice: "person", person: "p1", name: "Ann" });
p = await up(at({ ended: [ended("old", true), ended("card", false)], top_line: person }));
assert.ok(/Ann.*said scene/.test(room(p).textContent));
assert.ok(room(p).querySelector(".face"), "with the face of whoever says it");
assert.ok(/said card.*said scene/.test(room(p).textContent), "the line came last");
assert.ok(!/said scene/.test(read(p)), "heard on the scene's own screen, not read out again");

p = await up(at({ top_line: line("scene") }));
assert.equal(room(p).querySelector(".face"), null, "telling has no face");
assert.equal(room(p).querySelector(".name"), null, "nor a name");

p = await up(at({ stood: [line("a"), line("b"), line("scene")], ended: [ended("card", false)], top_line: line("scene") }));
assert.ok(/said a.*said b.*said scene.*said card/.test(room(p).textContent), "what had stood before the load is there again, oldest first, under what is new");
assert.equal(room(p).textContent.split("said scene").length, 2, "a line that is also the scene's last stands once");
assert.ok(!/said [ab]/.test(read(p)), "and none of it is read out again");

p = await up(at({ opened: null, top_line: person }));
assert.equal(room(p).hidden, true, "after the opening there is no such place");
