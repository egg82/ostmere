// "then {mix}" is a row of its own under the strip's controls (docs/research/design/a11y-audit.md, §4): in the controls'
// row it was squeezed to an ellipsis (to nothing on desktop) with its full wording only in `title`, which a phone never
// shows. Here the whole wording is the row's text, outside the row that shrinks, with no title carrying it.
import { install } from "../../fake-dom";
import { testContext } from "../../context";
import { fixtureStep } from "../../../fixtures/steps";
import { readGameCss } from "../../css/gamecss";
import { Hands } from "../../../src/ui/hands/hands";

install();

function expect(label: string, got: unknown, want: unknown): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) throw new Error(`${label}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

const { ctx } = testContext();
const view = fixtureStep("heldstint", 100).view;
const hands = new Hands(ctx);
hands.update(view);
hands.tick(100);

const then = hands.root.querySelector(".hands-then") as HTMLElement | null;
expect("the strip has a then row", then !== null && !then.hidden, true);
expect("it says the whole wording", then?.textContent, `then ${view.active_mix_id}`);
let inMeta = false;
for (let n = then?.parentElement ?? null; n; n = n.parentElement) if (n.className.split(" ").includes("hands-meta")) inMeta = true;
expect("it is not in the controls' row, where it gives way", inMeta, false);
expect("no title carries the wording", then?.title ?? "", "");

// The same class draws the town's "then {split}" lines (person page, group lines): none of them clips.
const css = readGameCss();
const rule = [...css.matchAll(/(?:^|\n)\.hands-then\s*\{([^}]*)\}/g)].map((m) => m[1] ?? "")[0] ?? "";
expect("the .hands-then rule exists to check", rule.includes("font-size"), true);
expect("it never clips to one line", /nowrap|text-overflow|overflow:\s*hidden/.test(rule), false);
