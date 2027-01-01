// The press sounds (SC87): every button has the click and an opener, Back and Close none, unless sounds() says otherwise of it, as its own
// listener may while it is pressed. A press is heard at once or never: what isn't loaded by then stays silent.
import type { Wire } from "../../api/reset";
import type { Speaker } from "./speaker";

/** Either way of the recording's own pitch, and down from its own level. */
const PITCH = 0.04;
const LEVEL_DB = 3;
const PRESSABLE = "button, [role=\"button\"], [role=\"option\"], [role=\"tab\"]";
/** What a button that opens something, or goes to a page, already says of itself. */
const OPENER = "[aria-expanded], [aria-haspopup], [aria-current], [role=\"tab\"]";

/** Not in `data-`, by which shell/focus.ts knows a thing again. */
const said = new WeakMap<Element, string>();

/** `what`: the press it sounds, "silent" for what only opens. Null: the click. */
export function sounds(node: HTMLElement, what: Wire["Id"] | null): void {
  said.set(node, what ?? "press");
}

/** These open a page, a row or a tile. */
export function opens<T extends HTMLElement>(node: T, ...more: HTMLElement[]): T {
  for (const each of [node, ...more]) sounds(each, "silent");
  return node;
}

/** Back and Close, by their word or shown as a cross: the other half of opening. */
export const closes: typeof opens = opens;

export function presses(speaker: Speaker, draw: () => number) {
  let listed: Wire["Press"][] = [];
  const ready = new Set<string>();
  const play = (press: string): void => {
    const found = listed.find((p) => p.press === press);
    if (!found) return;
    const pitch = 1 + PITCH * (2 * draw() - 1), level = 10 ** (-LEVEL_DB * draw() / 20);
    for (const recording of found.recordings) if (ready.has(recording)) speaker.press(recording, pitch, level);
  };
  const pressable = (event: Event) => (event.target as Element).closest(PRESSABLE) as HTMLButtonElement | null;
  return {
    play,
    /** A new view's sounds are got ready, each once the first tap has let sound start. */
    list(now: Wire["Press"][]): void {
      listed = now;
      for (const recording of now.flatMap((p) => p.recordings)) {
        void speaker.load("press", recording).then((got) => { if (got) ready.add(recording); });
      }
    },
    /** Ahead of the button's own listener, which may grey it or name its sound. */
    hear(page: Pick<Document, "addEventListener">): void {
      page.addEventListener("click", (event) => {
        const hit = pressable(event);
        if (!hit) return;
        const greyed = hit.getAttribute("aria-disabled") === "true", opener = hit.matches(OPENER);
        setTimeout(() => {
          const says = greyed ? "refused" : said.get(hit) ?? (opener ? "silent" : "press");
          if (says !== "silent") play(says);
        });
      }, true);
      // a disabled button is given no click
      page.addEventListener("pointerup", (event) => {
        const hit = pressable(event);
        if (hit?.disabled && (said.get(hit) ?? (hit.matches(OPENER) ? "silent" : "press")) !== "silent") play("refused");
      }, true);
    },
  };
}
