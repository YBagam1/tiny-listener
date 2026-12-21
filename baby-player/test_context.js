const assert = require('node:assert/strict');
const RecordingVersions=require('./versions.js');
const fs = require('node:fs');
const vm = require('node:vm');
const Timeline = require('./timeline.js');
const RecordingGroups = require('./groups.js');
const segments = [{shortStart: 0, shortEnd: 10, originalStart: 0, originalEnd: 10}, {shortStart: 10, shortEnd: 30, originalStart: 50, originalEnd: 70}];
assert.deepEqual(Timeline.contextWindow(segments, 10, 100), {start: 40, end: 60});
assert.deepEqual(Timeline.contextWindow(segments, 3, 100), {start: 0, end: 13});
assert.deepEqual(Timeline.contextWindow(segments, 30, 72), {start: 60, end: 72});
assert.deepEqual(Timeline.contextWindow(segments, 0, 5), {start: 0, end: 5});

// Exercise the actual page script with only the DOM/media surface replaced.
function player(playing = false) {
  const elements = new Map();
  function element(id) {
    if (!elements.has(id)) elements.set(id, {value: '1', options: [], textContent: '', classList: {toggle() {}}, setAttribute() {}, replaceChildren() {}, append() {}, addEventListener() {}, isConnected:true});
    return elements.get(id);
  }
  const listeners = {};
  const audio = element('audio');
  Object.assign(audio, {currentTime: 12, duration: 30, paused: !playing, readyState: 1, ended: false,
    addEventListener(name, handler) { (listeners[name] ||= []).push(handler); },
    pause() { this.paused = true; emit('pause'); },
    play() { this.paused = false; emit('play'); return Promise.resolve(); },
    load() { this.readyState = 0; this.currentSrc = ''; }
  });
  function emit(name) { audio['on' + name]?.(); for (const fn of listeners[name] || []) fn(); }
  const context = vm.createContext({Timeline, RecordingGroups, RecordingVersions, document: {getElementById: element, querySelector: () => element('tag'), addEventListener() {}, createElement: () => element(Symbol())}, localStorage: {getItem() {return null;}, setItem() {}}, window: {addEventListener() {}}, setInterval() {}, fetch: () => new Promise(() => {}), console});
  const html = fs.readFileSync(__dirname + '/index.html', 'utf8');
  vm.runInContext(html.match(/<script>\s*([\s\S]*?)<\/script>/)[1], context);
  vm.runInContext(`current={key:'one',name:'one.wav',duration:30,original:{name:'original.wav',duration:100,segments:${JSON.stringify(segments)}}}; recordings=[current]; mediaReady=true;`, context);
  function ready(duration) { audio.duration = duration; audio.readyState = 1; audio.currentSrc = audio.src; emit('loadedmetadata'); }
  function at(seconds) { audio.currentTime = seconds; emit('timeupdate'); }
  return {audio, element, emit, ready, at, run: code => vm.runInContext(code, context)};
}
for (const playing of [false, true]) {
  const p = player(playing);
  p.element('context').onclick();
  assert.equal(p.run('mode'), 'original');
  p.ready(100);
  assert.equal(p.element('context').disabled, true);
  assert.equal(p.audio.currentTime, 42);
  assert.equal(p.audio.paused, false);
  p.at(61.9);
  assert.equal(p.run('mode'), 'original');
  p.at(62);
  assert.equal(p.run('mode'), 'short');
  p.ready(30);
  assert.equal(p.element('context').disabled, false);
  assert.equal(p.audio.currentTime, 12);
  assert.equal(p.audio.paused, !playing);
}
for (const control of ['play', 'back', 'forward', 'seek', 'original', 'speed']) {
  const p = player();
  p.element('context').onclick(); p.ready(100);
  if (control === 'seek') { p.element(control).value = '70'; p.element(control).oninput(); }
  else if (control === 'speed') p.element(control).onchange();
  else p.element(control).onclick();
  if (control === 'original') p.ready(30);
  p.at(80);
  assert.equal(p.run('mode'), control === 'original' ? 'short' : 'original', control);
}
const clipped = player();
clipped.run('current.original.duration=55');
clipped.element('context').onclick(); clipped.ready(55);
clipped.audio.currentTime = 55; clipped.audio.ended = true; clipped.emit('ended');
assert.equal(clipped.run('mode'), 'short');
clipped.ready(30);
assert.equal(clipped.audio.currentTime, 12);
const fullOriginal = player();
fullOriginal.element('original').onclick(); fullOriginal.ready(100);
assert.equal(fullOriginal.element('context').disabled, true);
fullOriginal.element('context').onclick();
assert.equal(fullOriginal.run('mode'), 'original');
const p = player();
p.element('context').onclick();
const staleMetadata = p.audio.onloadedmetadata;
p.run("select({key:'two',name:'two.wav',duration:25},false)");
staleMetadata();
assert.equal(p.run('mediaReady'), false);
p.ready(25); p.at(20);
assert.equal(p.run('current.key'), 'two');
assert.equal(p.run('mode'), 'short');
assert.equal(p.audio.paused, true);
const returning = player(true);
returning.element('context').onclick(); returning.ready(100); returning.at(62);
const staleReturn = returning.audio.onloadedmetadata;
returning.run("select({key:'two',name:'two.wav',duration:25},false)");
staleReturn();
assert.equal(returning.run('mediaReady'), false);
returning.ready(25);
assert.equal(returning.audio.currentTime, 0);
assert.equal(returning.audio.paused, true);
console.log('Passed: context bounds, paused/playing anchor return, endpoint return, transport cancellation, full-original mode and stale metadata.');

const filterPlayer=player(false);
filterPlayer.run(`current.version='short';current.recording_id='one';const longItem={key:'long-one',name:'one-long.wav',version:'long',recording_id:'one',duration:70,original:current.original};longItem.original={...current.original,segments:[{shortStart:0,shortEnd:70,originalStart:0,originalEnd:70}]};allRecordings=[current,longItem];`);
assert.equal(filterPlayer.element('long-versions').checked,false);
filterPlayer.element('long-versions').checked=true;filterPlayer.element('long-versions').onchange();filterPlayer.ready(70);
assert.equal(filterPlayer.run('current.version'),'long');
assert.equal(filterPlayer.audio.currentTime,52);
assert.equal(filterPlayer.audio.paused,true);
assert.equal(filterPlayer.run('recordings.length'),1);
filterPlayer.element('long-versions').checked=false;filterPlayer.element('long-versions').onchange();filterPlayer.ready(30);
assert.equal(filterPlayer.run('current.version'),'short');
assert.equal(filterPlayer.audio.currentTime,12);
assert.equal(filterPlayer.audio.paused,true);
console.log('Passed: default-off filter, paired Short/Long position conversion and paused state.');
