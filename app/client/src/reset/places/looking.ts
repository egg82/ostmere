// A place's picture to look about in (SC61) and to tap people in (SC60): all of an early town shows, as wide as
// today's page has it, and of a later one the part where something is happening, dragged to the rest. A wide page has room for all of either.
// A tap says who is there, by the button of each, and leads to the page in the Book of each who has one.
import type { Wire } from "../../api/reset";
import { el, keyed, setText } from "../../ui/dom";
import { wide } from "../frame/scroll";
import { face } from "../scene/face";
import { isWhole, scaleIn } from "../scene/cover";
import { lightWord, Pictured } from "../scene/picture";
import { partOpen } from "../shell/parts";
import type { ScreenContext, View } from "../shell/screen";
import { fill } from "./townsrow";

type Picture = Wire["Picture"];
type Figure = Picture["figures"][number];
interface Spot { x: number; y: number }

/** The least a thumb needs, and a figure's height in art pixels. */
const THUMB = 44;
const TALL = 56;
/** How far the mouse moves before it is a drag and not a tap. */
const DRAG = 5;

/** Who is under a point of the drawn picture (CSS px), where `scale` is CSS px to an art pixel. */
export function under(figures: readonly Figure[], scale: number, at: Spot): Figure[] {
  const tall = Math.max(THUMB, TALL * scale);
  return figures.filter((f) => Math.abs(f.x * scale - at.x) <= THUMB / 2 && at.y <= f.y * scale && at.y >= f.y * scale - tall);
}

export class Looking {
  readonly node = el("div", "looking");
  private readonly box = el("div", "looking-box");
  private readonly art = el("div", "looking-art");
  private readonly taps = el("div", "looking-taps");
  private readonly card = el("div", "who-card");
  private readonly picture: Pictured;
  private buttons = new Map<string, { node: HTMLButtonElement }>();
  private drawn: Picture | null = null;
  private view: View | null = null;
  private scale = 1;
  /** Where the player has dragged to. Null: where the picture has its focus. */
  private at: Spot | null = null;
  private focus = "";
  private chosen: string[] = [];
  private drag: { from: Spot; scroll: Spot; moved: boolean } | null = null;
  private dragged = false;
  constructor(private readonly ctx: ScreenContext) {
    this.picture = new Pictured(ctx.art);
    this.art.append(this.picture.node, this.taps);
    this.box.append(this.art);
    this.card.tabIndex = -1;
    this.card.hidden = true;
    this.card.setAttribute("role", "status");
    this.node.append(this.box, this.card);
    this.box.addEventListener("scroll", () => { if (this.box.clientWidth > 0) this.at = { x: this.box.scrollLeft, y: this.box.scrollTop }; });
    this.box.addEventListener("pointerdown", (e) => this.press(e as PointerEvent));
    this.box.addEventListener("pointermove", (e) => this.move(e as PointerEvent));
    for (const end of ["pointerup", "pointercancel", "pointerleave"]) this.box.addEventListener(end, () => { this.drag = null; });
    this.node.addEventListener("keydown", (e) => { if ((e as KeyboardEvent).key === "Escape") this.close(); });
    // the box is held to its picture's size, so it doesn't change when the page grows: the window and the column are watched too
    window.addEventListener("resize", () => this.fit());
    if (typeof ResizeObserver !== "undefined") {
      const watch = new ResizeObserver(() => this.fit());
      watch.observe(this.box);
      watch.observe(this.node);
    }
  }

  draw(view: View, picture: Picture): void {
    this.view = view;
    this.drawn = picture;
    const focus = `${picture.drawing}/${picture.focus?.x},${picture.focus?.y}`;
    if (focus !== this.focus) this.at = null;
    this.focus = focus;
    this.picture.draw(picture, this.ctx.word(lightWord(picture.light)), this.ctx.lightings.coming(picture));
    const figures = [...picture.figures].sort((a, b) => a.y - b.y || a.x - b.x);   // the order they are drawn and reached in
    this.buttons = keyed(this.taps, figures, (f) => f.person, this.buttons, (f) => {
      const button = el("button", "figure-tap");
      button.type = "button";
      button.dataset["person"] = f.person;
      button.addEventListener("click", (e) => this.tap(f.person, e as MouseEvent));
      return { node: button };
    });
    for (const f of figures) this.buttons.get(f.person)!.node.setAttribute("aria-label", f.name);
    this.fit();
    this.say();
  }

  private fit(): void {
    const picture = this.drawn;
    this.box.style.maxWidth = "";
    const w = this.box.clientWidth;
    if (!picture || !(w > 0)) return;
    const art = [picture.width, picture.height] as const;
    const whole = wide() || isWhole(art);
    this.box.dataset["whole"] = String(whole);
    this.box.style.maxHeight = "";   // what the page gives it, before it is as low as its picture
    this.scale = wide() ? Math.min(w / art[0], this.box.clientHeight / art[1]) : scaleIn([w, this.box.clientHeight], art);
    this.box.style.maxHeight = `${picture.height * this.scale}px`;
    this.box.style.maxWidth = whole ? `${picture.width * this.scale}px` : "";   // no bars at the sides of a town that shows whole
    const h = this.box.clientHeight;
    const { scale } = this;
    for (const node of [this.art, this.picture.node]) {
      node.style.width = `${picture.width * scale}px`;
      node.style.height = `${picture.height * scale}px`;
    }
    for (const f of picture.figures) {
      const style = this.buttons.get(f.person)!.node.style;
      style.left = `${f.x * scale}px`;
      style.top = `${f.y * scale}px`;
      style.height = `${Math.max(THUMB, TALL * scale)}px`;
    }
    const focus = picture.focus ?? { x: picture.width / 2, y: picture.height / 2 };
    const to = this.at ?? { x: focus.x * scale - w / 2, y: focus.y * scale - h / 2 };
    this.box.scrollLeft = to.x;
    this.box.scrollTop = to.y;
  }

  /** A finger scrolls the box by itself; a mouse is given the same. */
  private press(e: PointerEvent): void {
    this.dragged = false;
    if (e.pointerType !== "mouse" || e.button !== 0 || this.box.dataset["whole"] === "true") return;
    this.drag = { from: { x: e.clientX, y: e.clientY }, scroll: { x: this.box.scrollLeft, y: this.box.scrollTop }, moved: false };
  }

  private move(e: PointerEvent): void {
    const { drag } = this;
    if (!drag) return;
    const x = e.clientX - drag.from.x, y = e.clientY - drag.from.y;
    if (!drag.moved && Math.hypot(x, y) < DRAG) return;
    drag.moved = this.dragged = true;
    this.box.scrollLeft = drag.scroll.x - x;
    this.box.scrollTop = drag.scroll.y - y;
  }

  /** A pointer's tap takes everybody under it, so two who stand close are both told. A key takes the one it is on. */
  private tap(person: string, e: MouseEvent): void {
    if (this.dragged) { this.dragged = false; return; }
    const from = e.detail > 0 ? this.art.getBoundingClientRect() : null;
    const near = from && this.drawn ? under(this.drawn.figures, this.scale, { x: e.clientX - from.left, y: e.clientY - from.top }) : [];
    const ids = near.map((f) => f.person);
    this.chosen = ids.includes(person) ? ids : [person];
    this.say();
    if (e.detail === 0) this.card.focus();
    else this.card.scrollIntoView({ block: "nearest" });
  }

  private close(): void {
    const first = this.chosen[0];
    this.chosen = [];
    this.say();
    if (first) this.buttons.get(first)?.node.focus();
  }

  private toPage(person: string): HTMLButtonElement {
    const button = el("button", "to-person");
    button.type = "button";
    button.dataset["person"] = person;
    button.addEventListener("click", () => { this.ctx.goTo({ page: "book", id: person }); });
    return button;
  }

  private say(): void {
    const { view, drawn, ctx } = this;
    const here = this.chosen.flatMap((id) => drawn?.figures.filter((f) => f.person === id) ?? []);
    this.card.hidden = here.length === 0;
    if (!view || here.length === 0) { fill(this.card, [], () => []); return; }
    const paged = partOpen(view, "book") ? view.book.person_ids : [];
    const rows = here.map((f) => {
      const p = view.people.find((q) => q.person === f.person), linked = paged.includes(f.person);
      return { f, p, linked, says: [f.person, f.name, p?.doing, p?.kept, p?.face, linked && ctx.word("heading/book")] };
    });
    fill(this.card, [ctx.word("back"), rows.map((r) => r.says)], () => {
      const shut = el("button", "quiet-button who-close");
      shut.type = "button";
      setText(shut, ctx.word("back"));
      shut.addEventListener("click", () => this.close());
      return [...rows.map(({ f, p, linked }) => {
        const row = el("div", "who");
        const said = el("div", "person-said");
        said.append(el("span", "person-name", p?.doing ?? f.name));
        if (p && p.kept !== null) said.append(el("span", "person-kept", p.kept));
        const main = linked ? this.toPage(f.person) : row;
        main.append(face(ctx.art, f.person, p?.face ?? null, f.name), said);
        if (linked) { said.append(el("span", "heard-only", ctx.word("heading/book"))); row.append(main); }
        return row;
      }), shut];
    });
  }
}
