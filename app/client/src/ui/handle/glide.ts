// A reordered row slides to its new place (FLIP): it is set back at its old top, then released to slide home on --settle-ms
// and --settle-ease (.slide, which the reduced-motion block turns into an instant change).

/** Each set of nodes leaves from `dy` below where it now stands. */
export function glide(moving: ReadonlyArray<{ nodes: readonly HTMLElement[]; dy: number }>, root: HTMLElement): void {
  for (const { nodes, dy } of moving) for (const n of nodes) n.style.transform = `translateY(${dy}px)`;
  void root.offsetHeight;
  for (const { nodes } of moving) {
    for (const n of nodes) {
      n.classList.add("slide");
      n.style.transform = "";
      n.addEventListener("transitionend", () => n.classList.remove("slide"), { once: true });
    }
  }
}
