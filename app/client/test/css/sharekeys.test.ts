// The keys of a share: Take out goes under the shares where it doesn't fit beside them, and no key's words wrap (SC38).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const css = readFileSync("src/reset/css/mixes.css", "utf8") + readFileSync("src/reset/css/work.css", "utf8");
assert.ok(/^\.mt-keys \{ display: flex; flex-wrap: wrap;/m.test(css), "a row that can break");
assert.ok(/^\.mt-keys > button \{ flex: 1 1 0; min-width: min\([\d.]+rem, 1\d%\);[^}]*white-space: nowrap;/m.test(css), "a share's width doesn't go by what is in it, and five fit in a line at every text size");
assert.ok(/^\.card-ask > \.mt-keys > button > span:not\(\[hidden\]\) \{[^}]*white-space: normal;/m.test(css), "a long time stays inside its key");
assert.ok(/^\.mt-keys > \.key-out \{ flex: none;/m.test(css), "Take out keeps the width of its word");
assert.ok(/^\.mt-keys:has\(> \.key-out:not\(\[hidden\]\)\) > button:nth-last-child\(2\) \{ margin-right: \.75rem; \}$/m.test(css), "set apart where it stands beside them");
assert.ok(!/\.mt-keys[^{]*\{[^}]*grid-/.test(css), "no columns that would squeeze it");
assert.ok(/^\.mt-set \{ flex: none; display: flex;(?![^}]*wrap)[^}]*\}/m.test(css), "minus, the percent and plus go to a line of their own together");
