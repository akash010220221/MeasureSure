// Lists t("…") / msg("…") keys used in src/ that have no Hindi translation.
// `npm run i18n:check` (also run in CI). Exit code 1 if any are missing.
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const SRC = path.resolve("src");
const { default: HI } = await import(pathToFileURL(path.join(SRC, "i18n", "hi.js")).href);

const files = [];
(function walk(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p);
    // skip src/i18n itself: its comments show t("…") as examples
    else if (/\.(jsx?|mjs)$/.test(e.name) && path.basename(dir) !== "i18n") files.push(p);
  }
})(SRC);

const CALL = /\b(?:t|msg)\(\s*("(?:[^"\\]|\\.)*")/g;
const missing = new Map();
let total = 0;
for (const file of files) {
  const src = fs.readFileSync(file, "utf8");
  for (const m of src.matchAll(CALL)) {
    total++;
    const key = JSON.parse(m[1]);
    if (!(key in HI)) missing.set(key, path.relative(SRC, file));
  }
}

const unused = Object.keys(HI).length;
if (missing.size) {
  console.error(`Missing Hindi translations (${missing.size}):`);
  for (const [key, file] of missing) console.error(`  ${JSON.stringify(key)}   ← ${file}`);
  process.exit(1);
}
console.log(`i18n: all ${total} translated strings have Hindi text (${unused} entries in hi.js).`);
