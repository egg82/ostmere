// The Book on a wide page (SC51, SC73): where its page would be under 22rem beside its lists, the parts are one row over it, as
// on a phone. The Book's own box decides, at any text size. Layout, which fake-dom cannot draw, so this reads the rules.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const css = readFileSync("src/reset/css/book.css", "utf8");
/** The rules of the block that opens with `head`, to the brace that closes it at its own indent. */
const block = (head: string, indent: string): string => {
  const found = new RegExp(`^${indent}${head.replace(/[().]/g, "\\$&")} \\{\\n([\\s\\S]*?)^${indent}\\}`, "m").exec(css);
  assert.ok(found, `no ${head}`);
  return found[1]!;
};

assert.match(css, /^\.book-screen \{ container: book \/ inline-size; \}$/m, "the Book's box is what is measured");

// the row, for every page whose Book is that narrow: a phone's, and a wide page's
const row = block("@container book (max-width: 51rem)", "");
assert.match(row, /^ {2}\.bf-parts \{[^}]*display: flex;[^}]*flex-wrap: wrap;/m);
assert.match(row, /^ {2}\.bf-side > \.screen-title \{[^}]*clip-path: inset\(50%\)/m);

// the column of parts, only where there is room for it
const column = block("@container book not (max-width: 51rem)", "  ");
assert.match(column, /^ {4}\.bf-parts \{ display: grid; \}$/m);

// on a wide page the row is over the lists and the page, with "Next new" at its end
const wide = block("@container book (max-width: 51rem)", "  ");
assert.match(wide, /^ {4}\.bf\.three \{ grid-template-columns: 15\.3rem minmax\(0, 1fr\) auto; \}$/m, "the faces and the page share the width");
assert.match(wide, /^ {4}\.bf-side \{ grid-area: 1 \/ 1 \/ 2 \/ -2; \}$/m);
assert.match(wide, /^ {4}\.bf-next \{ grid-area: 1 \/ -2;/m);
