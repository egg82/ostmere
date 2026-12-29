// Where a journal day is cut into pages (SC73): between two entries, between two sentences where an entry is longer than the room
// left, with two lines of it on each side (804), and a sentence longer than a page stands alone. The heights are the test's: a line is 10.
import assert from "node:assert/strict";
import { cut, type Span } from "../../../src/reset/book/pages";

/** Pages as "block:from-to", with a title of 10 on the first. */
function pages(sentences: number[][], room: number): string[][] {
  const tall = (spans: readonly Span[], first: boolean): number =>
    spans.reduce((h, s) => h + sentences[s.block]!.slice(s.from, s.to).reduce((a, b) => a + b, 0), first ? 10 : 0);
  const lines = (s: Span): number => tall([s], false) / 10;
  return cut(sentences.map((s) => s.length), tall, room, lines).map((p) => p.map((s) => `${s.block}:${s.from}-${s.to}`));
}

assert.deepEqual(pages([[20], [30]], 100), [["0:0-1", "1:0-1"]], "a day of one page");
assert.deepEqual(pages([[40], [40], [30], [30], [40]], 100), [["0:0-1", "1:0-1"], ["2:0-1", "3:0-1", "4:0-1"]], "cut between entries");
assert.deepEqual(pages([[20], [30, 30, 30], [20]], 100), [["0:0-1", "1:0-2"], ["1:2-3", "2:0-1"]], "an entry longer than the room left is cut there");
assert.deepEqual(pages([[60], [10, 40], [20]], 100), [["0:0-1"], ["1:0-2", "2:0-1"]], "one line isn't left at the foot: the entry moves whole");
assert.deepEqual(pages([[40], [50, 10]], 100), [["0:0-1"], ["1:0-2"]], "nor carried over alone");
assert.deepEqual(pages([[30], [20, 30, 10, 10]], 100), [["0:0-1", "1:0-2"], ["1:2-4"]], "the cut is taken back until two lines go over");
assert.deepEqual(pages([[10, 90]], 100), [["0:0-1"], ["0:1-2"]], "page 1 has an entry even where the cut leaves one line");
assert.deepEqual(pages([[40], [90, 10, 20]], 100), [["0:0-1"], ["1:0-2"], ["1:2-3"]], "moved whole, and cut there as any long one");
assert.deepEqual(pages([[20], [50, 50, 50], [20]], 100), [["0:0-1", "1:0-1"], ["1:1-3"], ["2:0-1"]], "a longer one is cut between sentences");
assert.deepEqual(pages([[95]], 100), [[], ["0:0-1"]], "no sentence of it goes under the title");
assert.deepEqual(pages([[30, 30, 30, 20]], 100), [["0:0-3"], ["0:3-4"]], "the title takes room on the first page");
assert.deepEqual(pages([[20], [20, 150, 20]], 100), [["0:0-1", "1:0-1"], ["1:1-2"], ["1:2-3"]], "a sentence longer than a page stands alone");
assert.deepEqual(pages([], 100), [[]], "a day with no words has its page");
