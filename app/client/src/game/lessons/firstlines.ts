// The first-show lines (game/lessons/lessons.ts): one read-only line each, the first time a thing shows, on the thing
// itself: the wait line's "something new" and "further on" titles (ui/story/waitline.ts marks it), and the tired chip
// (ui/story/chipnode.ts marks it). Each is kept once read, like any lesson.
import type { Lesson } from "./lessons";
import { UI } from "../page/text";

export const WAIT_NEW = "wait_new";
export const WAIT_LATER = "wait_later";
export const TIRED = "tired";

/** The chip the tired line is taught on. */
export const TIRED_CHIP = "tired";

const one = (id: string, trigger: string, line: string): Lesson => ({
  id, may: () => true, trigger, steps: [{ target: () => trigger, line: (c) => c.text.get(line), ends: "read" }],
});

export const FIRST_LINES: readonly Lesson[] = [
  one(WAIT_NEW, `[data-teach="wait-new"]`, UI.lessonWaitNew),
  one(WAIT_LATER, `[data-teach="wait-later"]`, UI.lessonWaitLater),
  one(TIRED, `[data-teach="tired"]`, UI.lessonTired),
];
