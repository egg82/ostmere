// The page's own words, by their ids in content/reset/sheets/ui-words-*.jsonl. The server sends the ones a view needs (own_words).
import type { Wire } from "../../api/reset";

/** Every one the page asks for. test/reset/words.test.ts holds them to the sheets. */
export const WORDS = [
  "next", "show_rest", "go_on", "struck", "gained", "spent", "telling", "journal", "night", "morning", "day", "dusk",
  "waiting", "asked_by", "answer", "confirm", "back", "change_answer", "can_leave", "can_leave_soon", "answer_cost", "answer_free", "have",
  "short_of", "answered", "change_until", "change_costs", "change_free", "waiting_empty", "changed", "dismiss", "new",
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
