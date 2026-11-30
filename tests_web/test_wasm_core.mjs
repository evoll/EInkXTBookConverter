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

assert.equal(core.is_epub_input(1), 1, "EPUB input should activate server EPUB controls");
assert.equal(core.is_epub_input(2), 1, "KEPUB input should activate server EPUB controls");
assert.equal(core.is_epub_input(3), 0, "AZW should not activate EPUB controls");
assert.equal(core.needs_server_epub_tools(1), 1, "EPUB tools must use the server");
assert.equal(core.needs_server_epub_tools(2), 1, "KEPUB tools must use the server");
assert.equal(core.needs_server_epub_tools(8), 0, "PDF must not expose EPUB tools");
assert.equal(core.supports_output(0), 1, "EPUB2 output should be supported");
assert.equal(core.supports_output(10), 1, "KFX output should be supported");
assert.equal(core.supports_output(11), 1, "AZW output should be supported");
assert.equal(core.supports_output(12), 0, "unknown output IDs must be rejected");
assert.equal(core.supports_input(14), 1, "RTF input should be supported");
assert.equal(core.supports_input(15), 0, "unknown input IDs must be rejected");
assert.equal(core.conversion_route(0, 0), 1, "supported conversions route to the server");
assert.equal(core.conversion_route(14, 11), 1, "RTF to AZW should route to the server");
assert.equal(core.conversion_route(15, 0), 0, "unknown input must be rejected");
assert.equal(core.conversion_route(0, 12), 0, "unknown output must be rejected");
console.log("WebAssembly format-policy core tests passed.");
