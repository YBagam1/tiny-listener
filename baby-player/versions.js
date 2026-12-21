const RecordingVersions = {
  kind(item) { return item.version || (/(?:-long|-balanced-speech)\.wav$/i.test(item.name) ? 'long' : 'short'); },
  id(item) { return item.recording_id || item.name.replace(/-(?:balanced-speech|speech|short|long)\.wav$/i, ''); },
  label(item) { return this.kind(item) === 'long' ? 'Long' : 'Short'; },
  filter(items, long) { return items.filter(item => this.kind(item) === (long ? 'long' : 'short')); }
};
if (typeof module !== 'undefined') module.exports = RecordingVersions;
