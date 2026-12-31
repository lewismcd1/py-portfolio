// Removes styles the exported site never uses. Runs before each deploy.
// Usage: node trim-css.mjs ../.web/build/client
import { readdir, readFile, writeFile } from "node:fs/promises";
import { gzipSync } from "node:zlib";
import { PurgeCSS } from "purgecss";
const dir = process.argv[2];
const file = (await readdir(`${dir}/assets`)).find((f) => /^__reflex_global_styles.*\.css$/.test(f));
const path = `${dir}/assets/${file}`;
const before = await readFile(path, "utf8");
const [{ css }] = await new PurgeCSS().purge({
	content: [`${dir}/index.html`, `${dir}/404.html`, `${dir}/assets/*.js`, `${dir}/*.js`],
	css: [{ raw: before }],
	defaultExtractor: (text) => text.match(/[\w-/:.%]+(?<!:)/g) ?? [],
	safelist: { greedy: [/data-/, /aria-/, /:root/, /dark/, /light/] },
});
await writeFile(path, css);
const kb = (t) => (gzipSync(t).length / 1024).toFixed(0);
console.log(`${file}: ${kb(before)} KB -> ${kb(css)} KB gzipped`);
