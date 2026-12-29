// A row dragged by its handle to another place in its list (mouse, pen or touch): a ghost follows the pointer and the drop
// lands where it is let go. A press that moves less than DRAG_PX stays a tap (the handle's click).

/** How far a press moves before it is a drag rather than a tap. */
const DRAG_PX = 6;

export interface DragHost<T> {
  readonly root: HTMLElement;
  /** Where the ghost goes: the body, unless the row's styles reach it only nearer. */
  ghostIn?(): HTMLElement;
  /** The row that is drawn for what is dragged. */
  row(what: T): HTMLElement | null;
  /** The rows it can be dropped among, in the order drawn, each with its place in the order, and the place it has. */
  places(what: T): { from: number; rows: ReadonlyArray<readonly [HTMLElement, number]> } | null;
  /** Let go on `target`, a row. */
  dropped(what: T, target: HTMLElement): void;
  /** The drag is over, dropped or not. */
  ended(): void;
  /** A press that never became a drag is over. */
  pressed?(): void;
}

interface Drag<T> {
  pointer: number;
  x: number;
  y: number;
  ghost: HTMLElement | null;
  what: T;
  target: HTMLElement | null;
}

export class RowDrag<T> {
  private drag: Drag<T> | null = null;

  constructor(private readonly host: DragHost<T>) {}

  /** A press is being dragged (or may become a drag). */
  get active(): boolean {
    return this.drag !== null;
  }

  /** Makes `node` draggable as `what`. */
  attach(node: HTMLElement, what: () => T): void {
    // the click that ends a drag is no tap; a touch may send none, so the next press or key clears it
    let dragged = false;
    node.addEventListener("click", (c) => { if (dragged) { dragged = false; c.stopImmediatePropagation(); c.preventDefault(); } }, { capture: true });
    node.addEventListener("keydown", () => { dragged = false; });
    node.addEventListener("pointerdown", (e) => {
      dragged = false;
      if (e.button !== 0 || (node as HTMLButtonElement).disabled) return;
      this.drag = { pointer: e.pointerId, x: e.clientX, y: e.clientY, ghost: null, what: what(), target: null };
      try { node.setPointerCapture(e.pointerId); } catch { /* a synthetic pointer: moves still arrive on the node */ }
    });
    node.addEventListener("pointermove", (e) => {
      const drag = this.drag;
      if (!drag || drag.pointer !== e.pointerId) return;
      if (!drag.ghost) {
        if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < DRAG_PX) return;
        drag.ghost = this.lift(this.host.row(drag.what) ?? node);
      }
      drag.ghost.style.transform = `translate(${e.clientX - drag.x}px, ${e.clientY - drag.y}px)`;
      this.aim(drag, e.clientY);
    });
    const end = (e: PointerEvent, drop: boolean): void => {
      const drag = this.drag;
      if (!drag || drag.pointer !== e.pointerId) return;
      this.drag = null;
      if (!drag.ghost) { this.host.pressed?.(); return; }   // a tap: its click follows
      const { root } = this.host;
      drag.ghost.remove();
      root.classList.remove("dragging");
      for (const n of root.querySelectorAll(".drop-before, .drop-after, .lifted")) n.classList.remove("drop-before", "drop-after", "lifted");
      dragged = true;
      if (drop && drag.target) this.host.dropped(drag.what, drag.target);
      this.host.ended();
    };
    node.addEventListener("pointerup", (e) => end(e, true));
    node.addEventListener("pointercancel", (e) => end(e, false));
    // the handle was moved in the page, or something else took the pointer: the drag is over, and nothing moves
    node.addEventListener("lostpointercapture", (e) => end(e, false));
  }

  /** The ghost: a copy of what is dragged, over the page, following the pointer. */
  private lift(shown: HTMLElement): HTMLElement {
    const rect = shown.getBoundingClientRect();
    const ghost = shown.cloneNode(true) as HTMLElement;
    ghost.classList.add("drag-ghost");
    Object.assign(ghost.style, { left: `${rect.left}px`, top: `${rect.top}px`, width: `${rect.width}px` });
    (this.host.ghostIn?.() ?? document.body).append(ghost);
    shown.classList.add("lifted");
    this.host.root.classList.add("dragging");
    return ghost;
  }

  /** Marks where a drop at height y would land: a place between rows. */
  private aim(drag: Drag<T>, y: number): void {
    for (const n of this.host.root.querySelectorAll(".drop-before, .drop-after")) n.classList.remove("drop-before", "drop-after");
    drag.target = null;
    const places = this.host.places(drag.what);
    if (!places || places.rows.length === 0) return;
    const [at, to] = places.rows.find(([r]) => y < r.getBoundingClientRect().bottom) ?? places.rows[places.rows.length - 1]!;
    if (places.from === to || to < 0) return;
    at.classList.add(to > places.from ? "drop-after" : "drop-before");
    drag.target = at;
  }
}
