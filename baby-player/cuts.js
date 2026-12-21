// Adjoining sections have no cut; an original duration also reveals omitted edges.
const Cuts = {
  gaps(segments, originalDuration) {
    const gaps = [];
    const edges = segments.length && Number.isFinite(originalDuration);
    if (edges && segments[0].originalStart > 0) {
      gaps.push({shortTime: 0, originalStart: 0, originalEnd: segments[0].originalStart, removed: segments[0].originalStart});
    }
    for (let i = 1; i < segments.length; i++) {
      const start = segments[i - 1].originalEnd, end = segments[i].originalStart;
      if (end > start) gaps.push({shortTime: segments[i].shortStart, originalStart: start, originalEnd: end, removed: end - start});
    }
    const last = segments[segments.length - 1];
    if (edges && originalDuration > last.originalEnd) {
      gaps.push({shortTime: last.shortEnd, originalStart: last.originalEnd, originalEnd: originalDuration, removed: originalDuration - last.originalEnd});
    }
    return gaps;
  },
  markers(segments, mode, duration, originalDuration) {
    if (!(duration > 0) || !Number.isFinite(duration)) return [];
    return this.gaps(segments, originalDuration).map(gap => ({
      ...gap,
      startPercent: 100 * (mode === 'original' ? gap.originalStart : gap.shortTime) / duration,
      endPercent: 100 * (mode === 'original' ? gap.originalEnd : gap.shortTime) / duration
    }));
  }
};
if (typeof module !== 'undefined') module.exports = Cuts;
