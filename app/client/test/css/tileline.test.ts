// The stores tile says a second line only while a store presses, which comes and goes between two views. Its room is held
// either way (src/reset/css/head.css), or everything under the head moves by it. Layout, which fake-dom cannot draw.
import { readFileSync } from "node:fs";

const css = readFileSync("src/reset/css/head.css", "utf8");
const under = [...css.matchAll(/^\.tile-under \{([^}]*)\}/gm)].map((m) => m[1] ?? "");
if (under.length !== 1 || !/min-height: 1lh;/.test(under[0] ?? "")) throw new Error(`an empty tile line holds no room: ${JSON.stringify(under)}`);
