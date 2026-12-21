const RecordingGroups = {
  byDay(recordings, recordingTime) {
    const days = new Map();
    const entries = recordings.map(item => ({item, time: recordingTime(item.name)}));
    entries.sort((a, b) => (a.time?.order ?? Infinity) - (b.time?.order ?? Infinity) || a.item.name.localeCompare(b.item.name));
    for (const {item, time} of entries) {
      const key = time ? new Date(time.order).toISOString().slice(0, 10) : null;
      if (!days.has(key)) {
        const label = time ? new Intl.DateTimeFormat('en-GB', {
          day: '2-digit', month: 'short', year: 'numeric', timeZone: 'UTC'
        }).format(new Date(time.order)) : 'Recording date unknown';
        days.set(key, {key, label, recordings: []});
      }
      days.get(key).recordings.push(item);
    }
    return [...days.values()].sort((a, b) => a.key === null ? 1 : b.key === null ? -1 : b.key.localeCompare(a.key));
  },
  Folds: class {
    constructor() {
      this.open = new Map();
      this.manual = new Set();
      this.newest = null;
    }
    sync(groups) {
      const newest = groups.find(group => group.key !== null)?.key;
      for (const {key} of groups) {
        if (!this.open.has(key)) {
          this.open.set(key, key !== null && (this.newest === null ? key === newest : key > this.newest));
        }
        if (key !== null && key < newest && !this.manual.has(key)) this.open.set(key, false);
      }
      if (newest && (this.newest === null || newest > this.newest)) this.newest = newest;
    }
    isOpen(key) { return this.open.get(key) === true; }
    setOpen(key, open) { this.open.set(key, open); this.manual.add(key); }
  }
};
if (typeof module !== 'undefined') module.exports = RecordingGroups;
