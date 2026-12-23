// The page's own words, by their ids in content/reset/sheets/ui-words-*.jsonl, with `heading/` before a heading's
// id and `many/` before an item's for its plural. The server sends the ones a view needs (own_words).
import type { Wire } from "../../api/reset";

/** Every one the page asks for. test/reset/words.test.ts holds them to the sheets. */
export const WORDS = [
  "next", "show_rest", "go_on", "struck", "gained", "spent", "telling", "journal", "night", "morning", "day", "dusk",
  "tab_work", "tab_town", "heading/new", "heading/under_way", "heading/could_start", "heading/stages", "new", "changed",
  "ready_in", "out_until", "waiting_for", "short_of", "answer_cost", "answer_free", "stage_of", "stage_done", "stage_next", "stage_later",
  "price_now", "price_after", "amount", "store_full", "wasted", "goal_in", "goal_never", "goal_limited",
  "work_empty", "start", "stop", "hours", "many/hours",
  "back", "save", "save_new", "add", "undo", "less_share", "more_share", "type_share", "draft", "idle", "now", "after", "makes",
  "makes_none", "your_day", "day_of", "claims", "over", "free_people", "jobs_waiting", "per_hour", "fills", "empties", "steady",
  "store_empty", "full", "retired", "retired_mix", "heading/stores", "heading/people", "change", "more", "less",
] as const;
export type WordId = (typeof WORDS)[number];

/** The word, with each {blank} filled. One that is missing, or a blank with nothing for it, is a fault and says so. */
export function wordIn(view: Wire["View"], id: WordId, blanks: Record<string, string> = {}): string {
  const found = view.own_words.find((w) => w.word === id);
  if (!found) throw new Error(`the view has no word ${id}`);
  return found.text.replace(/\{(\w+)\}/g, (_, name: string) => {
    const said = blanks[name];
    if (said === undefined) throw new Error(`nothing fills {${name}} in the word ${id}`);
    return said;
  });
}
