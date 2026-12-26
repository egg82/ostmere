// Where a journal day is cut into pages (SC73): between two entries, between two sentences where one entry is longer than a
// page, and a sentence longer than a page stands alone. The heights are the test's.
import assert from "node:assert/strict";
import { cut, type Span } from "../../../src/reset/book/pages";

/** Pages as "block:from-to", with a title of 10 on the first. */
function pages(sentences: number[][], room: number): string[][] {
  const tall = (spans: readonly Span[], first: boolean): number =>
    spans.reduce((h, s) => h + sentences[s.block]!.slice(s.from, s.to).reduce((a, b) => a + b, 0), first ? 10 : 0);
  return cut(sentences.map((s) => s.length), tall, room).map((p) => p.map((s) => `${s.block}:${s.from}-${s.to}`));
}

assert.deepEqual(pages([[20], [30]], 100), [["0:0-1", "1:0-1"]], "a day of one page");
assert.deepEqual(pages([[40], [40], [30], [30], [40]], 100), [["0:0-1", "1:0-1"], ["2:0-1", "3:0-1", "4:0-1"]], "cut between entries");
assert.deepEqual(pages([[20], [30, 30, 30], [20]], 100), [["0:0-1"], ["1:0-3"], ["2:0-1"]], "an entry that fits a page isn't split");
assert.deepEqual(pages([[20], [50, 50, 50], [20]], 100), [["0:0-1", "1:0-1"], ["1:1-3"], ["2:0-1"]], "a longer one is cut between sentences");
assert.deepEqual(pages([[95]], 100), [[], ["0:0-1"]], "no sentence of it goes under the title");
assert.deepEqual(pages([[30, 30, 30, 5]], 100), [["0:0-3"], ["0:3-4"]], "the title takes room on the first page");
assert.deepEqual(pages([[20], [20, 150, 20]], 100), [["0:0-1", "1:0-1"], ["1:1-2"], ["1:2-3"]], "a sentence longer than a page stands alone");
assert.deepEqual(pages([], 100), [[]], "a day with no words has its page");
