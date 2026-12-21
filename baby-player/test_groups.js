const assert = require('node:assert/strict');
const RecordingVersions=require('./versions.js');
const fs = require('node:fs');
const vm = require('node:vm');
const RecordingGroups = require('./groups.js');
const html = fs.readFileSync(__dirname + '/index.html', 'utf8');
const context = {clockCorrection: null, RecordingVersions};
vm.runInNewContext(html.slice(html.indexOf('function recordingTime('), html.indexOf('const format=')), context);
const item = name => ({name, key: name, duration: 10});
const files = [item('unknown.wav'), item('R20261106-140000.wav'), item('R20261105-230000.wav'), item('R20261106-080000.wav')];
let groups = RecordingGroups.byDay(files, context.recordingTime);
assert.deepEqual(groups.map(group => group.key), ['2026-11-06', '2026-11-05', null]);
assert.deepEqual(groups[0].recordings.map(item => item.name), ['R20261106-080000.wav', 'R20261106-140000.wav']);
context.clockCorrection = {offset_seconds: 7200};
groups = RecordingGroups.byDay(files, context.recordingTime);
assert.equal(groups.length, 2);
assert.equal(groups[0].recordings[0].name, 'R20261105-230000.wav');
assert.equal(groups[0].label, '06 Nov 2026');
context.clockCorrection = null;
groups = RecordingGroups.byDay(files, context.recordingTime);
const folds = new RecordingGroups.Folds();
folds.sync(groups);
assert.equal(folds.isOpen('2026-11-06'), true);
assert.equal(folds.isOpen('2026-11-05'), false);
assert.equal(folds.isOpen(null), false);
folds.setOpen('2026-11-06', false);
folds.setOpen('2026-11-05', true);
folds.sync(groups);
assert.equal(folds.isOpen('2026-11-06'), false);
assert.equal(folds.isOpen('2026-11-05'), true);
folds.sync([{key: '2026-11-07'}, ...groups, {key: '2026-11-04'}]);
assert.equal(folds.isOpen('2026-11-07'), true);
assert.equal(folds.isOpen('2026-11-04'), false);
folds.sync([]);
folds.sync([{key: '2026-11-03'}]);
assert.equal(folds.isOpen('2026-11-03'), false);
const defaultFolds = new RecordingGroups.Folds();
defaultFolds.sync(groups);
defaultFolds.sync([{key: '2026-11-07'}, ...groups]);
assert.equal(defaultFolds.isOpen('2026-11-07'), true);
assert.equal(defaultFolds.isOpen('2026-11-06'), false);
const manualFolds = new RecordingGroups.Folds();
manualFolds.sync(groups);
manualFolds.setOpen('2026-11-06', false);
manualFolds.setOpen('2026-11-06', true);
manualFolds.sync([{key: '2026-11-07'}, ...groups]);
assert.equal(manualFolds.isOpen('2026-11-06'), true);

function element() {
  return {
    children: [], listeners: {}, isConnected: true, value: '',
    append(...children) { this.children.push(...children); },
    replaceChildren() { for (const child of this.children) child.isConnected = false; this.children = []; },
    setAttribute() {}, addEventListener(name, callback) { this.listeners[name] = callback; }
  };
}
const nodes = Object.fromEntries(['search', 'list', 'count', 'total'].map(id => [id, element()]));
Object.assign(context, {
  RecordingGroups, dayFolds: new RecordingGroups.Folds(), recordings: files,
  visibleDays: new Map(), librarySearching: false,
  current: files[2], animals: ['bear'], document: {createElement: element},
  $: id => nodes[id], format: String, navigation() {}, select() {}
});
vm.runInNewContext(html.slice(html.indexOf('function render('), html.indexOf('function select(')), context);
context.render();
assert.deepEqual(nodes.list.children.map(group => group.open), [true, false, false]);
assert.match(nodes.list.children[0].children[0].children[0].textContent, /2 recordings/);
nodes.list.children[0].open = false;
context.render(); // Preserve a manual fold even before the browser's queued toggle event.
assert.equal(nodes.list.children[0].open, false);
nodes.search.value = 'R20261105';
context.render();
assert.equal(nodes.list.children.length, 1);
assert.equal(nodes.list.children[0].open, true);
assert.match(nodes.list.children[0].children[0].children[0].textContent, /1 of 1 recording/);
context.render(); // A refresh during search must not save its forced-open folds.
nodes.search.value = '';
context.render();
assert.deepEqual(nodes.list.children.map(group => group.open), [false, false, false]);
nodes.list.children[1].open = true;
nodes.list.children[1].listeners.toggle();
context.render();
assert.equal(nodes.list.children[1].open, true);
context.recordings = [...files, item('R20261107-090000.wav'), item('R20261104-090000.wav')];
context.render();
assert.deepEqual(nodes.list.children.map(group => group.open), [true, false, true, false, false]);
nodes.search.value = 'no match';
context.render();
assert.equal(nodes.list.children[0].textContent, 'No recordings match your search.');
console.log('Passed: corrected-day ordering, unknown dates, default/manual folds, refresh, new imports, saved playback and temporary search expansion.');
