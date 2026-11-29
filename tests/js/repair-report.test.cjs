const assert = require('node:assert/strict');
const { compare, format } = require('../../web/repair-report.js');
const before = {
  suggestions: [
    { source: 'OEBPS/ch1.xhtml', target: '../images/missing.png', resolved: 'images/missing.png', category: 'content', candidates: ['OEBPS/images/missing.png'] },
    { source: 'OEBPS/ch1.xhtml', target: '../fonts/no.woff', resolved: 'fonts/no.woff', category: 'content', candidates: [] },
  ],
  missingManifest: ['images/no-cover.jpg (manifest item cover)', 'fonts/no-font.woff (manifest item font)']
};
const after = {
  suggestions: [
    { source: 'OEBPS/ch1.xhtml', target: '../fonts/no.woff', resolved: 'fonts/no.woff', category: 'content', candidates: [] },
    { source: 'OEBPS/ch2.xhtml', target: '../css/new.css', resolved: 'css/new.css', category: 'css', candidates: [] },
  ],
  missingManifest: ['fonts/no-font.woff (manifest item font)', 'css/new.css (manifest item style)']
};
const result = compare(before, after);
assert.equal(result.beforeCount, 2);
assert.equal(result.afterCount, 2);
assert.equal(result.resolved.length, 1);
assert.equal(result.remaining.length, 1);
assert.equal(result.newIssues.length, 1);
assert.deepEqual(result.resolvedManifest, ['images/no-cover.jpg (manifest item cover)']);
assert.equal(result.remainingManifest.length, 1);
assert.deepEqual(result.newManifest, ['css/new.css (manifest item style)']);
const text = format(result, [{source:'ch1.xhtml',target:'old.png',replacement:'new.png',candidate:'images/new.png'}], 1, 'ru');
assert.match(text, /СВОДКА ВОССТАНОВЛЕНИЯ/);
assert.match(text, /Устранённые ссылки/);
assert.match(text, /Новые записи manifest/);
console.log('repair report comparison tests passed');
