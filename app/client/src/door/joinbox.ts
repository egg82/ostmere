// What a join from the released front page asks and shows (index.html #join-ask, #join-left). Nothing of this browser's
// game goes with it, and none is left behind, until the player answers: the first send is always a plain one.
import type { GameApi } from "../api/api";
import type { JoinWay, KeptGames } from "../api/types";
import { joinWith, type Refused } from "../game/account/joining";
import type { Send } from "./have";

/** What the page puts away while it asks, or shows the words. */
const AWAY = ["begin", "keep", "have", "sub"];

const by = (id: string): HTMLElement => {
  const node = document.getElementById(id);
  if (!node) throw new Error(`index.html has no #${id}`);
  return node;
};

export function joinBox(api: GameApi): Send {
  let asked: { typed: string; say: (refused: Refused | null) => void } | null = null;
  let before: [HTMLElement, boolean][] = [];
  const answers = ["join-yes", "join-no", "join-over", "join-stay"].map((id) => by(id) as HTMLButtonElement);
  const putAway = (): void => {
    before = AWAY.map((id) => [by(id), by(id).hidden]);
    for (const [node] of before) node.hidden = true;
  };
  const back = (): void => {
    by("join-ask").hidden = true;
    for (const [node, hidden] of before) node.hidden = hidden;
    before = [];
    asked = null;
  };

  const question = (both: boolean, wordsReplaced: boolean): void => {
    putAway();
    by("join-ask-bring").hidden = by("join-yes").hidden = by("join-no").hidden = both;
    by("join-ask-words").hidden = both || !wordsReplaced;
    by("join-ask-both").hidden = by("join-over").hidden = by("join-stay").hidden = !both;
    for (const b of answers) b.disabled = false;
    by("join-ask").hidden = false;
    by("join-ask").focus();   // the question, not a button: a second Enter from the code box answers nothing
  };

  const left = (kept: KeptGames): void => {
    by("join-ask").hidden = true;
    by("join-left-new").hidden = by("join-left-words").hidden = kept.words === null;
    by("join-left-had").hidden = kept.words !== null;
    by("join-left-words").textContent = kept.words ?? "";
    by("join-left").hidden = false;
    by("join-left").focus();
  };

  const send = async (way: JoinWay): Promise<void> => {
    if (!asked) return;
    const { typed, say } = asked;
    const refused = await joinWith(api, typed, way, undefined, left);
    if (refused === null) return;
    back();
    // the server's "full" is, here, two games: old saves never stop a join once the new game is released
    if (refused.why === "ask" || refused.why === "full") {
      asked = { typed, say };
      question(refused.why === "full", refused.wordsReplaced);
    } else say(refused);
  };

  for (const [id, way] of [["join-yes", "move"], ["join-over", "keep"]] as const) {
    by(id).addEventListener("click", () => {
      for (const b of answers) b.disabled = true;
      void send(way);
    });
  }
  by("join-no").addEventListener("click", back);
  by("join-stay").addEventListener("click", back);
  by("join-left-go").addEventListener("click", () => location.reload());

  return (typed, say) => {
    if (asked) return;
    asked = { typed, say };
    void send("plain");
  };
}
