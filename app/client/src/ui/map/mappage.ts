// The Map tab (contract/town/map.txt, "MAP"; docs/decisions.md, "A world map"): the town and the places found so far on
// one sheet, north up, each an engraved stamp (the town's warm, the rest cool) with its name in clear space beside it, and
// the named places listed beside the sheet (under it on a phone), so no name needs a hover. A place a walk goes to lists
// each walk the player has under its name: the walk's card itself, the one the Tasks page leaves out (ui/cards/cards.ts
// draws it and `seat` hands it over), tapped and run there as anywhere, with its time, what it takes and its odds under it
// (game/book/mapwalks.ts); an unnamed place is listed by its walks. The tab shows once a place is revealed, and takes the
// dot for a place revealed or a walk listed while it is not open. The stamps' manifest is fetched when the tab first
// shows; the layout is game/book/maplayout.ts's, redrawn when the sheet's size changes. Only a walk's card sends anything.
import type { View } from "../../api/types";
import { frameOf, placeLabels, stampBoxes, type Box, type Cell, type Frame } from "../../game/book/maplayout";
import { HOME, labelKey, lastHeld, revealed, shownStamp, stampPicks, townStamp, type Stamp, type StampArt, type StampManifest } from "../../game/book/mapsheet";
import { walkLines, type WalkLine } from "../../game/book/mapwalks";
import { UI } from "../../game/page/text";
import { reportError } from "../../telemetry";
import { el } from "../dom";
import { markNew } from "../feedback/fresh";
import type { Part, PartContext } from "../part";

const STAMPS = "/assets/art/map/";
/** A cell's largest side, in root ems: a big screen shows more of the world, not bigger stamps. */
const MAX_CELL_EM = 6;
/** The room a spot with no art keeps for its label to sit beside. */
const UNDRAWN: StampArt = { src: "", w: 24, h: 24 };
/** How far out a label is tried from its stamp, in root ems, nearest first. */
const GAPS_EM = [0.3, 1, 2];

/** One spot on the sheet: the town (id HOME) or a revealed place. */
interface Spot { id: string; at: Cell; label: string; over: string | null; stamp: Stamp; cold: boolean }

export class MapPage implements Part {
  readonly root = el("section", "map-page");
  private readonly sheet = el("div", "map-sheet");
  private readonly stamps = el("div", "map-stamps");
  private readonly labels = el("div", "map-labels");
  private readonly list = el("ol", "map-list");
  private manifest: StampManifest | null = null;
  private loading = false;
  private reported = false;
  private readonly loaded = new Set<string>();
  private spots: Spot[] = [];
  /** Each revealed place's walks the player has, by place id. */
  private walks = new Map<string, WalkLine[]>();
  /** The cards listed under a place at the last update: one new since dots the tab. */
  private listed = new Set<string>();
  private marked: string | null = null;
  /** The ring round the marked place, and each spot's box from the last draw. */
  private readonly ring = el("i", "map-ring");
  private boxes = new Map<string, Box>();

  /** `tab`: the Map's tab (ui/tabs.ts); `seat`: a walk's card node, drawn by the Tasks page's cards (Cards.seat). */
  constructor(private readonly ctx: PartContext, private readonly tab: HTMLButtonElement,
    private readonly seat: (card: string) => HTMLElement | undefined) {
    this.stamps.setAttribute("aria-hidden", "true");
    this.labels.setAttribute("aria-hidden", "true");   // the list says the same, as text a reader reaches
    this.sheet.append(this.stamps, this.labels);
    const places = el("div", "map-places");
    places.append(el("h3", "map-heading", ctx.catalog.text.get(UI.mapHeading)), this.list);
    this.root.append(this.sheet, places);
    new ResizeObserver(() => this.draw()).observe(this.sheet);
  }

  update(view: View, prev: View | null): void {
    const { catalog } = this.ctx;
    const shown = revealed(catalog, view);
    this.tab.style.visibility = shown.length === 0 ? "hidden" : "";   // its room is kept: nothing moves when it comes
    if (shown.length === 0) { delete this.tab.dataset["teach"]; return; }
    this.tab.dataset["teach"] = "map";   // the map's lesson starts on it (game/lessons/lessons.ts)
    if (!this.loading) this.load();
    const cold = (changes: Parameters<typeof lastHeld>[2]): boolean => lastHeld(catalog, view, changes)?.cold ?? false;
    const spots: Spot[] = [{ id: HOME, at: { east: 0, north: 0 }, label: catalog.townTitle(view), over: null, stamp: townStamp(catalog, view), cold: cold(catalog.content.town_stamps) },
      ...shown.map((p) => { const key = labelKey(catalog, view, p); return { id: p.place, at: { east: p.east, north: p.north }, label: key ? catalog.text.get(key) : "", over: p.over, stamp: shownStamp(catalog, view, p), cold: cold(p.stamps) }; })];
    const walks = new Map(shown.map((p) => [p.place, walkLines(catalog, view, p)] as const).filter(([, w]) => w.length > 0));
    const listed = new Set([...walks.values()].flat().map((w) => w.card));
    const arrived = prev !== null && ([...listed].some((c) => !this.listed.has(c)) || revealed(catalog, prev).length < shown.length);
    if (arrived && this.root.hidden) markNew(this.tab, () => undefined);   // the tab clears it when shown (ui/tabs.ts)
    this.listed = listed;
    this.seatCards();
    const same = JSON.stringify(spots) === JSON.stringify(this.spots);
    if (same && JSON.stringify([...walks]) === JSON.stringify([...this.walks])) return;
    this.spots = spots;
    this.walks = walks;
    this.fillList();
    if (!same) this.draw();
  }

  tick(): void {
    if (this.root.hidden && this.marked !== null) this.mark(null);   // a mark lasts until the tab is left
  }

  private load(): void {
    this.loading = true;
    fetch(`${STAMPS}manifest.json`)
      .then((r) => (r.ok ? r.json() as Promise<StampManifest> : Promise.reject(new Error(`status ${r.status}`))))
      .then((m) => { this.manifest = m; this.draw(); })
      .catch((e: unknown) => this.report(`map stamps manifest failed to load: ${String(e)}`));
  }

  private report(message: string): void {
    if (this.reported) return;
    this.reported = true;
    reportError("error", message, "map");
  }

  /** The named spots and those a walk goes to, the town first, each a row whose tap marks its place on the sheet (named by
   * its walks when it has no name), then each of its walks: the card, seated by seatCards, over its terms. */
  private fillList(): void {
    this.list.replaceChildren(...this.spots.filter((s) => s.label || this.walks.has(s.id)).map((s) => {
      const row = el("li", "map-place");
      const walks = this.walks.get(s.id) ?? [];
      const pick = el("button", `map-row${s.id === HOME ? " home" : ""}${s.cold ? " cold" : ""}`);
      pick.append(s.label ? el("span", "map-name", s.label) : el("span", "map-walk-names", walks.map((w) => w.label).join(", ")));
      pick.type = "button";
      pick.dataset["place"] = s.id;
      pick.addEventListener("click", () => this.mark(this.marked === s.id ? null : s.id));
      row.append(pick);
      if (walks.length === 0) return row;
      const list = el("div", "map-walks");
      list.append(...walks.map((w) => {
        const walk = el("div", "map-walk");
        walk.dataset["card"] = w.card;
        walk.append(el("span", "map-walk-terms", [w.time, w.takes, w.risk].filter((x) => x).join(" · ")));
        return walk;
      }));
      row.append(list);
      return row;
    }));
    this.seatCards();
    this.mark(this.spots.some((s) => s.id === this.marked) ? this.marked : null);
  }

  /** Each walk's card at the head of its row, wherever the card panel last put it (a card it drew again is a new node). */
  private seatCards(): void {
    for (const walk of Array.from(this.list.querySelectorAll<HTMLElement>(".map-walk"))) {
      const node = this.seat(walk.dataset["card"] ?? "");
      if (node && node.parentElement !== walk) walk.prepend(node);
    }
  }

  private mark(id: string | null): void {
    this.marked = id;
    for (const n of Array.from(this.root.querySelectorAll<HTMLElement>("[data-place]"))) {
      const on = n.dataset["place"] === id;
      n.classList.toggle("marked", on);
      if (n.matches("button")) n.setAttribute("aria-pressed", String(on));
    }
    const box = id === null ? undefined : this.boxes.get(id);
    this.ring.hidden = !box;
    if (box) {
      const r = Math.max(box.w, box.h) / 2 + 6;
      this.ring.style.cssText = `left:${box.x + box.w / 2 - r}px;top:${box.y + box.h / 2 - r}px;width:${2 * r}px;height:${2 * r}px`;
    }
  }

  private draw(): void {
    const w = this.sheet.clientWidth, h = this.sheet.clientHeight;
    if (this.root.hidden || this.spots.length === 0 || !(w > 0) || !(h > 0)) return;
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
    const frame = frameOf(this.spots.map((s) => s.at), w, h, MAX_CELL_EM * rem);
    const boxes = this.drawStamps(frame);
    this.drawLabels(boxes, w, h, GAPS_EM.map((g) => g * rem));
    this.mark(this.marked);
  }

  /** Each spot's stamp (none until the manifest is in, or for a kind it has no art for), and the box its label sits
   * beside: the stamp's, else a small square on its cell. */
  private drawStamps(frame: Frame): Map<string, Box> {
    const { places, town_stamps } = this.ctx.catalog.content;
    const shown = new Map(this.spots.map((s) => [s.id, s.stamp] as const));
    const picks = this.manifest ? stampPicks(this.ctx.saveId(), places, this.manifest, shown, town_stamps.map((t) => t.kind)) : new Map();
    const boxes = stampBoxes(new Map(this.spots.map((s) => [s.id, { art: picks.get(s.id) ?? UNDRAWN, at: s.at, over: s.over }])), frame);
    const nodes: HTMLElement[] = [];
    for (const s of [...this.spots].sort((a, b) => Number(a.over !== null) - Number(b.over !== null))) {
      const art = picks.get(s.id), box = boxes.get(s.id)!;
      if (!art) continue;
      this.preload(art.src);
      if (s.over !== null) {   // a stamp on a stamp: its own patch of the ground beneath it keeps the two engravings apart
        const knock = el("i", "map-knock");
        const pad = Math.max(box.w, box.h) * 0.12;
        knock.style.cssText = `left:${box.x - pad}px;top:${box.y - pad}px;width:${box.w + 2 * pad}px;height:${box.h + 2 * pad}px`;
        nodes.push(knock);
      }
      const node = el("i", `map-stamp${s.id === HOME ? " home" : ""}${s.cold ? " cold" : ""}`);
      node.dataset["place"] = s.id;
      node.style.cssText = `left:${box.x}px;top:${box.y}px;width:${box.w}px;height:${box.h}px;--art:url("${STAMPS}${art.src}")`;
      nodes.push(node);
    }
    this.stamps.replaceChildren(...nodes, this.ring);
    this.boxes = boxes;
    return boxes;
  }

  /** A stamp is drawn as a CSS mask, which says nothing when its image fails: the image is fetched once beside it. */
  private preload(src: string): void {
    if (this.loaded.has(src)) return;
    this.loaded.add(src);
    const img = new Image();
    img.addEventListener("error", () => this.report(`map stamp failed to load: ${src}`));
    img.src = `${STAMPS}${src}`;
  }

  /** Each named spot's label, measured and then put beside its stamp in clear space, or left off the sheet. */
  private drawLabels(boxes: Map<string, Box>, w: number, h: number, gaps: number[]): void {
    const named = this.spots.filter((s) => s.label);
    const nodes = named.map((s) => {
      const node = el("span", s.id === HOME ? "map-label home" : "map-label", s.label);
      node.dataset["place"] = s.id;
      return node;
    });
    this.labels.replaceChildren(...nodes);
    const spots = placeLabels(named.map((s, i) => ({ id: s.id, beside: boxes.get(s.id)!, w: nodes[i]!.offsetWidth + 1, h: nodes[i]!.offsetHeight })),
      [...boxes.values()], w, h, gaps);
    named.forEach((s, i) => {
      const at = spots.get(s.id), node = nodes[i]!;
      node.hidden = !at;
      if (at) node.style.cssText = `left:${at.x}px;top:${at.y}px`;
    });
  }
}
