#!/usr/bin/env python3
"""Create Short and Long WAVs with original-time maps, then archive the Original."""
import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

def tool_path(name):
    if os.name == 'nt':
        from windows_tools import tool_path as windows_tool_path
        return windows_tool_path(name)
    found=shutil.which(name)
    choices=([Path(found)] if found else [])+[Path(prefix)/'bin'/name for prefix in ['/opt/homebrew','/usr/local']]
    return next((p for p in choices if p.is_file()),choices[-1])


FFMPEG = tool_path('ffmpeg')
VAD = tool_path('whisper-vad-speech-segments')
MODEL = Path(__file__).resolve().parent/'baby-player'/'assets'/'ggml-silero-v6.2.0.bin'
FILTER = 'highpass=f=80,afftdn=nr=8:nf=-45:tn=1:gs=5,dynaudnorm=f=500:g=31:p=0.9:m=4:r=0.15:t=0.01'


def merge(intervals, gap=0):
    result = []
    for a, b in sorted(intervals):
        if result and a <= result[-1][1] + gap:
            result[-1] = (result[-1][0], max(b, result[-1][1]))
        else:
            result.append((a, b))
    return result


def detect(audio, output, stem, label, threshold, padding, rate, frames):
    name = stem + '-' + label + '-vad'
    with (output / (name + '.txt')).open('w') as stdout, (output / (name + '.log')).open('w') as stderr:
        subprocess.run([str(VAD), '--vad-model', str(MODEL), '--file', str(audio),
                        '--vad-threshold', str(threshold), '--vad-min-speech-duration-ms', '150',
                        '--vad-min-silence-duration-ms', '300', '--vad-speech-pad-ms', '0',
                        '--no-prints'], stdout=stdout, stderr=stderr, check=True)
    text = (output / (name + '.txt')).read_text()
    found = re.findall(r'Speech segment \d+: start = ([\d.]+), end = ([\d.]+)', text)
    reported = re.search(r'Detected (\d+) speech segments', text)
    if not reported or len(found) != int(reported[1]):
        raise ValueError('Unexpected detector output; inspect ' + str(output))
    intervals = []
    for a, b in found:
        # This executable reports centiseconds, not seconds.
        a, b = float(a)/100, float(b)/100
        if not 0 <= a < b <= frames/rate + .02:
            raise ValueError('Detector timestamps are outside the recording')
        intervals.append((max(0, round((a-padding)*rate)), min(frames, round((b+padding)*rate))))
    return intervals


def export(cleaned, destination, mapping, keep):
    cursor = 0
    with wave.open(str(cleaned), 'rb') as reader, wave.open(str(destination), 'wb') as writer, mapping.open('w', newline='') as f:
        rate = reader.getframerate()
        writer.setparams(reader.getparams())
        table = csv.writer(f)
        table.writerow(['segment', 'output_start_seconds', 'output_end_seconds', 'original_start_seconds', 'original_end_seconds'])
        for i, (a, b) in enumerate(keep, 1):
            reader.setpos(a)
            remaining = b-a
            while remaining:
                count = min(remaining, rate*30)
                data = reader.readframes(count)
                if len(data) != count*2:
                    raise ValueError('Incomplete cleaned WAV')
                writer.writeframesraw(data)
                remaining -= count
            table.writerow([i, cursor/rate, (cursor+b-a)/rate, a/rate, b/rate])
            cursor += b-a
    with wave.open(str(destination), 'rb') as check:
        assert check.getnframes() == cursor
    return cursor/rate


def profile_files(output, stem, version):
    prefix = stem+'-'+version
    return (output/'final'/(prefix+'.wav'), output/'logs'/(prefix+'-time-map.csv'),
            output/'logs'/(prefix+'-settings.json'))


def process(source, output, threshold, padding, stem=None):
    stem = stem or source.stem
    with wave.open(str(source), 'rb') as reader:
        source_duration = reader.getnframes()/reader.getframerate()
    completed = {}
    for version in ['short', 'long']:
        final, mapping, settings = profile_files(output, stem, version)
        if any(p.exists() for p in [final, mapping, settings]):
            if not all(p.is_file() for p in [final, mapping, settings]):
                raise ValueError('Incomplete '+version+' outputs already exist for '+stem)
            result = json.loads(settings.read_text())
            with wave.open(str(final), 'rb') as audio:
                duration = audio.getnframes()/audio.getframerate()
            if (duration <= 0 or abs(result['original_seconds']-source_duration) > .001 or
                    abs(result['output_seconds']-duration) > .001 or
                    result.get('threshold', .4) != threshold or result.get('padding_seconds', .75) != padding):
                raise ValueError('Existing '+version+' results do not match this recording/settings')
            completed[version] = result
    if len(completed) == 2:
        return
    before = source.stat()
    print('Reducing noise locally...', flush=True)
    with tempfile.TemporaryDirectory(prefix='.working-', dir=output/'logs') as working:
        cleaned = Path(working)/'cleaned.wav'
        with (output/'logs'/(stem+'-versions-cleanup.log')).open('w') as log:
            subprocess.run([str(FFMPEG), '-nostdin', '-hide_banner', '-i', str(source), '-ac', '1',
                            '-af', FILTER, '-ar', '16000', '-c:a', 'pcm_s16le', str(cleaned)],
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        with wave.open(str(cleaned), 'rb') as reader:
            rate, frames = reader.getframerate(), reader.getnframes()
            assert reader.getnchannels() == 1 and reader.getsampwidth() == 2
        if not frames or abs(frames/rate-source_duration) > 1/rate:
            raise ValueError('Empty recording or cleanup changed its duration')
        if 'short' in completed:
            with profile_files(output, stem, 'short')[1].open() as data:
                short_keep = [(round(float(row['original_start_seconds'])*rate), round(float(row['original_end_seconds'])*rate)) for row in csv.DictReader(data)]
        else:
            intervals = []
            for label, audio in [('original', source), ('cleaned', cleaned)]:
                intervals.extend(detect(audio, output/'logs', stem+'-short', label, threshold, padding, rate, frames))
            short_keep = merge(intervals, round(.5*rate))
        if not short_keep:
            raise ValueError('No speech detected. Try a lower --threshold; source kept.')
        profiles = {'short': short_keep}
        if 'long' not in completed:
            boosted = Path(working)/'detection.wav'
            with (output/'logs'/(stem+'-long-boost.log')).open('w') as log:
                subprocess.run([str(FFMPEG), '-nostdin', '-hide_banner', '-i', str(source), '-ac', '1',
                                '-af', 'highpass=f=80,volume=4,alimiter=limit=0.95:level=0:latency=1',
                                '-ar', '16000', '-c:a', 'pcm_s16le', str(boosted)], stdout=log, stderr=subprocess.STDOUT, check=True)
            with wave.open(str(boosted), 'rb') as reader:
                assert reader.getnframes() == frames
            extra = detect(boosted, output/'logs', stem+'-long', 'boosted', threshold, padding, rate, frames)
            profiles['long'] = merge(short_keep+extra, round(.5*rate))
            assert all(any(a <= x and b >= y for a,b in profiles['long']) for x,y in short_keep)
        for version, keep in profiles.items():
            if version in completed:
                continue
            final, mapping, settings = profile_files(output, stem, version)
            seconds = export(cleaned, final, mapping, keep)
            after = source.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ValueError('Source changed during processing; source kept.')
            result = dict(source=str(source), profile=version, original_seconds=frames/rate,
                          output_seconds=seconds, sections=len(keep), threshold=threshold,
                          padding_seconds=padding, merge_gap_seconds=.5, cleanup_filter=FILTER,
                          detection_gain=4 if version == 'long' else 1,
                          warning='May retain noise and miss faint/toddler speech. No transcription performed.')
            settings.write_text(json.dumps(result, indent=2)+'\n')
            print(f'{version.title()}: {frames/rate/60:.2f} min -> {seconds/60:.2f} min: {final}', flush=True)


def move_processed(source, output):
    for version in ['short', 'long']:
        final, mapping, settings = profile_files(output, source.stem, version)
        result = json.loads(settings.read_text())
        with wave.open(str(source), 'rb') as original, wave.open(str(final), 'rb') as audio:
            if (abs(result['original_seconds']-original.getnframes()/original.getframerate()) > .001 or
                    abs(result['output_seconds']-audio.getnframes()/audio.getframerate()) > .001 or not mapping.is_file()):
                raise ValueError('Incomplete '+version+' result; source kept.')
    destination = output/'processed'/(source.stem+'-original'+source.suffix)
    # Exclusive linking leaves both files intact if an archive already has this name.
    os.link(source, destination)
    source.unlink()
    print('Original moved to: '+str(destination), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog='Creates processed, final and logs folders. Originals move only after success.')
    parser.add_argument('recording', type=Path, help='WAV file or folder of WAV files (no subfolders)')
    parser.add_argument('-o', '--output', type=Path, help='Parent folder for processed, final and logs (default: input folder)')
    parser.add_argument('--threshold', type=float, default=.4, help='Speech threshold; lower keeps more (default: 0.4)')
    parser.add_argument('--padding', type=float, default=.75, help='Extra seconds around speech (default: 0.75)')
    args = parser.parse_args()
    source = args.recording.expanduser().resolve()
    output_root = args.output.expanduser().resolve() if args.output else None
    if not source.is_file() and not source.is_dir():
        parser.error('File or folder not found: ' + str(source))
    if not 0 < args.threshold < 1 or not 0 <= args.padding <= 30:
        parser.error('Threshold must be between 0 and 1; padding must be 0–30 seconds')
    for tool in [FFMPEG, VAD, MODEL]:
        if not tool.is_file():
            parser.error('Missing installed dependency: ' + str(tool))
    assert merge([(10, 20), (0, 5), (4, 9)], 1) == [(0, 20)]
    assert merge([(0, 5), (8, 10)], 1) == [(0, 5), (8, 10)]
    output_root = output_root or (source if source.is_dir() else source.parent)
    for folder in ['processed', 'final', 'logs']:
        (output_root/folder).mkdir(parents=True, exist_ok=True)
    if source.is_file():
        process(source, output_root, args.threshold, args.padding)
        move_processed(source, output_root)
        return
    recordings = sorted(p for p in source.iterdir() if p.is_file() and p.suffix.lower() == '.wav')
    if not recordings:
        print('No WAV files directly inside: ' + str(source))
        return
    done = reused = failed = 0
    for i, recording in enumerate(recordings, 1):
        print(f'[{i}/{len(recordings)}] {recording.name}', flush=True)
        try:
            existing = all(profile_files(output_root, recording.stem, version)[2].exists() for version in ['short','long'])
            process(recording, output_root, args.threshold, args.padding)
            move_processed(recording, output_root)
            if existing:
                reused += 1
            else:
                done += 1
        except (OSError, ValueError, TypeError, wave.Error, subprocess.CalledProcessError) as error:
            print('Failed: ' + str(error), flush=True)
            failed += 1
    print(f'Batch finished: {done} completed, {reused} existing results archived, {failed} failed.')
    if failed:
        raise SystemExit(1)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, TypeError, wave.Error, subprocess.CalledProcessError) as error:
        raise SystemExit('Failed: ' + str(error))
