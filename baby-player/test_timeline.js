const assert = require('node:assert/strict');
const timeline = require('./timeline.js');
const sections = [
  {shortStart: 0, shortEnd: 10, originalStart: 20, originalEnd: 30},
  {shortStart: 10, shortEnd: 300, originalStart: 100, originalEnd: 390}
];
assert.equal(timeline.toOriginal(sections, 0), 20);
assert.equal(timeline.toOriginal(sections, 10), 100); // A cut boundary belongs to the next section.
assert.equal(timeline.toOriginal(sections, 263), 353);
assert.equal(timeline.toOriginal(sections, 300), 390);
assert.equal(timeline.toShort(sections, 0), 0);
assert.equal(timeline.toShort(sections, 50), 10); // A removed gap resumes at the next retained section.
assert.equal(timeline.toShort(sections, 353), 263);
assert.equal(timeline.toShort(sections, 1000), 300);
for (const position of [0, 2, 10, 20, 263, 299.9, 300]) {
  assert.ok(Math.abs(timeline.toShort(sections, timeline.toOriginal(sections, position)) - position) < 1e-8);
}
console.log('Passed: cut boundaries, exact timestamp conversion, removed gaps, endpoints and round trips.');
