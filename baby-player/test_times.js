const assert=require('node:assert/strict');
const RecordingVersions=require('./versions.js');
const fs=require('node:fs');
const vm=require('node:vm');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const helpers=html.slice(html.indexOf('function recordingTime('),html.indexOf('const format='));
const context={clockCorrection:null,RecordingVersions};
vm.runInNewContext(helpers,context);
const files=['R20250116-010000-speech.wav','R20250115-230000-speech.wav','R20250116-000000-speech.wav','R20250115-220000-speech.wav'].map(name=>({name})).sort(context.chronological);
assert.equal(files[0].name,'R20250115-220000-speech.wav');
assert.equal(files[2].name,'R20250116-000000-speech.wav');
assert.match(context.recordingTitle(files[0]),/15 Jan 2025.*22:00:00/);
assert.equal(context.recordingTime('R20250230-250000-speech.wav'),null);
assert.equal(context.recordingTime('other.wav'),null);
context.clockCorrection={offset_seconds:3600};
assert.match(context.recordingTitle(files[0]),/≈ 15 Jan 2025.*23:00/);
assert.match(context.recordingTitle(files[2]),/≈ 16 Jan 2025.*01:00/);
const start=context.recordingTime('R20250115-120000.WAV').order;
assert.equal(start,Date.UTC(2025,0,15,13,0));
assert.equal(start+90000,Date.UTC(2025,0,15,13,1,30));
assert.equal([...files,{name:'unknown.wav'}].sort(context.chronological).at(-1).name,'unknown.wav');
console.log('Passed: filename validation, chronological order, approximate clock correction and anchor end time.');

context.clockCorrection = null;
for (const name of ['20250115_120000.WAV','REC_2025-01-15_12-00-00-short.wav','20250115120000-long.wav','REC2025.01.15 12.00.00.wav']) {
 assert.equal(context.recordingTime(name).order,Date.UTC(2025,0,15,12),name);
}
assert.equal(context.recordingTime('REC_20250115_250000.wav'),null);
assert.equal(context.recordingTime('REC_0001-short.wav'),null);
context.clockCorrection={offset_seconds:3600, starts:{REC_0001:Date.UTC(2025,0,15,23,59)/1000}};
for(const version of ['long','short']) assert.equal(context.recordingTime('REC_0001-'+version+'.wav').order,Date.UTC(2025,0,15,23,59));
context.clockCorrection.usbStarts=new Map([['REC_0002',Date.UTC(2025,0,15,23,45)/1000]]);
assert.equal(context.recordingTime('REC_0002-short.wav'),null);
context.clockCorrection.usb_offset_seconds=1800;
assert.equal(context.recordingTime('REC_0002-long.wav').order,Date.UTC(2025,0,16,0,15));
assert.equal(context.recordingTime('REC_0003-short.wav'),null);
console.log('Passed: additional filename formats, single-recording times and opt-in USB estimates.');
