// The new game's types (generated/reset/schema.d.ts) are what its openapi.json makes. On drift: npm run types.
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";

const made = execFileSync("node_modules/.bin/openapi-typescript", ["generated/reset/openapi.json"], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] });
const kept = readFileSync("generated/reset/schema.d.ts", "utf8");
if (!kept.includes("CatchingUp")) throw new Error("generated/reset/schema.d.ts has none of the new game's types");
if (made.trim() !== kept.trim()) throw new Error("generated/reset/schema.d.ts is not what openapi.json makes: npm run types");
