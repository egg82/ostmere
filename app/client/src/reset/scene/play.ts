// What plays next, and how far one press takes it. Pure.
import type { Wire } from "../../api/reset";
import type { WordId } from "../shell/words";

type Line = Wire["Line"];

/** The heading over each part of the coming home. The opener has none. */
const PART_HEADS: Partial<Record<Wire["HomePart"], WordId>> = { finished: "heading/finished", waiting: "heading/still_waiting", lost: "heading/lost" };

type Fits = (ends: readonly Wire["Ended"][]) => boolean;

export interface Play {
  readonly key: string;
  /** All its lines come at once, and what they name can be gone to: the coming home, which is looked over and not played. */
  readonly whole: boolean;
  /** What its end is reported by. Null: the coming home, which isn't a scene of its own. */
  readonly sceneId: string | null;
  readonly lines: readonly Line[];
  /** The headings, each under the id of the line it stands over. */
  readonly heads: ReadonlyMap<string, WordId>;
  readonly picture: Wire["Picture"] | null;
  readonly moved: readonly Wire["Amount"][];
  /** The lines the server is told the page has shown, once the player has gone on. A scene's end is reported by itself. */
  readonly heard: readonly string[];
}

/** The coming home, then what finished jobs said, then the scene, less what the player has gone past. A job's words are told here when
 * the strip can't hold them (`fits`) together with those of the jobs that ended after it, which would push them out unread. A scene with no lines never opens. */
export function playOf(view: Wire["View"], past: ReadonlySet<string>, fits: Fits): Play | null {
  const home = `home ${view.home.map((l) => l.line).join(" ")}`;
  if (view.home.length > 0 && !past.has(home)) return { key: home, whole: true, sceneId: null, lines: view.home, heads: headsOf(view.home), picture: view.picture, moved: [], heard: idsOf(view.home) };
  const end = tooLong(view, past, fits);
  if (end) return { key: endKey(end), whole: false, sceneId: null, lines: end.lines, heads: new Map(), picture: view.picture, moved: [], heard: idsOf(end.lines) };
  const { scene } = view;
  if (!scene || scene.lines.length === 0 || past.has(sceneKey(scene.scene_id))) return null;
  return { key: sceneKey(scene.scene_id), whole: false, sceneId: scene.scene_id, lines: scene.lines, heads: new Map(), picture: scene.picture, moved: scene.moved, heard: [] };
}

/** The scene that is next, when it is one or two lines that the strip holds together, nothing to tap, told where `drawing` is, the picture that is up (SC5). */
export function shortScene(view: Wire["View"], past: ReadonlySet<string>, drawing: string | null, holds: (lines: readonly Line[]) => boolean): Play | null {
  const play = playOf(view, past, (ends) => holds(ends.flatMap((e) => e.lines)));
  if (!play || play.sceneId === null || play.lines.length > 2 || play.lines.some((l) => l.tap !== null)) return null;
  const here = play.picture === null || play.picture.drawing === drawing;
  return here && holds(play.lines) ? play : null;
}

const idsOf = (lines: readonly { line: string }[]): string[] => lines.map((l) => l.line);

/** The first job whose words need a scene. In the opening that is any with more than one line. */
function tooLong(view: Wire["View"], past: ReadonlySet<string>, fits: Fits): Wire["Ended"] | undefined {
  const owed = view.ended.filter((e) => e.unheard && e.lines.length > 0 && !past.has(endKey(e)));
  if (view.opened !== null) return owed.find((e) => e.lines.length > 1 || !fits([e]));
  return owed.some((_, i) => !fits(owed.slice(i))) ? owed[0] : undefined;
}

export function endKey(e: Wire["Ended"]): string {
  return `end ${e.card} ${e.at}`;
}

/** Over the first line of each part that has a heading. The lines come with each part's together. */
function headsOf(lines: Wire["View"]["home"]): Map<string, WordId> {
  const out = new Map<string, WordId>();
  lines.forEach((l, i) => {
    const word = PART_HEADS[l.home_part];
    if (word && lines[i - 1]?.home_part !== l.home_part) out.set(l.line, word);
  });
  return out;
}

function sceneKey(id: string): string {
  return `scene ${id}`;
}

/** How many lines are on screen after "Show the rest", from `shown` of them: all, or as far as the next line that waits. */
export function restOf(lines: readonly Line[], shown: number): number {
  const stop = lines.findIndex((l, i) => i >= shown && l.tap !== null);
  return stop < 0 ? lines.length : stop + 1;
}

/** Whether `line` is said by whoever said `before`, under the same name: the name isn't drawn again. */
export function sameVoice(line: Line, before: Line | undefined): boolean {
  return before !== undefined && before.voice === line.voice && before.person === line.person && before.name === line.name;
}
