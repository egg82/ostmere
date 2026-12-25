"""The page's own words: its buttons, headings and small states. The page can ask for any of them on any screen, so every view has them all.
client/src/reset/shell/words.ts is the same list, and test/reset/words.test.ts holds the two together through the payloads."""
from collections.abc import Mapping

from ...design.catalogue import Catalogue

OWN_WORDS: tuple[str, ...] = ("next", "show_rest", "go_on", "struck", "gained", "spent", "telling", "journal", "night", "morning", "day", "dusk",
             "heading/waiting", "asked_by", "answer", "confirm", "back", "change_answer", "can_leave", "can_leave_soon",
             "have", "short_of", "waiting_empty", "changed", "dismiss", "new_entry",
             "tab_work", "tab_town", "tab_map", "tab_book", "heading/here", "heading/stores_here", "heading/work_here",
             "heading/decided_here", "heading/way_there", "heading/past_here", "nobody_here", "heading/new", "heading/under_way", "heading/could_start",
             "ready_in", "out_until", "waiting_for", "wait/store", "wait/have", "stage_of", "stage_done", "stage_next",
             "price_now", "price_after", "amount", "store_full", "wasted", "goal_in", "goal_never", "goal_limited",
             "work_empty", "start", "stop", "hours", "many/hours",
             "need_met", "stage_new", "moved_on", "ask_gone", "cant_now", "no_answer", "try_again", "goes_on_here", "asked_by_many",
             "heading/who_can_go", "send", "send_one", "go", "least_most", "need_more_people", "party_full", "nobody_going", "if_nobody", "and_others", "and_others_one", "only_others", "only_others_one",
             "waits_sent", "odds", "odds_unknown", "odds_none", "odds_sure", "party_cold", "result", "hurt", "full_day", "meals", "many/meals",
             "save", "save_new", "add", "undo", "share_evenly", "less_share", "more_share", "type_share", "draft", "idle", "now", "after", "makes",
             "makes_none", "your_day", "day_of", "day_of_crew", "claims", "over", "free_people", "jobs_waiting", "per_hour", "fills", "empties", "steady",
             "store_empty", "full", "retired", "retired_mix", "heading/stores", "heading/people", "more", "less",
             "mix_moved", "keep_mine", "use_saved", "mix_users", "mix_finished", "mix_finished_idle", "time_rests", "heading/an_hour", "heading/which_mix",
             "heading/name_mix", "delete_mix", "delete_mix_sure", "new_mix", "first_mix", "mix_after", "delete_mix_ruled", "delete_yes", "delete_no",
             "heading/finished", "heading/still_waiting", "heading/lost",
             "heading/book", "heading/happened", "heading/done_cards", "heading/talked", "heading/notes", "notes_empty", "journal_empty", "people_empty", "happened_empty",
             "heading/next_raid", "raid_where", "raid_takes", "raid_guard", "raid_unguarded", "raid_cost",
             "heading/rim", "arrived", "on_road", "bar_need", "first_short", "none_short",
             "rules", "rule_under", "rule_over", "rule_else", "rule_passed", "rule_on", "rule_behind", "rule_now", "rule_now_of",
             "heading/rule_needs", "heading/rule_mixes", "heading/rule_jobs",
             "delete_rule", "rule_reaches", "rule_falls", "heading/rule_when", "heading/rule_until",
             "new_rule", "rules_full", "heading/rule_run",
             "coming_new", "coming_later", "heading/goal", "heading/season", "heading/rate_of", "season_next", "season_next_one", "season_open",
             "rate_none", "wood_out", "not_counted", "catching_up", "sound_on", "sound_off", "nobody_on",
             "edit", "hands", "heading/queue", "queue_until", "queue_store", "queue_share", "queue_skill", "queue_remove", "rule_up", "rule_down", "when_ready", "queued",
             "queue_plan", "stint_run", "stint_which", "stint_or_until", "mark_quarter", "mark_half", "mark_three_quarters", "close",
             "level", "skill_cards",
             "feedback_open", "feedback_prompt", "feedback_note", "feedback_send", "feedback_cancel", "feedback_thanks", "feedback_later",
             "devices_open", "heading/devices_heading", "code_lead", "code_note", "code_gone", "code_new", "make_limited", "heading/words_heading", "words_lead", "words_make", "words_remake", "words_replace_ask", "words_note",
             "words_save", "words_copy", "words_copied", "words_copy_failed", "heading/devices_list_heading", "devices_list_lead", "devices_list_this", "devices_list_seen", "devices_list_remove", "devices_list_remove_ask", "devices_list_remove_yes", "devices_list_remove_no",
             "settings", "heading/reminders_heading", "reminders_lead", "reminders_away_kind", "reminders_away_kind_said", "reminders_away", "reminders_h12", "reminders_h24", "reminders_h72", "reminders_h168", "heading/reminders_window", "reminders_from", "reminders_until", "reminders_window_said", "reminders_any_time", "reminders_is_on", "reminders_is_off", "reminders_unavailable", "reminders_install", "reminders_denied", "reminders_none", "reminders_failed",
             "more_tab", "turn_on", "turn_off", "sound", "sound_muted", "unsent", "not_here", "reminders_set_hours", "reminders_to", "code_how", "code_once", "code_left", "words_why", "words_make_short", "words_replace", "words_replace_costs", "words_once", "ask_keep", "devices_signs_out", "devices_signs_out_this",
             )
"""A heading is `heading/<id>` and a wait's word `wait/<id>`, since other words share their ids, and the plural of an item is `many/<id>`."""


def own_words(catalogue: Catalogue) -> Mapping[str, str]:
    """One that the sheets lack isn't there."""
    said: dict[str, str] = {}
    for s in catalogue.screens:
        if s.kind == "ui-words":
            kind, _, name = s.id.partition(":")
            said[f"{kind}/{name}" if kind in ("heading", "wait") else name] = str(s.fields["text"])
            if plural := s.fields.get("plural"):
                said[f"many/{name}"] = str(plural)
    return {word: said[word] for word in OWN_WORDS if word in said}
