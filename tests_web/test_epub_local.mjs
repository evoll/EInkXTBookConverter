import assert from "node:assert/strict";
import "../web/epub-local.js";

const { writeZip, audit, repair, readZip } = globalThis.EpubLocal;
const enc = new TextEncoder();
const entries = new Map([
  ["mimetype", enc.encode("application/epub+zip")],
  ["META-INF/container.xml", enc.encode('<?xml version="1.0"?><container><rootfiles><rootfile full-path="OPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')],
  ["OPS/package.opf", enc.encode('<?xml version="1.0"?><package><manifest><item id="chapter" href="Text/chapter.xhtml" media-type="application/xhtml+xml"/><item id="cover" href="Images/cover.jpg" media-type="image/jpeg"/></manifest></package>')],
  ["OPS/Text/chapter.xhtml", enc.encode('<html xmlns="http://www.w3.org/1999/xhtml"><body><img src="../Images/cover.jpg"/></body></html>')],
  ["OPS/Images/Cover.JPG", new Uint8Array([0xff,0xd8,0xff,0xd9])]
]);
const original = writeZip(entries);
const initial = await audit(original);
assert.equal(initial.mimetype_first, true, "mimetype should be first in the local ZIP");
assert.equal(initial.mimetype_stored, true, "mimetype should be stored without compression or extra fields");
assert.equal(initial.package_errors.length, 0, "writer should produce valid OCF mimetype metadata");
assert.ok(initial.missing.length >= 2, "OPF and XHTML references should report the missing case-sensitive path");
assert.equal(initial.unique_repairs.length, 1, "same-basename resource should produce one conservative repair");
assert.equal(initial.unique_repairs[0].replacement, "OPS/Images/Cover.JPG");
const repaired = await repair(original);
assert.ok(repaired.blob.size > 0);
assert.equal(repaired.verification.missing.length, 0, "repaired EPUB should have no missing references");
assert.equal(repaired.verification.mimetype_first, true);
assert.equal(repaired.verification.mimetype_stored, true);
assert.equal(repaired.verification.package_errors.length, 0);
const reopened = await readZip(repaired.blob);
assert.ok(reopened.entries.has("OPS/Images/Cover.JPG"));
console.log("Local EPUB audit and repair tests passed.");
