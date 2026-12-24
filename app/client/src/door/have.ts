// What the front page does whichever game it leads to (src/begin.ts, door/door.ts): who this browser is, the two join
// boxes, and the line for a browser that can't keep a game.
import { retryable, type GameApi } from "../api/api";
import type { Me } from "../api/types";
import { joinWith, refusalLine, type Refused } from "../game/account/joining";
import { Text } from "../game/page/text";

/** index.html's #framed, with the link to the page's own address, opened in a tab of its own. */
export function showFramed(): void {
  const box = document.getElementById("framed");
  const link = document.getElementById("framed-link");
  if (!box || !(link instanceof HTMLAnchorElement)) return;
  link.href = location.origin + location.pathname;
  link.target = "_blank";
  link.rel = "noopener";
  box.hidden = false;
}

/** What a join box does with what was typed; `say` shows a refusal's line, or clears it. */
export type Send = (typed: string, say: (refused: Refused | null) => void) => void;

/** The front page's two join boxes (index.html #have); a join link's code opens the first, filled. */
export function wireHave(api: GameApi, join: string | null,
  send: Send = (typed, say) => { void joinWith(api, typed).then(say); }): void {
  const have = document.getElementById("have");
  if (!have) return;
  have.hidden = false;
  const line = document.getElementById("join-said");
  const say = (refused: Refused | null): void => {   // the same words as the game's sheet, from the content
    if (!line) return;
    line.hidden = true;
    if (refused === null) return;
    if (refused.why === "ask") { location.reload(); return; }   // this browser has games after all: open them, ask there
    void api.content().then((c) => refusalLine(new Text(c), c.transfer_code_s, refused.why, refused.max),
      () => line.dataset["away"] ?? "")
      .then((said) => { line.textContent = said; line.hidden = false; });
  };
  for (const [formId, inputId] of [["join-code-form", "join-code"], ["join-words-form", "join-words"]] as const) {
    const form = document.getElementById(formId);
    const input = document.getElementById(inputId);
    if (!(form instanceof HTMLFormElement) || !(input instanceof HTMLInputElement)) continue;
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const typed = input.value.trim();
      say(null);
      if (typed) send(typed, say);
    });
  }
  const code = document.getElementById("join-code");
  const box = document.getElementById("have-code");
  if (join !== null && code instanceof HTMLInputElement && box instanceof HTMLDetailsElement) {
    box.open = true;
    code.value = join;
    code.focus();
  }
}

/** GET /api/me, asked again while the server cannot answer (a deploy): a returning player must not be shown Begin
 * because the server was briefly away. Null when it answers something else (the front page then shows). */
export async function whoAmI(api: GameApi): Promise<Me | null> {
  for (let wait = 1000; ; wait = Math.min(wait * 2, 30000)) {
    try {
      return await api.me();
    } catch (e) {
      if (!retryable(e)) return null;
      await new Promise((r) => setTimeout(r, wait));
    }
  }
}
