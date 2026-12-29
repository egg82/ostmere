// What counts as the player touching the page: a pointer, a key, the wheel or a finger.
export function onTouch(touched: () => void): void {
  for (const n of ["pointerdown", "pointermove", "keydown", "wheel", "touchstart"]) window.addEventListener(n, touched, { capture: true, passive: true });
}
