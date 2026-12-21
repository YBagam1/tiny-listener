const assert = require('node:assert/strict');
const RecordingVersions=require('./versions.js');
const Cuts = require('./cuts.js');
const segments = [
  {shortStart: 0, shortEnd: 10, originalStart: 20, originalEnd: 30},
  {shortStart: 10, shortEnd: 20, originalStart: 80, originalEnd: 90},
  {shortStart: 20, shortEnd: 30, originalStart: 90, originalEnd: 100},
  {shortStart: 30, shortEnd: 40, originalStart: 140, originalEnd: 150}
];
assert.deepEqual(Cuts.gaps(segments), [
  {shortTime: 10, originalStart: 30, originalEnd: 80, removed: 50},
  {shortTime: 30, originalStart: 100, originalEnd: 140, removed: 40}
]);
const shortMarkers = Cuts.markers(segments, 'short', 40);
assert.deepEqual(shortMarkers.map(m => [m.startPercent, m.endPercent]), [[25, 25], [75, 75]]);
const originalMarkers = Cuts.markers(segments, 'original', 200);
assert.deepEqual(originalMarkers.map(m => [m.startPercent, m.endPercent]), [[15, 40], [50, 70]]);
assert.equal(originalMarkers[0].removed, 50);
assert.deepEqual(Cuts.gaps([]), []);
assert.deepEqual(Cuts.gaps([segments[0]]), []);
assert.deepEqual(Cuts.markers(segments.slice(1, 3), 'original', 200), []);
assert.deepEqual(Cuts.markers(segments, 'short', 0), []);
const single = [{shortStart:0, shortEnd:20, originalStart:5, originalEnd:25}];
assert.deepEqual(Cuts.markers(single,'short',20,100).map(m=>[m.startPercent,m.endPercent,m.removed]),[[0,0,5],[100,100,75]]);
assert.deepEqual(Cuts.markers(single,'original',100,100).map(m=>[m.startPercent,m.endPercent]),[[0,5],[25,100]]);
assert.deepEqual(Cuts.markers([],'short',20,100),[]);
console.log('Passed: actual gaps, contiguous sections, empty maps, shortened boundaries and original ranges.');

const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync(__dirname + '/index.html', 'utf8');
const nodes = Object.fromEntries(['cut-markers', 'cut-comparison', 'show-cuts'].map(id => [id, {
  children: [], replaceChildren() { this.children = []; }, append(node) { this.children.push(node); }
}]));
const values = new Map();
const context = {
  Cuts, RecordingVersions, current: {duration: 40, original: {duration: 200, segments}}, mode: 'short', mediaReady: false,
  audio: {duration: 40}, $: id => nodes[id],
  localStorage: {getItem: key => values.get(key) ?? null, setItem: (key, value) => values.set(key, value)},
  document: {createElement: () => ({style: {}, setAttribute(name, value) { this[name] = value; }})}
};
const renderCode = html.slice(html.indexOf('const format='), html.indexOf('function message('));
vm.runInNewContext(renderCode, context);
assert.equal(nodes['show-cuts'].checked, false);
context.renderCuts();
assert.equal(nodes['cut-markers'].hidden, true);
assert.equal(nodes['cut-markers'].children.length, 0);
assert.equal(nodes['cut-comparison'].hidden, true);
nodes['show-cuts'].checked = true;
nodes['show-cuts'].onchange();
assert.equal(values.get('little-room:show-cuts'), 'true');
assert.equal(nodes['cut-comparison'].textContent, 'Original 3:20 → Short 0:40');
assert.equal(nodes['cut-markers'].children.length, 4);
assert.equal(nodes['cut-markers'].children[0].style.left, '0%');
assert.equal(nodes['cut-markers'].children[1].style.left, '25%');
assert.equal(nodes['cut-markers'].children[1].style.width, '0%');
assert.match(nodes['cut-markers'].children[1]['aria-label'], /Removed 0:50.*original 0:30–1:20/);
context.mode = 'original';
context.renderCuts();
assert.equal(nodes['cut-markers'].children[1].style.left, '15%');
assert.equal(nodes['cut-markers'].children[1].style.width, '25%');
context.current = {duration: 40};
context.renderCuts();
assert.equal(nodes['cut-comparison'].hidden, true);
assert.equal(nodes['cut-markers'].children.length, 0);
const restoredNodes = {'show-cuts': {}};
const restoreCode = html.slice(html.indexOf("$('show-cuts').checked="), html.indexOf('function message('));
vm.runInNewContext(restoreCode, {$: id => restoredNodes[id], storage: {get: key => values.get(key)}});
assert.equal(restoredNodes['show-cuts'].checked, true);
for (const script of html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)) new vm.Script(script[1]);
console.log('Passed: default-off and restored preference, toggle persistence, duration comparison, accessible marker details and mode rendering.');
