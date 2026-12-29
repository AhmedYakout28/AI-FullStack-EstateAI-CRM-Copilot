import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";

const root = path.resolve(new URL("..", import.meta.url).pathname);
const packageJson = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8"));
assert.equal(packageJson.private, true);
assert.ok(fs.existsSync(path.join(root, "src/app/dashboard/page.tsx")));
assert.ok(fs.existsSync(path.join(root, "src/lib/api.ts")));
console.log("Frontend smoke checks passed.");
