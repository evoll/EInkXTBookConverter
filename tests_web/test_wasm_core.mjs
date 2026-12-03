import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const sourcePath = process.argv[2];
const bytes = sourcePath
  ? new Uint8Array(await readFile(sourcePath))
  : Uint8Array.from(Buffer.from(
      (await readFile(new URL("../web/wasm/format_core.wasm.b64", import.meta.url), "utf8")).trim(),
      "base64",
    ));
const { instance } = await WebAssembly.instantiate(bytes);
const core = instance.exports;

assert.equal(core.is_epub_input(1), 1);
assert.equal(core.is_epub_input(2), 1);
assert.equal(core.is_epub_input(3), 0);
assert.equal(core.needs_local_epub_tools(1), 1);
assert.equal(core.needs_local_epub_tools(2), 1);
assert.equal(core.needs_local_epub_tools(8), 0);
for (const id of [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15]) assert.equal(core.supports_output(id), 1, `local output ${id}`);
for (const id of [10]) assert.equal(core.supports_output(id), 0, `unsupported local output ${id}`);
assert.equal(core.conversion_route(9, 10), 0, "browser must not advertise KFX output without a KFX writer");
for (const id of [0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14]) assert.equal(core.supports_input(id), 1, `local input ${id}`);
for (const id of [7, 15]) assert.equal(core.supports_input(id), 0, `unsupported local input ${id}`);
assert.equal(core.conversion_route(0, 0), 1);
assert.equal(core.conversion_route(1, 5), 1);
assert.equal(core.conversion_route(14, 11), 1);
assert.equal(core.conversion_route(0, 10), 0);
assert.equal(core.conversion_route(14, 14), 1);
assert.equal(core.conversion_route(10, 15), 1);
assert.equal(core.conversion_route(1, 2), 1);
assert.equal(core.conversion_route(8, 9), 1);
assert.equal(core.conversion_route(9, 6), 1);
assert.equal(core.conversion_route(6, 3), 1);
assert.equal(core.conversion_route(3, 3), 1);
assert.equal(core.conversion_route(9, 11), 1);
assert.equal(core.conversion_route(9, 7), 1);
assert.equal(core.conversion_route(9, 8), 1);
assert.equal(core.conversion_route(4, 3), 1);
assert.equal(core.conversion_route(5, 3), 1);
console.log("WebAssembly local format-policy tests passed.");
