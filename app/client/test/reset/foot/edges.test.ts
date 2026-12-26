// On and Off of Sound's row, and what the row opens to, end on the edge of the three strips under Reading at every text size
// (SC79). Layout, which fake-dom cannot draw, so this reads the rules; the edges are measured in a browser.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const css = readFileSync("src/reset/css/foot.css", "utf8");
const rule = (selector: string): string => {
  const found = css.split("\n").find((line) => line.startsWith(`${selector} {`));
  assert.ok(found, `no ${selector}`);
  return found;
};

// Reading's strips end 1.1rem at size 1 from the sheet's edge, whatever the size; the row's own padding is min(1.1rem, 5vw)
assert.ok(rule(".sm-reading .sm-two").includes("margin-right: calc(1.1rem / var(--ts, 1) - 1.1rem);"));
assert.ok(rule(".sm-soundrow").includes("padding: 0 min(1.1rem, 5vw);"));
assert.ok(rule(".sm-soundrow > .sm-two, .sm-levels").includes("margin-right: calc(1.1rem / var(--ts, 1) - min(1.1rem, 5vw));"));
assert.ok(rule(".sm-plays > .sm-two").includes("margin-left: auto;"), "a strip on a line of its own ends there too");
