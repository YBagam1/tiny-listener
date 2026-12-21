// Map between the shortened WAV and the original using retained audio intervals.
const Timeline = {
  contextWindow(segments, seconds, duration) {
    const center = Math.min(duration, this.toOriginal(segments, seconds));
    return {start: Math.max(0, center - 10), end: Math.min(duration, center + 10)};
  },
  toOriginal(segments, seconds) {
    const position = Math.max(0, seconds);
    for (const segment of segments) {
      if (position < segment.shortEnd) {
        return segment.originalStart + Math.max(0, position - segment.shortStart);
      }
    }
    return segments[segments.length - 1].originalEnd;
  },
  toShort(segments, seconds) {
    for (const segment of segments) {
      if (seconds < segment.originalStart) return segment.shortStart;
      if (seconds < segment.originalEnd) return segment.shortStart + Math.max(0, seconds - segment.originalStart);
    }
    return segments[segments.length - 1].shortEnd;
  }
};
if (typeof module !== 'undefined') module.exports = Timeline;
