// The Journal's bottom row on a phone (src/css/phone-frame.css): Close and Contents on one line, Prev, the place and Next on
// the next, so the row never needs more than the screen's width whatever a section is called. Layout is CSS, which fake-dom
// cannot draw, so this reads the rule and the classes the controls carry; the measured result is in the pull request's renders.
import { readFileSync } from "node:fs";
import { readGameCss } from "./gamecss";

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const css = readGameCss();
const phone = css.slice(css.indexOf("/* The phone frame"), css.indexOf("/* desktop (and a phone in landscape)"));
expect("the phone block was found", phone.length > 100, true);
const row = phone.match(/\.journal-sheet \.sheet-actions \{([^}]*)\}/)?.[1] ?? "";
expect("the row is a grid of three columns, not one flex line", /display: grid;/.test(row) && /grid-template-columns: auto 1fr auto;/.test(row), true);
expect("Contents and Next share the right column", /\.journal-sheet \.sheet-actions > :is\(\.journal-toc, \.journal-next\) \{ grid-column: 3; \}/.test(phone), true);
expect("the place sits in the middle one", /\.journal-place \{ grid-column: 2; justify-self: center; \}/.test(phone), true);

const nav = readFileSync("src/ui/book/journalnav.ts", "utf8");
expect("Contents carries its class", /readonly button = el\("button", "quiet journal-toc"\)/.test(nav), true);
expect("Next carries its class", /readonly next = el\("button", "quiet journal-next"\)/.test(nav), true);
