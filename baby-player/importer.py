"""One local, sequential recording import job; mounted originals are read only."""
import csv
import hashlib
import json
import math
import os
import plistlib
import stat
import subprocess
import sys
import tempfile
import threading
import time
import wave
from contextlib import nullcontext
from pathlib import Path


SYSTEM_VOLUMES = {'macintosh hd', 'macintosh hd - data', 'data', 'preboot', 'recovery', 'vm', 'update'}
GENERATED = {'final', 'processed', 'logs'}


def is_link(path):
    return path.is_symlink() or (os.name == 'nt' and path.is_junction())


def windows_volumes():
    from ctypes import windll
    for volume in os.listvolumes():
        try:
            for drive in os.listmounts(volume):
                root = Path(drive)
                # DRIVE_REMOVABLE only. Do not recurse into fixed or network drives.
                if root.is_absolute() and root == Path(root.anchor) and windll.kernel32.GetDriveTypeW(drive) == 2:
                    yield root, volume
        except OSError:
            continue


def signature(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def validate_wav(path):
    with wave.open(str(path), 'rb') as audio:
        remaining = audio.getnframes()
        if not remaining or audio.getcomptype() != 'NONE':
            raise ValueError('Empty or unsupported WAV')
        duration = remaining / audio.getframerate()
        width = audio.getnchannels() * audio.getsampwidth()
        while remaining:
            count = min(remaining, 65536)
            if len(audio.readframes(count)) != count * width:
                raise ValueError('Incomplete WAV')
            remaining -= count
    return duration


def validate_result(archive, final, mapping, settings):
    if any(is_link(path) for path in [archive, final, mapping, settings]):
        raise ValueError("Linked output is not a completed import")
    original_duration, duration = validate_wav(archive), validate_wav(final)
    try:
        result = json.loads(settings.read_text())
        reported_original = float(result["original_seconds"])
        reported_output = float(result["output_seconds"])
        if (not all(math.isfinite(value) for value in [reported_original, reported_output]) or
                abs(reported_original - original_duration) > .001 or abs(reported_output - duration) > .001):
            raise ValueError("Settings do not match the audio")
        previous_short = previous_original = 0
        with mapping.open(newline="") as data:
            for row in csv.DictReader(data):
                a, b, c, d = [float(row[name]) for name in ["output_start_seconds", "output_end_seconds",
                                                           "original_start_seconds", "original_end_seconds"]]
                if (not all(math.isfinite(v) for v in [a, b, c, d]) or
                        not 0 <= a < b or not 0 <= c < d or abs(a - previous_short) > .001 or
                        c < previous_original - .001 or abs((b-a) - (d-c)) > .001 or
                        d > original_duration + .001):
                    raise ValueError("Invalid time map")
                previous_short, previous_original = b, d
        if not previous_short or abs(previous_short - duration) > .001:
            raise ValueError("Incomplete time map")
    except (KeyError, TypeError, csv.Error) as error:
        raise ValueError("Invalid processing metadata") from error


def digest_file(path):
    digest = hashlib.sha256()
    with path.open('rb') as data:
        for chunk in iter(lambda: data.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


class Importer:
    def __init__(self, output, downloads=None, volumes=None, script=None, runner=None):
        self.output = Path(output)
        self.downloads = Path(downloads) if downloads is not None else Path.home() / 'Downloads'
        self.volumes = Path(volumes) if volumes is not None else None
        self.script = Path(script) if script is not None else Path(__file__).resolve().parents[1] / 'shorten_audio.py'
        self.runner = runner or self.run_script
        self.volume_ids = {}
        self.source_cache = {}
        self.lock = threading.Lock()
        self.state = dict(status='idle', imported=0, skipped=0, failed=0, message='')

    def snapshot(self):
        with self.lock:
            return self.state.copy()

    def update(self, **values):
        with self.lock:
            self.state.update(values)

    def start(self):
        with self.lock:
            if self.state['status'] == 'running':
                return False
            self.state = dict(status='running', imported=0, skipped=0, failed=0,
                              message='Finding recordings in Downloads and mounted media…')
            threading.Thread(target=self.work, daemon=True).start()
        return True

    def external_media(self, root):
        # diskutil excludes internal APFS volumes and mounted installer disk images.
        self.volume_ids.pop(root, None)
        try:
            info = plistlib.loads(subprocess.run(
                ['/usr/sbin/diskutil', 'info', '-plist', str(root)], check=True,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10).stdout)
            protocol = str(info.get('BusProtocol', '')).lower()
            accepted = (info.get('Internal') is False and bool(protocol) and
                        'disk image' not in protocol and not info.get('DiskImage'))
            if accepted and info.get('VolumeUUID'):
                self.volume_ids[root] = str(info['VolumeUUID'])
            return accepted
        except (OSError, ValueError, plistlib.InvalidFileException, subprocess.SubprocessError):
            return False

    def volume_roots(self):
        try:
            if self.volumes is None and os.name == 'nt':
                self.volume_ids = dict(windows_volumes())
                yield from self.volume_ids
                return
            roots = sorted((self.volumes or Path('/Volumes')).iterdir())
        except OSError:
            return
        for root in roots:
            try:
                if (root.name.startswith('.') or root.name.lower() in SYSTEM_VOLUMES or
                        is_link(root) or not root.is_dir() or not os.path.ismount(root) or
                        root.stat().st_dev == Path('/').stat().st_dev or not self.external_media(root)):
                    continue
                yield root
            except OSError:
                continue

    def candidates(self):
        try:
            for path in sorted(self.downloads.iterdir()):
                if not path.name.startswith('.') and path.suffix.lower() == '.wav':
                    yield path, True
        except OSError:
            self.update(message='Downloads could not be fully read; checking mounted media…')
        for root in self.volume_roots():
            for directory, folders, files in os.walk(root, followlinks=False):
                folders[:] = sorted(name for name in folders if not name.startswith('.') and
                                    name.lower() not in GENERATED and
                                    name.lower() not in {'$recycle.bin', 'system volume information'} and
                                    not is_link(Path(directory) / name))
                for name in sorted(files):
                    if not name.startswith('.') and Path(name).suffix.lower() == '.wav':
                        yield Path(directory) / name, False

    def source_key(self, source):
        for root, volume_id in self.volume_ids.items():
            try:
                return json.dumps([volume_id, source.relative_to(root).as_posix()])
            except ValueError:
                continue
        return None

    def remember_source(self, source, digest, before):
        key = self.source_key(source)
        if key is None:
            return
        self.source_cache[key] = dict(sha256=digest, signature=list(before[1:]))
        index = self.output / 'logs' / 'import-source-index.json'
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', dir=index.parent, prefix='.source-index-', delete=False) as data:
                temporary = Path(data.name)
                json.dump(dict(version=1, sources=self.source_cache), data)
                data.write('\n')
            os.replace(temporary, index)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def copy_stable(self, source, destination=None):
        if any(is_link(parent) for parent in (source, *source.parents)):
            raise ValueError('Symbolic links are skipped')
        before = source.lstat()
        flags = os.O_BINARY if os.name == 'nt' else os.O_NOFOLLOW | os.O_NONBLOCK
        descriptor = os.open(source, os.O_RDONLY | flags)
        digest = hashlib.sha256()
        with os.fdopen(descriptor, 'rb') as original, (destination.open('xb') if destination else nullcontext()) as copied:
            # Windows can report different ctimes for a path and its open handle.
            opened = os.fstat(original.fileno())
            if not os.path.samestat(before, opened) or signature(before) != signature(source.lstat()):
                raise ValueError('Source changed while opening')
            if not stat.S_ISREG(before.st_mode) or not before.st_size or time.time_ns() - before.st_mtime_ns < 2_000_000_000:
                raise ValueError('Recording is still changing; try again later')
            for chunk in iter(lambda: original.read(1024 * 1024), b''):
                digest.update(chunk)
                if copied is not None:
                    copied.write(chunk)
            if signature(opened) != signature(os.fstat(original.fileno())):
                raise ValueError('Recording changed while copying')
        time.sleep(.2)
        if signature(before) != signature(source.lstat()):
            raise ValueError('Recording changed while copying')
        if destination is not None:
            validate_wav(destination)
        return digest.hexdigest(), signature(before)

    def run_script(self, source, output):
        # Audio stays local. Discard command output; the browser only polls job state.
        subprocess.run([sys.executable, str(self.script), str(source), '--output', str(output)],
                       check=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)

    def available_stem(self, source, digest):
        stem = source.stem[:100]
        candidate = stem
        counter = 0
        occupied = {path.name.casefold() for folder in GENERATED for path in (self.output / folder).iterdir()}
        while (any(candidate.casefold()+'-'+v+'.wav' in occupied for v in ['short','long','speech']) or
               candidate.casefold() + '-original.wav' in occupied or
               any(name.startswith(candidate.casefold() + '-') for name in occupied if not name.endswith('.wav'))):
            counter += 1
            candidate = stem + '-' + digest[:16] + (f'-{counter}' if counter > 1 else '')
        return candidate

    def prepare(self):
        if any(is_link(path) for path in (self.output, *self.output.parents)):
            raise ValueError('Output folders must not be symbolic links')
        self.output.mkdir(parents=True, exist_ok=True)
        for folder in GENERATED:
            path = self.output / folder
            if is_link(path):
                raise ValueError('Output folders must not be symbolic links')
            path.mkdir(exist_ok=True)

    def known_hashes(self):
        known = set()
        for path in (self.output / 'processed').iterdir():
            if is_link(path) or not path.is_file() or path.suffix.lower() != '.wav':
                continue
            try:
                if not path.stem.lower().endswith('-original'):
                    continue
                stem = path.stem[:-len('-original')]
                for version in ['short', 'long']:
                    prefix = stem+'-'+version
                    validate_result(path, self.output/'final'/(prefix+'.wav'), self.output/'logs'/(prefix+'-time-map.csv'), self.output/'logs'/(prefix+'-settings.json'))
                known.add(digest_file(path))
            except (OSError, ValueError, wave.Error, EOFError):
                continue
        return known

    def import_one(self, source, remove_original, working, known):
        if any(is_link(parent) for parent in (source, *source.parents)):
            raise ValueError('Symbolic links are skipped')
        info = source.lstat()
        if not stat.S_ISREG(info.st_mode) or not info.st_size or time.time_ns() - info.st_mtime_ns < 2_000_000_000:
            raise ValueError('Empty or changing recording; try again later')
        entry = self.source_cache.get(self.source_key(source), {})
        # Inodes/timestamps are reusable only within the same persistent volume UUID.
        if (isinstance(entry, dict) and entry.get('signature') == list(signature(info)[1:]) and
                isinstance(entry.get('sha256'), str) and entry['sha256'] in known):
            return 'skipped'
        digest, before = self.copy_stable(source)
        if digest in known:
            self.remember_source(source, digest, before)
            return 'skipped'
        copied = working / 'source.wav'
        copied_digest, copied_before = self.copy_stable(source, copied)
        if copied_digest != digest or copied_before != before:
            raise ValueError('Source changed after hashing; source kept.')
        stem = self.available_stem(source, digest)
        staged = working / (stem + '.wav')
        copied.rename(staged)
        result = working / 'result'
        result.mkdir()
        self.update(message='Loading ' + source.name + '…')
        self.runner(staged, result)
        archive = result / 'processed' / (stem + '-original.wav')
        finals = [result/'final'/(stem+'-'+version+'.wav') for version in ['short','long']]
        for version, final in zip(['short','long'], finals):
            prefix=stem+'-'+version
            mapping=result/'logs'/(prefix+'-time-map.csv')
            settings=result/'logs'/(prefix+'-settings.json')
            validate_result(archive, final, mapping, settings)
            metadata=json.loads(settings.read_text());metadata.update(source=str(source),source_sha256=digest)
            if not remove_original:
                metadata['usb_modified_ns'] = before[3]
            settings.write_text(json.dumps(metadata,indent=2)+'\n')
        if digest_file(archive) != digest:
            raise ValueError('Processing did not produce a complete matching result')
        if signature(source.lstat()) != before or digest_file(source) != digest or signature(source.lstat()) != before:
            raise ValueError('Source changed during processing; try again later')
        published = []
        try:
            # Exclusive hard links prevent overwriting even if another process creates a name.
            # Publish the playable WAV last, once its original and mapping are available.
            files = sorted(path for path in result.rglob('*') if path.is_file() and path not in finals)
            files.extend(finals)
            for path in files:
                target = self.output / path.relative_to(result)
                os.link(path, target)
                published.append(target)
        except OSError:
            for path in reversed(published):
                path.unlink()
            raise
        known.add(digest)
        self.remember_source(source, digest, before)
        if remove_original:
            # The script already archived the staged bytes. Remove Downloads only after success.
            if signature(source.lstat()) != before:
                raise ValueError('Source changed after processing; original left in Downloads')
            source.unlink()
        return 'imported'

    def work(self):
        try:
            self.prepare()
            try:
                index = json.loads((self.output / 'logs' / 'import-source-index.json').read_text())
                self.source_cache = index['sources'] if index['version'] == 1 and isinstance(index['sources'], dict) else {}
            except (OSError, ValueError, KeyError, TypeError):
                self.source_cache = {}
            known = self.known_hashes()
            for source, remove_original in self.candidates():
                self.update(message='Checking ' + source.name)
                try:
                    with tempfile.TemporaryDirectory(prefix='.recording-import-', dir=self.output) as working:
                        result = self.import_one(source, remove_original, Path(working), known)
                    self.update(**{result: self.snapshot()[result] + 1})
                except (OSError, ValueError, wave.Error, EOFError, subprocess.SubprocessError) as error:
                    print(f'Could not import {source.name!r}: {error!r}', file=sys.stderr, flush=True)
                    self.update(failed=self.snapshot()['failed'] + 1)
            state = self.snapshot()
            self.update(status='done', message=f"Finished: {state['imported']} loaded, {state['skipped']} already imported, "
                        f"{state['failed']} skipped or failed. Newly copied or incomplete files can be retried later.")
        except Exception as error:
            self.update(status='error', message='Import stopped: ' + str(error))
