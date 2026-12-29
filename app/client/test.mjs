// Runs the client's tests: each test/**/*.test.ts (grouped like src/) is bundled for node in memory and imported; a failed expectation
// throws, which fails the run (an xfail one must throw). One that took over SLOW_S is named. Usage: node test.mjs, or PART=0/4 for every fourth file from the first.
import { build } from 'esbuild';
import { readdirSync } from 'node:fs';
import { format } from 'node:util';

const [part, parts] = (process.env.PART ?? '0/1').split('/').map(Number);
const files = readdirSync('test', { recursive: true }).filter((f) => f.endsWith('.test.ts')).sort().filter((_, i) => i % parts === part);
if (files.length === 0) throw new Error('no tests found in test/');
const SLOW_S = 5;
// A crash names its test and keeps the bundle out of the stack: node prints a data: URL whole, and CI's log cuts the
// line, error and all. So does an error that the code under test prints: seven lines of a megabyte once held a run up for minutes.
const bare = (text) => text.replace(/data:text\/javascript;base64,[A-Za-z0-9+/=]+/g, '<bundle>');
for (const how of ['warn', 'error']) {
  const say = console[how];
  console[how] = (...args) => say(bare(format(...args)));
}
let running = '(none)';
// A file's timers end with it: one it left pending (an open editor's preview, an arrival queue's next pop) would run
// during a later file, on that file's fake DOM, and crash there on a slow runner. Whatever a file awaits has already run.
const pending = new Set();
const realSet = globalThis.setTimeout;
const realClear = globalThis.clearTimeout;
const realNow = performance.now.bind(performance);
globalThis.setTimeout = (fn, ms, ...args) => {
  const handle = realSet(() => { pending.delete(handle); fn(...args); }, ms);
  pending.add(handle);
  return handle;
};
globalThis.clearTimeout = (handle) => { pending.delete(handle); realClear(handle); };
const fail = (e) => {
  console.error(`FAIL ${running} (crashed): ${e?.stack ?? e}`);
  process.exit(1);
};
process.on('uncaughtException', fail);
process.on('unhandledRejection', fail);
for (const file of files) {
  running = file;
  const began = realNow();
  const out = await build({
    entryPoints: [`test/${file}`], bundle: true, platform: 'node', format: 'esm', write: false, logLevel: 'warning',
  });
  const code = out.outputFiles[0].text;
  const loaded = import(`data:text/javascript;base64,${Buffer.from(code).toString('base64')}`);
  // `*.xfail.test.ts` is a finding committed ahead of its fix: it must fail now, and the fix renames it to a plain test.
  const xfail = file.endsWith('.xfail.test.ts');
  if (xfail) {
    if (await loaded.then(() => true, () => false)) fail(new Error('an xfail test passed: drop ".xfail" from its name'));
  } else {
    await loaded.catch(fail);
  }
  for (const handle of pending) realClear(handle);
  pending.clear();
  Object.defineProperty(performance, 'now', { value: realNow, writable: true, configurable: true });   // a file's own clock ends with it too
  delete globalThis.ResizeObserver;
  // CI's page job has 180 s for all of them, on machines twice as slow: a long file is named, so that it is seen.
  const took = (realNow() - began) / 1000;
  if (took > SLOW_S) console.log(`slow ${file} ${took.toFixed(1)}`);
  console.log(`${xfail ? 'xfail' : 'ok'} ${file}`);
}

// The structural gates (gates/): held ledgers over src/.
const { run: functionSizeGate } = await import('./gates/function-size.mjs');
functionSizeGate();
console.log('ok gates/function-size');
