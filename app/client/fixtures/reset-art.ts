// Made-up drawings for the fixture page, so a picture has something in it: the real ones are on the assets volume.
import type { Art } from "../src/reset/shell/art";

const COLOURS = ["#7d5a4a", "#5d6b52", "#56657a", "#8a7446", "#744f5c", "#5a5a72"];
const colour = (id: string): string => COLOURS[Array.from(id).reduce((n, c) => n + c.charCodeAt(0), 0) % COLOURS.length] ?? "#777777";
const svg = (w: number, h: number, inside: string): string =>
  `data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${inside}</svg>`)}`;

export const fixtureArt: Art = {
  // a sheet of the map is paper with a river on it, seen from above
  drawing: (id) => (id === "ash" ? svg(480, 288, '<path d="M40 30h3v3h-3z M210 90h2v2h-2z M330 200h3v3h-3z M120 240h2v2h-2z M440 60h2v2h-2z" fill="#c4bcb0"/>') : id.startsWith("map") ? svg(960, 832, '<rect width="960" height="832" fill="#8d8268"/><path d="M0 300 C300 380 560 260 960 460" fill="none" stroke="#56657a" stroke-width="46"/>'
    + '<rect x="24" y="24" width="912" height="784" fill="none" stroke="#4a4232" stroke-width="6"/>') : svg(960, 832, '<rect width="960" height="832" fill="#56604a"/><rect width="960" height="210" fill="#7c8894"/>'
    + '<path d="M0 420 L960 560 V680 L0 540 Z" fill="#8b7c62"/>')),
  piece: (id) => (id.startsWith("map") ? svg(640, 300, '<path d="M0 260 L220 120 L420 170 L640 20" fill="none" stroke="#4a4232" stroke-width="10" stroke-dasharray="24 14"/>') : svg(150, 130, `<path d="M0 50 L75 0 L150 50 Z" fill="#3a2c28"/><rect x="10" y="50" width="130" height="80" fill="${colour(id)}"/><rect x="60" y="80" width="30" height="50" fill="#2a1d18"/>`)),
  sketch: (id) => svg(150, 130, `<path d="M0 50 L75 0 L150 50 Z" fill="#3a2c28"/><rect x="10" y="50" width="130" height="80" fill="${colour(id)}"/>`),
  figure: (sprite) => svg(32, 56, `<rect x="9" y="0" width="14" height="14" fill="#d8b394"/><rect x="5" y="14" width="22" height="26" fill="${colour(sprite)}"/><rect x="8" y="40" width="6" height="16" fill="#2b241c"/><rect x="18" y="40" width="6" height="16" fill="#2b241c"/>`),
  // some faces have no drawing yet, so the letter is seen too
  face: (id) => (id.endsWith("3") ? "" : svg(36, 36, `<rect width="36" height="36" fill="${colour(id)}"/><circle cx="18" cy="20" r="11" fill="#d8b394"/><rect x="12" y="17" width="3" height="4" fill="#2b241c"/><rect x="21" y="17" width="3" height="4" fill="#2b241c"/>`)),
};
