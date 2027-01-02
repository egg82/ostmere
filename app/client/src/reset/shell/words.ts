// The page's own words, by their ids in content/reset/sheets/ui-words-*.jsonl, with `heading/` before a heading's
// id, `wait/` before a wait's, and `many/` before an item's for its plural. The server sends the ones a view needs (own_words).
import type { Wire } from "../../api/reset";

/** Every one the page asks for. test/reset/words.test.ts holds them to the sheets. */
export const WORDS = [
  "settings", "heading/reading", "text_size", "size_normal", "size_large", "size_larger", "by_hand", "by_type", "motion", "next", "show_rest", "scene_close", "struck", "gained", "spent", "telling", "journal", "night", "morning", "day", "dusk",
  "heading/waiting", "heading/happened", "asked_by", "answer", "confirm", "back", "change_answer", "can_leave", "can_leave_soon", "have",
  "short_of", "waiting_empty", "changed", "dismiss", "new_entry",
  "tab_work", "tab_stores", "tab_town", "tab_map", "tab_book", "heading/here", "heading/stores_here", "heading/work_here", "heading/others_jobs",
  "heading/decided_here", "heading/way_there", "heading/past_here", "nobody_here", "heading/new", "heading/under_way", "heading/projects",
  "ready_in", "enough_in", "goes_in", "out_until", "waiting_for", "wait/store", "wait/have", "stage_of", "stage_done", "stage_next",
  "price_now", "price_after", "amount", "store_full", "wasted", "hands_wasted", "goal_in", "goal_never", "goal_beyond", "goal_about",
  "work_empty", "start", "stop", "hours", "many/hours",
  "coming_new", "coming_later", "heading/goal", "heading/season", "heading/rate_of", "season_next", "season_next_one", "season_open", "rate_none", "wasted_here", "stores_more", "not_counted", "catching_up",
  "need_met", "stage_new", "moved_on", "ask_gone", "cant_now", "hands_busy", "hands_left", "laid_by", "no_answer", "try_again", "goes_on_here", "asked_by_many",
  "heading/who_can_go", "send", "send_one", "go", "least_most", "need_more_people", "party_full", "nobody_going", "if_nobody", "and_others", "and_others_one", "only_others", "only_others_one",
  "waits_sent", "odds", "odds_unknown", "odds_none", "odds_sure", "party_cold", "result", "hurt", "hurt_open", "hurt_short", "full_day", "meals", "many/meals",
  "save", "save_new", "copy_use", "copy_use_tip", "add", "undo", "share_evenly", "less_share", "more_share", "type_share", "draft", "idle", "off_short", "now", "after", "makes",
  "makes_none", "your_day", "day_of", "day_of_crew", "claims", "over", "free_people", "jobs_waiting", "per_hour", "fills", "empties", "steady",
  "store_empty", "drain_fed", "drain_low", "drain_out", "drain_eating", "full", "retired", "retired_heir", "ran_out", "ran_out_all", "job_over", "away_home", "home_in", "starts_in", "picked_next", "picked_hours", "picked_row", "queue_ready", "picked_gone", "stopped_edit", "stopped_add", "stopped_save", "heading/stores", "heading/people", "more", "less",
  "mix_moved", "keep_mine", "use_saved", "mix_users", "mix_finished", "mix_finished_idle", "time_rests", "heading/an_hour", "heading/which_mix",
  "heading/name_mix", "delete_mix", "delete_mix_sure", "delete_town_mix", "heading/who_is_on", "heading/day_now", "new_mix", "town_mix", "town_open", "first_mix", "mix_after", "delete_mix_ruled", "delete_yes", "delete_no", "sound_on", "sound_off", "nobody_on",
  "heading/finished", "heading/still_waiting", "heading/lost",
  "heading/book", "heading/done_cards", "heading/done_finished", "heading/long_work", "heading/talked", "heading/notes", "notes_empty", "journal_empty", "people_empty", "happened_empty",
  "book_next_new", "book_days", "heading/asked", "day_all", "heading/journal_pages", "heading/waiting_part",
  "heading/next_raid", "raid_where", "raid_takes", "raid_guard", "raid_unguarded", "raid_cost",
  "heading/rim", "arrived", "on_road", "bar_need", "bar_says", "bar_says_you", "bar_adds", "first_short", "none_short",
  "rules", "rule_under", "rule_over", "rule_else", "rule_passed", "rule_lacks", "rule_need_over", "rule_store_over", "rule_job_over", "rule_on", "rule_on_at", "with_crew", "mix_by_rule", "run_by_rule", "rule_behind", "rule_after", "rule_after_n", "rule_not", "rule_now", "rule_now_of", "heading/rule_needs", "heading/rule_seasons", "heading/rule_mixes", "heading/rule_fit", "heading/rule_jobs", "delete_rule", "heading/rule_when", "heading/rule_until", "heading/rule_and", "rule_and_none",
  "new_rule", "rules_full", "heading/need_why", "need_ends", "heading/need_helps", "heading/need_rule", "heading/rule_run", "rule_reaches", "rule_falls",
  "edit", "heading/queue", "queue_until", "queue_store", "queue_share", "queue_skill", "kept_for", "held_for", "queue_out", "queue_place", "queue_times", "rule_up", "rule_down", "row_handle", "when_ready", "times_done",
  "close",
  "level", "skill_from", "pin", "unpin", "new_town_mix", "town_nobody", "heading/own_mixes", "people_find", "does_not", "does_slower", "does_faster", "somebody_idle", "hands_idle",
  "share_out", "share_ask", "nobody_row", "add_job", "jobs_hour", "mix_more", "share_was", "mix_on_now", "mix_draft", "other_stores",
  "turn_on", "turn_off", "level_music", "level_ambience", "level_buttons", "level_now", "music_plays", "music_seldom", "music_sometimes", "music_often", "sound", "sound_muted", "unsent", "not_here", "reminders_set_hours", "reminders_to", "code_how", "code_once", "code_left", "words_why", "words_make_short", "words_replace", "words_replace_costs", "words_once",
  "heading/order_all", "order_who", "order_who=hand", "order_who=rested", "order_who=best", "order_twice", "order_twice=off", "order_twice=on",
  "order_me", "order_me=never", "order_me=dark", "order_me=any", "order_nobody", "order_last", "order_you",
  "ask_keep", "devices_signs_out", "devices_signs_out_this",
  "heading/every_day", "share_through", "mix_change", "jobs_more", "many/jobs_more",
  "feedback_open", "feedback_prompt", "feedback_note", "feedback_send", "feedback_thanks", "feedback_later",
  "devices_open", "code_gone", "code_new", "make_limited", "heading/words_heading", "heading/credits", "credits_art", "link_words/credits_art", "link/credits_art", "credits_stains", "credits_lead",
  "words_save", "words_copy", "words_copied", "words_copy_failed", "heading/devices_list_heading", "devices_list_this", "devices_list_seen", "devices_list_remove",
  "heading/reminders_heading", "reminders_story", "reminders_trip", "reminders_project", "reminders_hands", "reminders_needs", "reminders_five_said", "reminders_away", "reminders_h12", "reminders_h24", "reminders_h72", "reminders_h168", "heading/reminders_window", "reminders_from", "reminders_until", "reminders_any_time", "reminders_install", "reminders_denied", "reminders_failed",
] as const;
export type WordId = (typeof WORDS)[number];

/** The word, with each {blank} filled. One that is missing, or a blank with nothing for it, is a fault and says so. */
export function wordIn(view: Pick<Wire["View"], "own_words">, id: WordId, blanks: Record<string, string> = {}): string {
  const found = view.own_words.find((w) => w.word === id);
  if (!found) throw new Error(`the view has no word ${id}`);
  return found.text.replace(/\{(\w+)\}/g, (_, name: string) => {
    const said = blanks[name];
    if (said === undefined) throw new Error(`nothing fills {${name}} in the word ${id}`);
    return said;
  });
}
