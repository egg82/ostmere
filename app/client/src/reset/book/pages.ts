// Where a journal day is cut into the pages of a spread (SC73). Pure: it is given heights and answers with pages.

/** Sentences `from` up to `to` of a day's block: an entry, or what stands under them, which is one sentence. */
export interface Span {
  readonly block: number;
  readonly from: number;
  readonly to: number;
}

/** `sentences`: how many each block has. `tall`: the height of a page with these on it, the day's first page having its
 * title and sketch too. A page takes whole entries while they fit, an entry longer than what is left of an empty page is cut
 * between sentences, and a sentence longer than a page stands alone on one that grows. */
export function cut(sentences: readonly number[], tall: (spans: readonly Span[], first: boolean) => number, room: number): Span[][] {
  const pages: Span[][] = [];
  let page: Span[] = [];
  const fits = (span: Span): boolean => tall([...page, span], pages.length === 0) <= room;
  const turn = (): void => { pages.push(page); page = []; };
  sentences.forEach((count, block) => {
    const whole = { block, from: 0, to: count };
    if (fits(whole)) { page.push(whole); return; }
    if (page.length > 0 && tall([whole], false) <= room) { turn(); page.push(whole); return; }
    for (let from = 0; from < count;) {
      let to = from;
      while (to < count && fits({ block, from, to: to + 1 })) to++;
      if (to === from) {
        if (page.length > 0 || pages.length === 0) { turn(); continue; }
        to = from + 1;
      }
      page.push({ block, from, to });
      from = to;
      if (from < count) turn();
    }
  });
  if (page.length > 0 || pages.length === 0) pages.push(page);
  return pages;
}
