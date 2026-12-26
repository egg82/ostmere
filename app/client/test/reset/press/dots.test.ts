// The dots on a job's row are a cell of their own: 44 px wide, a hairline before it, in the row's text colour also on a flat row, and
// hover and press light that cell alone, the row's own light stopping at the hairline. The fake DOM lays nothing out, so this is held
// on the css.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const css = ["work", "lit"].map((f) => readFileSync(`src/reset/css/${f}.css`, "utf8").replace(/\/\*[\s\S]*?\*\//g, "")).join("");
const rules = [...css.matchAll(/([^{};]+)\{([^{}]*)\}/g)].map((m) => ({ selector: m[1]!.trim(), body: m[2]! }));
/** What the first rule of this selector that sets the property sets it to. */
const of = (selector: string, property: string): string | undefined => rules.filter((r) => r.selector === selector)
  .map((r) => new RegExp(`(?:^|;)\\s*${property}:\\s*([^;]+?)\\s*(?:;|$)`).exec(r.body)?.[1]).find((v) => v !== undefined);

// a column of 48, 4 of them the gap before the cell
assert.ok(of(".work-card", "grid-template-columns")!.endsWith(" 48px"));
assert.equal(of(".card-more", "margin-left"), "4px");
assert.equal(of(".card-more::after", "width"), "1px");
// the row's button stops before that column
assert.equal(of(".work-card > .card-tap", "grid-area"), "1 / 1 / 2 / 3");
assert.equal(of(".card-more", "grid-area"), "1 / 3");
// the row's colour, and no rule dims it
assert.equal(of(".card-more", "color"), "inherit");
const onDots = rules.filter((r) => /\.card-more(?!::before|::after)/.test(r.selector));
assert.deepEqual(onDots.filter((r) => r.selector !== ".card-more" && /(^|;)\s*(color|opacity):/.test(r.body)).map((r) => r.selector), []);
// its own light, and nothing round it takes a hover or a press for it
assert.ok(onDots.some((r) => r.selector.includes(":hover") && r.body.includes("background")), "a hover look");
assert.ok(onDots.some((r) => r.selector.includes(":active") && r.body.includes("background")), "a pressed look");
assert.deepEqual(rules.filter((r) => /\.work-card[^\s>,]*:(hover|active|has\([^)]*:(hover|active))/.test(r.selector)).map((r) => r.selector), []);

// "When ready" has a cell of its own as they do (SC23): the same gap after the row, so that no button lies on another (766)
assert.equal(of(".work-card > .card-queue", "margin"), "0 0 0 4px");
