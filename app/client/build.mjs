// Bundles the page's TypeScript into one directory that holds nothing hand-written (default build/, gitignored):
// src/main.ts -> game.js, and the CSS it imports -> game.css; src/new.ts, the new game's page, -> new.js and new.css;
// src/front.ts, the front page once the new game is released, -> front.js and front.css; src/first.ts -> first.js, which all
// of them run before their first paint. The image copies that directory to
// ashfall_app/build/client, which the server serves at /build/<build>/.
// `--fixtures` bundles fixtures/dev-main.ts instead: the page against hand-built Steps, for screenshots. Never shipped.
// It also bundles fixtures/reset-main.ts, the new game's page (src/reset/), and lays its payloads and the fonts beside it: serve the directory
// and open reset.html (src/reset/index.ts says how).
// Usage: node build.mjs [--fixtures] [outdir]
import { build } from 'esbuild';
import { cpSync, rmSync } from 'node:fs';

const args = process.argv.slice(2);
const fixtures = args.includes('--fixtures');
const outdir = args.find((a) => !a.startsWith('--')) ?? 'build';

rmSync(outdir, { recursive: true, force: true });
await build({
  entryPoints: fixtures ? { game: 'fixtures/dev-main.ts', reset: 'fixtures/reset-main.ts' } : { game: 'src/main.ts', new: 'src/new.ts', front: 'src/front.ts' },
  outdir,
  bundle: true,
  format: 'esm',
  target: 'es2022',
  minify: !fixtures,
  sourcemap: fixtures ? 'inline' : false,
  banner: { js: '// Built from src/ by build.mjs. Do not edit.' },
});
// A classic script of its own: a module runs after the first paint.
await build({ entryPoints: { first: 'src/first.ts' }, outdir, bundle: true, format: 'iife', target: 'es2022', minify: !fixtures, banner: { js: '// Built from src/ by build.mjs. Do not edit.' } });
if (fixtures) {
  cpSync('fixtures/reset.html', `${outdir}/reset.html`);
  cpSync('fixtures/reset', `${outdir}/payloads`, { recursive: true });
  cpSync('../ashfall_app/static/fonts', `${outdir}/fonts`, { recursive: true });
}
console.log(`bundled ${fixtures ? 'fixtures/dev-main.ts' : 'src/main.ts, src/new.ts, src/front.ts and src/first.ts'} into ${outdir}/`);
