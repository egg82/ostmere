// No blank and none of the sheets' example values is left in what the page says (SC47). It opens every payload there is and presses
// every button it finds, so a new payload or screen is covered without a line here.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { FakeEl } from "../fake-dom";
import { skipClock } from "../skip-clock";
import { filesIn, page, wait } from "./page";

const SHEETS = "../../content/reset/sheets";
const MOST_PRESSES = 400;

/** The page's own words, their blanks unnamed: the page fills these itself, so a phrase one of them shares with a line proves nothing. */
const own = filesIn(SHEETS, ".jsonl").filter((f) => f.startsWith("ui-words-")).flatMap((f) => readFileSync(`${SHEETS}/${f}`, "utf8").split("\n"))
  .filter(Boolean).map((r) => (JSON.parse(r) as { text: string }).text.replace(/\{\w+\}/g, "{}"));
assert.ok(own.length > 300);

/** Each blank with its example in it and the words around it: an example alone may be any short word. */
interface Line { text?: string; fills?: Record<string, unknown> }
function examples({ text = "", fills = {} }: Line): string[] {
  const example = (name: string): string | null => {
    const f = fills[name];
    return f && typeof f === "object" && "example" in f ? String(f.example) : null;
  };
  return Array.from(text.matchAll(/\{(\w+)\}/g)).flatMap((m) => {
    const said = example(m[1]!);
    if (said === null) return [];
    const before = text.slice(0, m.index).split("}").at(-1)!.slice(-16), after = text.slice(m.index + m[0].length).split("{")[0]!.slice(0, 16);
    return before.length + after.length < 8 || own.some((w) => w.includes(`${before}{}${after}`)) ? [] : [before + said + after];
  });
}
const left = filesIn(SHEETS, ".jsonl").flatMap((f) => readFileSync(`${SHEETS}/${f}`, "utf8").split("\n")).filter((r) => r.includes('"example"'))
  .flatMap((r) => examples(JSON.parse(r) as Line));
assert.ok(left.length > 4000, `${left.length} examples`);
// Looked for by their first eight letters, which each has (the words round it are that long): what is said is read once.
const starts = new Map<string, string[]>();
for (const x of left) starts.set(x.slice(0, 8), [...(starts.get(x.slice(0, 8)) ?? []), x]);
function heardIn(said: string): string[] {
  const out = new Set<string>();
  for (let i = 0; i + 8 <= said.length; i++) for (const x of starts.get(said.slice(i, i + 8)) ?? []) if (said.startsWith(x, i)) out.add(x);
  return [...out];
}
const faults = (said: string): string[] => [...(said.includes("{") ? said.match(/.{0,30}\{.{0,30}/g)! : []), ...heardIn(said)];

const SPOKEN = ["aria-label", "title", "alt", "placeholder", "aria-description"];
const says = (n: FakeEl): string[] => [n.textContent, ...n.querySelectorAll("*").flatMap((x) => SPOKEN.map((a) => x.getAttribute(a) ?? "")).filter(Boolean)];
const shown = (n: FakeEl): boolean => !n.disabled && !n.hidden && n.closest("[hidden]") === null && !hiddenAbove(n);
const hiddenAbove = (n: FakeEl): boolean => n.parent !== null && (n.parent.hidden || hiddenAbove(n.parent));

/** Everything the page says while every button on it is pressed once, and what goes on is pressed until nothing is new. */
async function said(name: string): Promise<{ text: string; presses: number }> {
  const p = await page([name]);
  const heard = new Set(says(p.root)), pressed = new Set<string>();
  let presses = 0, stale = 0;
  while (presses < MOST_PRESSES && stale < 3) {
    const buttons = p.root.querySelectorAll("button").filter(shown);
    const id = (b: FakeEl): string => `${b.className}|${b.textContent}|${JSON.stringify(b.dataset)}`;
    const next = buttons.find((b) => !pressed.has(id(b))) ?? buttons.find((b) => b.classList.contains("main-button"));
    if (!next) break;
    const known = pressed.has(id(next)), had = heard.size;
    pressed.add(id(next));
    next.click();
    await wait();
    for (const s of says(p.root)) heard.add(s);
    presses += 1;
    stale = known && heard.size === had ? stale + 1 : 0;
  }
  return { text: Array.from(heard).join("\n"), presses };
}

// it sees what it looks for
const [plain] = examples({ text: "They counted {n} brushes in the yard", fills: { n: { from: "brushes", example: "six" } } });
assert.equal(plain, "They counted six brushes in the ");
assert.equal(faults(`x ${left[0]!} y`).length > 0 && faults("You have {n} left").length === 1, true);
assert.deepEqual(faults("You have 6 left"), []);
assert.equal(heardIn(left.join("\n")).length, new Set(left).size);   // every one of them is found

const names = filesIn("fixtures/reset", ".json").map((f) => f.slice(0, -5));
assert.ok(names.length > 25);
let pressed = 0;
const stop = skipClock();
for (const name of names) {
  const { text, presses } = await said(name);
  assert.ok(presses < MOST_PRESSES, `${name} never ends`);
  assert.deepEqual(faults(text), [], name);
  pressed += presses;
}
stop();
assert.ok(pressed > names.length * 5, `only ${pressed} buttons were pressed`);
console.log(`unfilled: ${names.length} payloads, ${pressed} presses`);
