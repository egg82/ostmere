// What the page opens over itself from a button of its own (a rule's menu, a picker's list). One handle opens it; Escape, Back,
// the handle and a tap or a focus elsewhere shut it; it goes with its handle as the page scrolls.
import { Layer } from "../../../ui/back";

export interface Popup { readonly open: boolean; show(): void; shut(): void; follow(): void }

export function popup(root: HTMLElement, handle: HTMLElement, panel: HTMLElement, place: () => void): Popup {
  let open = false;
  const elsewhere = (e: Event): void => {
    const to = e.target as Element;
    if (root.contains(to)) return;
    shut();
    // What takes the focus itself keeps it.
    if (e.type === "click" && !to.closest("button, input, select, a")) handle.focus();
  };
  const back = new Layer(() => { shut(); handle.focus(); });
  const follow = (): void => { if (open) place(); };
  function shut(): void {
    if (!open) return;
    open = false;
    panel.hidePopover();
    panel.hidden = true;
    handle.setAttribute("aria-expanded", "false");
    document.removeEventListener("scroll", follow, true);
    window.removeEventListener("resize", follow);
    document.removeEventListener("click", elsewhere, true);
    document.removeEventListener("focusin", elsewhere, true);
    back.set(false);
    document.body.dispatchEvent(new Event("close"));   // as a dialog says it: what waits for the page comes back (talk/notes.ts)
  }
  function show(): void {
    open = true;
    panel.hidden = false;
    panel.showPopover();
    place();
    handle.setAttribute("aria-expanded", "true");
    document.addEventListener("scroll", follow, true);
    window.addEventListener("resize", follow);
    document.addEventListener("click", elsewhere, true);
    document.addEventListener("focusin", elsewhere, true);
    back.set(true);
  }
  panel.hidden = true;
  panel.setAttribute("popover", "manual");
  handle.setAttribute("aria-expanded", "false");
  root.addEventListener("keydown", (e) => {
    if ((e as KeyboardEvent).key !== "Escape" || !open) return;
    e.preventDefault();
    e.stopPropagation();
    shut();
    handle.focus();
  });
  return { get open() { return open; }, show, shut, follow };
}
