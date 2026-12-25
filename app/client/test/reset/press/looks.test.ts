// Every control has a hover look, a pressed look and the focus ring. Headless Firefox reports no hover, so the rule is held on the
// css: a hover look only where there is a mouse, so that nothing stays lit after a tap.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";

interface Rule { file: string; selector: string; mouse: boolean }

function rulesOf(file: string): Rule[] {
  const css = readFileSync(`src/reset/css/${file}`, "utf8").replace(/\/\*[\s\S]*?\*\/|url\("[^"]*"\)/g, "");
  const rules: Rule[] = [], open: string[] = [];
  let from = 0;
  for (let i = 0; i < css.length; i++) {
    if (css[i] === "{") {
      const head = css.slice(from, i).trim();
      if (!head.startsWith("@")) rules.push({ file, selector: head, mouse: open.some((a) => a.includes("(hover: hover)")) });
      open.push(head);
      from = i + 1;
    } else if (css[i] === "}") { open.pop(); from = i + 1; }
    else if (css[i] === ";") from = i + 1;
  }
  return rules;
}

const rules = readdirSync("src/reset/css").filter((f) => f.endsWith(".css")).flatMap(rulesOf);
const hovers = rules.filter((r) => r.selector.includes(":hover"));
assert.ok(hovers.length > 10, "the reader finds the rules");
assert.deepEqual(hovers.filter((r) => !r.mouse).map((r) => `${r.file}: ${r.selector}`), [], "a hover look with no mouse to hold it");

const names = (selector: string, cls: string): boolean => new RegExp(`\\.${cls}(?![\\w-])`).test(selector);
const has = (cls: string, state: string): boolean => rules.some((r) => r.selector.includes(state) && names(r.selector, cls));
const CONTROLS = ["tab", "quiet-button", "sm-head", "sm-cell", "sm-unit", "sm-x", "tq-close", "way", "to-place", "skill-row", "place-row", "map-name",
  "sheet-tab", "pick-button", "rule-close", "rule-unit", "choice", "card-more", "mt-tap", "rule-tap",
  "book-part", "book-row", "bf-day",
  "answer"];   // the card is what is pressed: its pick reaches over all of it
for (const state of [":hover", ":active", ":focus-visible"]) assert.deepEqual(CONTROLS.filter((c) => !has(c, state)), [], `no ${state} look`);
// a field takes the text cursor and a brighter edge, not the tint
for (const cls of ["people-search", "feedback-field", "ask-name", "row-share"]) {
  assert.ok(has(cls, ":hover"), `no hover look: ${cls}`);
}
