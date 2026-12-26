// Where a journal day is cut into the pages of a spread (SC73). Pure: it is given heights and answers with pages.

/** The fewest lines of an entry that stand on either side of a cut (SC73). */
const LEAST = 2;

/** Sentences `from` up to `to` of a day's block: an entry, or what stands under them, which is one sentence. */
export interface Span {
  readonly block: number;
  readonly from: number;
  readonly to: number;
}

/** `sentences`: how many each block has. `tall`: the height of a page with these on it, the day's first page having its
 * title and sketch too. `lines`: how many lines of writing a span stands on. A page takes whole entries while they fit, and an
 * entry longer than what is left is cut between sentences with LEAST lines of it on each side. Where it can't be, it moves on
 * whole, unless the day's first page would then have none. A sentence longer than a page stands alone on one that grows. */
export function cut(sentences: readonly number[], tall: (spans: readonly Span[], first: boolean) => number, room: number,
  lines: (span: Span) => number): Span[][] {
  const pages: Span[][] = [];
  let page: Span[] = [];
  const fits = (span: Span): boolean => tall([...page, span], pages.length === 0) <= room;
  const turn = (): void => { pages.push(page); page = []; };
  const enough = (block: number, from: number, to: number): boolean => lines({ block, from, to }) >= LEAST;
  sentences.forEach((count, block) => {
    for (let from = 0; from < count;) {
      const rest = { block, from, to: count };
      if (fits(rest)) { page.push(rest); break; }
      let to = from;
      while (to + 1 < count && fits({ block, from, to: to + 1 })) to++;
      let at = to;
      while (at > from && !(enough(block, from, at) && enough(block, at, count))) at--;
      if (at === from) {
        if (page.length > 0 || pages.length === 0 && to === from) { turn(); continue; }
        at = Math.max(to, from + 1);
      }
      page.push({ block, from, to: at });
      from = at;
      if (from < count) turn();
    }
  });
  if (page.length > 0 || pages.length === 0) pages.push(page);
  return pages;
}
