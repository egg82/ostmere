// The little of node the tests that read source files use (the client has no @types/node).
declare module "node:fs" {
  export function readFileSync(path: string, encoding: "utf8"): string;
  export function readdirSync(path: string): string[];
}
declare module "node:assert/strict" {
  const assert: {
    ok(value: unknown, message?: string): asserts value;
    equal(actual: unknown, expected: unknown, message?: string): void;
    deepEqual(actual: unknown, expected: unknown, message?: string): void;
    throws(run: () => unknown, like?: RegExp): void;
  };
  export default assert;
}
declare module "node:child_process" {
  export function execFileSync(file: string, args: string[], options: { encoding: "utf8"; stdio: string[] }): string;
}
declare module "node:child_process" {
  export function execFileSync(file: string, args: string[], options: { encoding: "utf8"; stdio: string[] }): string;
}
declare function setImmediate(run: () => void): void;
