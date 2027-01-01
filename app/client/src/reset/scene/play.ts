// What plays next, and how far one press takes it. Pure.
import type { Wire } from "../../api/reset";
import { gains, type Gain } from "../shell/amounts";
import type { WordId } from "../shell/words";

type Line = Wire["Line"];
type View = Wire["View"];
type Ended = Wire["Ended"];

/** A line, with what the trip it ends brought under it. */
export type Said = Line & { readonly brought?: readonly Gain[] };

/** What a job said as it ended, what it brought under the last of it. */
export function wordsOf(view: View, e: Ended): readonly Said[] {
  const brought = gains(view.stores, e.brought);
  return brought.length === 0 ? e.lines : e.lines.map((l, i) => i === e.lines.length - 1 ? { ...l, brought } : l);
}

/** The heading over each part of the coming home. The opener has none. */
const PART_HEADS: Partial<Record<Wire["HomePart"], WordId>> = { finished: "heading/finished", waiting: "heading/still_waiting", lost: "heading/lost" };

type Fits = (ends: readonly Ended[]) => boolean;

export interface Play {
  readonly key: string;
  /** All its lines come at once, and what they name can be gone to: the coming home, which is looked over and not played. */
  readonly whole: boolean;
  /** How many of its lines come at once at its start. */
  readonly first: number;
  /** What its end is reported by. Null: the coming home, which isn't a scene of its own. */
  readonly sceneId: string | null;
  readonly lines: readonly Line[];
  /** The headings, each under the id of the line it stands over. */
  readonly heads: ReadonlyMap<string, WordId>;
  readonly picture: Wire["Picture"] | null;
  readonly moved: readonly Wire["Amount"][];
  /** The jobs whose words are in it, by `endKey`. */
  readonly ends: readonly string[];
  /** The lines the server is told the page has shown: as the player goes on, or those before a scene's own as they come. A scene's end is reported by itself. */
  readonly heard: readonly string[];
  /** The server has more to tell once it hears of this one's end. */
  readonly more: boolean;
}

/** The coming home, then what finished jobs said and the scene, less what the player has gone past. They come in the order they happened: every
 * job in the view ended before the scene or as it came, and the server sends the later ones once it is read. A job's words are told here when the
 * strip can't hold them (`fits`) together with those of the jobs that ended after it, which would push them out unread, or when a scene is about
 * to cover the strip and they haven't `stood` in it. Those of the scene's own instant are then the first lines of its screen. A scene with no
 * lines never opens. */
export function playOf(view: View, past: ReadonlySet<string>, fits: Fits, stood: (e: Ended) => boolean = () => false): Play | null {
  const own = ownScreen(view, past, fits);
  if (own) return own;
  const { scene } = view;
  if (!scene || !toCome(scene, past)) return null;
  const before = owedBy(view, past).filter((e) => !stood(e)), earlier = before.filter((e) => e.at !== scene.at);
  if (earlier.length > 0) return endsPlay(view, earlier, true);
  const words = before.flatMap((e) => wordsOf(view, e));
  return { ...scenePlay(scene), lines: [...words, ...scene.lines], first: words.length + 1, ends: before.map(endKey), heard: idsOf(words) };
}

/** The scene that is next, when it is one or two lines that the strip holds together, nothing to tap, told where `drawing` is, the picture that is up (SC5).
 * One with more to tell after it isn't: the server sends that as soon as it hears of the scene, and it could cover the strip or push the lines out unread. */
export function shortScene(view: View, past: ReadonlySet<string>, drawing: string | null, holds: (lines: readonly Line[]) => boolean): Play | null {
  const { scene } = view;
  if (!scene || !toCome(scene, past) || ownScreen(view, past, (ends) => holds(ends.flatMap((e) => wordsOf(view, e))))) return null;
  if (scene.more || scene.lines.length > 2 || scene.lines.some((l) => l.tap !== null)) return null;
  const here = scene.picture === null || scene.picture.drawing === drawing;
  return here && holds(scene.lines) ? scenePlay(scene) : null;
}

/** What has a screen to itself before any scene: the coming home, and the words that the strip can't hold. */
function ownScreen(view: View, past: ReadonlySet<string>, fits: Fits): Play | null {
  const home = `home ${view.home.map((l) => l.line).join(" ")}`;
  if (view.home.length > 0 && !past.has(home))
    return { key: home, whole: true, first: view.home.length, sceneId: null, lines: view.home, heads: headsOf(view.home), picture: view.picture, moved: [], ends: [], heard: idsOf(view.home), more: false };
  const end = tooLong(view, past, fits);
  return end ? endsPlay(view, [end], false) : null;
}

function endsPlay(view: View, ends: readonly Ended[], whole: boolean): Play {
  const lines = ends.flatMap((e) => wordsOf(view, e)), keys = ends.map(endKey);
  return { key: keys.join(" "), whole, first: whole ? lines.length : 1, sceneId: null, lines, heads: new Map(), picture: view.picture, moved: [], ends: keys, heard: idsOf(lines), more: false };
}

const toCome = (scene: Wire["Scene"], past: ReadonlySet<string>): boolean => scene.lines.length > 0 && !past.has(sceneKey(scene.scene_id));

const scenePlay = (scene: Wire["Scene"]): Play =>
  ({ key: sceneKey(scene.scene_id), whole: false, first: 1, sceneId: scene.scene_id, lines: scene.lines, heads: new Map(), picture: scene.picture, moved: scene.moved, ends: [], heard: [], more: scene.more });

/** The jobs whose words the server still owes the player, less those the player has gone past on a screen. */
export function owedBy(view: View, past: ReadonlySet<string>): Ended[] {
  return view.ended.filter((e) => e.unheard && e.lines.length > 0 && !past.has(endKey(e)));
}

/** What the player has gone past once they have gone on from `play`. */
export const pastWith = (past: ReadonlySet<string>, play: Play): Set<string> => new Set([...past, play.key, ...play.ends]);

const idsOf = (lines: readonly { line: string }[]): string[] => lines.map((l) => l.line);

/** The first job whose words need a scene. In the opening that is any with more than one line. */
function tooLong(view: View, past: ReadonlySet<string>, fits: Fits): Ended | undefined {
  const owed = owedBy(view, past);
  if (view.opened !== null) return owed.find((e) => e.lines.length > 1 || !fits([e]));
  return owed.some((_, i) => !fits(owed.slice(i))) ? owed[0] : undefined;
}

export function endKey(e: Ended): string {
  return `end ${e.card} ${e.at}`;
}

/** Over the first line of each part that has a heading. The lines come with each part's together. */
function headsOf(lines: View["home"]): Map<string, WordId> {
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
