"""Fixture-only checks: python3 -m unittest -v test_importer.py."""
import http.client
from datetime import datetime
import recording_clock
import json
import os
import plistlib
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
import wave
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import Mock, patch

from importer import Importer, windows_volumes
from server import Player


def wav(path, sample=1):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as audio:
        audio.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
        audio.writeframes(bytes([sample, 0]) * 800)
    old = time.time() - 10
    os.utime(path, (old, old))
    return path


def fake_runner(source, output):
    for folder in ['final', 'processed', 'logs']:
        (output / folder).mkdir(parents=True, exist_ok=True)
    for version in ['short','long']:
        prefix=source.stem+'-'+version
        shutil.copyfile(source, output/'final'/(prefix+'.wav'))
        (output/'logs'/(prefix+'-time-map.csv')).write_text('segment,output_start_seconds,output_end_seconds,original_start_seconds,original_end_seconds\n1,0,0.1,0,0.1\n')
        (output/'logs'/(prefix+'-settings.json')).write_text(json.dumps({'original_seconds':.1,'output_seconds':.1}))
    source.rename(output / 'processed' / (source.stem + '-original.wav'))


class ImportChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.downloads = self.root / 'downloads'
        self.downloads.mkdir()
        self.media = self.root / 'volumes' / 'recorder'
        self.media.mkdir(parents=True)
        self.output = self.root / 'output'
        self.importer = Importer(self.output, self.downloads, self.root / 'volumes', runner=fake_runner)
        # These are temp directories, not real mounted media.
        self.importer.volume_roots = lambda: iter([self.media])

    def link(self, path, target):
        try:
            path.symlink_to(target, target_is_directory=target.is_dir())
        except OSError as error:
            if getattr(error, 'winerror', None) == 1314:
                self.skipTest('Creating symbolic links requires Windows Developer Mode or administrator rights')
            raise

    def test_windows_only_removable_drive_roots(self):
        fixed, removable = self.root.anchor, self.root.anchor
        if os.name == 'nt':
            fixed, removable = 'C:\\', 'E:\\'
        with patch('os.listvolumes', create=True, return_value=['system','unavailable','recorder']), \
                patch('os.listmounts', create=True, side_effect=[[fixed],OSError(),[str(self.root),removable]]), \
                patch('ctypes.windll', create=True) as windows:
            windows.kernel32.GetDriveTypeW.side_effect = [3,2]
            self.assertEqual(list(windows_volumes()), [(Path(removable),'recorder')])

    def run_job(self):
        self.assertTrue(self.importer.start())
        limit = time.monotonic() + 5
        while self.importer.snapshot()['status'] == 'running' and time.monotonic() < limit:
            time.sleep(.01)
        result = self.importer.snapshot()
        self.assertEqual(result['status'], 'done', result)
        return result

    def test_downloads_media_dedup_collisions_and_scan_boundaries(self):
        source = wav(self.downloads / 'R20251012-061355.WAV', 1)
        payload = source.read_bytes()
        mounted = wav(self.media / 'nested' / source.name, 2)
        mounted_payload = mounted.read_bytes()
        duplicate = wav(self.media / 'same-bytes.wav', 1)
        for folder in ['final', 'processed', 'logs', '.hidden']:
            wav(self.media / folder / 'excluded.wav', 3)
        wav(self.downloads / 'nested' / 'not-direct.wav', 4)
        self.link(self.media / 'linked.wav', source)
        self.link(self.media / 'linked-folder', self.downloads)
        result = self.run_job()
        self.assertEqual((result['imported'], result['skipped'], result['failed']), (2, 1, 1))
        self.assertFalse(source.exists())
        self.assertEqual(mounted.read_bytes(), mounted_payload)
        self.assertEqual(duplicate.read_bytes(), payload)
        finals = sorted((self.output / 'final').glob('*.wav'))
        self.assertEqual(len(finals), 4)
        self.assertTrue(all(p.name.startswith('R20251012-061355') for p in finals))
        self.assertEqual({p.read_bytes() for p in finals}, {payload, mounted_payload})
        self.assertEqual(len(list((self.output / 'processed').glob('*.wav'))), 2)
        self.assertFalse(list(self.output.glob('.recording-import-*')))
        result = self.run_job()
        self.assertEqual(result['imported'], 0)
        self.assertEqual(result['skipped'], 2)
        # Reconstructing the manager also deduplicates from completed archives.
        another = Importer(self.output, self.downloads, self.root / 'missing', runner=fake_runner)
        self.assertEqual(len(another.known_hashes()), 2)

    def test_malformed_recent_truncated_and_symlink(self):
        (self.downloads / 'malformed.wav').write_text('not audio')
        wav(self.downloads / 'recent.wav')
        os.utime(self.downloads / 'recent.wav', None)
        truncated = wav(self.downloads / 'truncated.wav')
        truncated.write_bytes(truncated.read_bytes()[:-20])
        old = time.time() - 10
        os.utime(truncated, (old, old))
        link = self.downloads / 'symlink.wav'
        self.link(link, truncated)
        result = self.run_job()
        self.assertEqual(result['imported'], 0)
        self.assertEqual(result['failed'], 4)
        self.assertTrue(link.is_symlink())
        self.assertTrue(truncated.exists())

    def test_usb_clock_from_device_and_earlier_index(self):
        self.importer.volume_ids = {self.media: 'USB-A'}
        usb = wav(self.media / 'clip.wav')
        wav(self.downloads / 'download.wav', 7)
        modified = usb.stat().st_mtime_ns
        self.assertEqual(self.run_job()['imported'], 2)
        logs = self.output / 'logs'
        index = recording_clock.indexed_times(logs)
        expected = (datetime.fromtimestamp(modified / 1e9) - datetime(1970,1,1)).total_seconds() - .1
        self.assertIsNone(recording_clock.usb_start(logs, Path('download-short.wav'), index))
        for version in ('short','long'):
            file = Path('clip-'+version+'.wav')
            self.assertEqual(recording_clock.usb_start(logs, file, {}), expected)
            path = logs / (file.stem+'-settings.json')
            data = json.loads(path.read_text())
            del data['usb_modified_ns']
            path.write_text(json.dumps(data))
            self.assertEqual(recording_clock.usb_start(logs, file, index), expected)
            self.assertIsNone(recording_clock.usb_start(logs, file, {}))

    def test_duplicate_is_hashed_before_any_copy(self):
        source = wav(self.media / 'recording.wav')
        self.importer.volume_ids = {self.media: 'USB-A'}
        self.assertEqual(self.run_job()['imported'], 1)
        (self.output / 'logs' / 'import-source-index.json').unlink(missing_ok=True)
        original = self.importer.copy_stable
        def no_copy(path, destination=None):
            self.assertIsNone(destination, 'An existing recording must not be copied')
            return original(path, destination)
        with patch.object(self.importer, 'copy_stable', side_effect=no_copy) as read:
            self.assertEqual(self.run_job()['skipped'], 1)
            self.assertEqual(read.call_count, 1)
        self.assertTrue(source.exists())

    def test_cached_usb_file_skips_reads_after_restart(self):
        wav(self.media / 'recording.wav')
        self.importer.volume_ids = {self.media: 'USB-A'}
        self.assertEqual(self.run_job()['imported'], 1)
        self.importer = Importer(self.output, self.downloads, self.root / 'volumes', runner=fake_runner)
        self.importer.volume_roots = lambda: iter([self.media])
        self.importer.volume_ids = {self.media: 'USB-A'}
        with patch.object(self.importer, 'copy_stable', side_effect=AssertionError('Cached source was read')):
            self.assertEqual(self.run_job()['skipped'], 1)

    def test_changed_file_and_missing_output_are_not_cached(self):
        source = wav(self.media / 'recording.wav')
        self.importer.volume_ids = {self.media: 'USB-A'}
        self.assertEqual(self.run_job()['imported'], 1)
        wav(source, 7)
        self.assertEqual(self.run_job()['imported'], 1)
        self.assertEqual(len(list((self.output / 'processed').glob('*.wav'))), 2)
        for final in (self.output / 'final').glob('*-long.wav'):
            final.unlink()
        self.assertEqual(self.run_job()['imported'], 1)

    def test_repeat_scan_only_copies_four_new_recordings(self):
        self.importer.volume_ids = {self.media: 'USB-A'}
        for i in range(2):
            wav(self.media / f'old-{i}.wav', i + 1)
        self.assertEqual(self.run_job()['imported'], 2)
        for i in range(4):
            wav(self.media / f'new-{i}.wav', i + 3)
        original = self.importer.copy_stable
        copied = []
        def track(path, destination=None):
            self.assertFalse(path.name.startswith('old-'), 'Old USB audio was read again')
            if destination is not None:
                copied.append(path.name)
            return original(path, destination)
        with patch.object(self.importer, 'copy_stable', side_effect=track):
            result = self.run_job()
        self.assertEqual((result['imported'], result['skipped']), (4, 2))
        self.assertEqual(sorted(copied), [f'new-{i}.wav' for i in range(4)])

    def test_different_usb_and_corrupt_index_fall_back_to_hash(self):
        wav(self.media / 'recording.wav')
        self.importer.volume_ids = {self.media: 'USB-A'}
        self.assertEqual(self.run_job()['imported'], 1)
        original = self.importer.copy_stable
        def no_copy(path, destination=None):
            self.assertIsNone(destination)
            return original(path, destination)
        self.importer.volume_ids = {self.media: 'USB-B'}
        with patch.object(self.importer, 'copy_stable', side_effect=no_copy) as read:
            self.assertEqual(self.run_job()['skipped'], 1)
            self.assertEqual(read.call_count, 1)
        (self.output / 'logs' / 'import-source-index.json').write_text('broken JSON')
        with patch.object(self.importer, 'copy_stable', side_effect=no_copy) as read:
            self.assertEqual(self.run_job()['skipped'], 1)
            self.assertEqual(read.call_count, 1)

    def test_handle_and_path_can_have_different_change_times(self):
        source = wav(self.downloads / 'sample.wav')
        info = source.lstat()
        handle = Mock(st_dev=info.st_dev, st_ino=info.st_ino, st_size=info.st_size,
                      st_mtime_ns=info.st_mtime_ns, st_ctime_ns=info.st_ctime_ns + 100)
        with patch('importer.os.fstat', return_value=handle):
            digest, _ = self.importer.copy_stable(source)
        self.assertEqual(len(digest), 64)

    def test_changing_input_is_refused(self):
        source = wav(self.downloads / 'changing.wav')
        with patch('importer.time.sleep', side_effect=lambda _: source.write_bytes(source.read_bytes() + b'!')):
            self.importer.work()
        self.assertEqual(self.importer.snapshot()['failed'], 1)
        self.assertTrue(source.exists())
        self.assertFalse(list((self.output / 'final').iterdir()))

    def test_failed_processor_preserves_downloads_and_no_partial_library(self):
        source = wav(self.downloads / 'recording.wav')
        def fail(staged, output):
            fake_runner(staged, output)
            raise subprocess.CalledProcessError(1, 'fake processor')
        self.importer.runner = fail
        result = self.run_job()
        self.assertEqual(result['failed'], 1)
        self.assertTrue(source.exists())
        self.assertFalse(list((self.output / 'final').iterdir()))
        self.importer.runner = fake_runner
        self.assertEqual(self.run_job()['imported'], 1)

    def test_concurrent_jobs_and_changed_during_processing(self):
        source = wav(self.downloads / 'recording.wav')
        entered, release = threading.Event(), threading.Event()
        def delayed(staged, output):
            entered.set()
            release.wait(5)
            source.write_bytes(source.read_bytes() + b'changed')
            fake_runner(staged, output)
        self.importer.runner = delayed
        self.assertTrue(self.importer.start())
        self.assertTrue(entered.wait(2))
        self.assertFalse(self.importer.start())
        release.set()
        limit = time.monotonic() + 3
        while self.importer.snapshot()['status'] == 'running' and time.monotonic() < limit:
            time.sleep(.01)
        self.assertEqual(self.importer.snapshot()['failed'], 1)
        self.assertTrue(source.exists())
        self.assertFalse(list((self.output / 'final').iterdir()))

    def test_existing_outputs_never_overwritten(self):
        self.importer.prepare()
        existing = wav(self.output / 'final' / 'recording-speech.wav', 5)
        payload = existing.read_bytes()
        wav(self.downloads / 'recording.wav', 7)
        self.assertEqual(self.run_job()['imported'], 1)
        self.assertEqual(existing.read_bytes(), payload)
        self.assertEqual(len(list((self.output / 'final').glob('*.wav'))), 3)

    def test_inaccessible_mounts_and_symlink_output(self):
        self.importer.volumes = self.root / 'absent'
        self.importer.volume_roots = Importer.volume_roots.__get__(self.importer)
        self.assertEqual(self.run_job()['imported'], 0)
        destination = self.root / 'elsewhere'
        destination.mkdir()
        self.link(self.root / 'linked-output', destination)
        unsafe = Importer(self.root / 'linked-output', self.downloads, self.root / 'absent', runner=fake_runner)
        unsafe.work()
        self.assertEqual(unsafe.snapshot()['status'], 'error')
        self.assertFalse(list(destination.iterdir()))

    def test_malformed_metadata_is_not_deduplicated(self):
        source = wav(self.downloads / 'recording.wav')
        self.assertEqual(self.run_job()['imported'], 1)
        self.assertEqual(len(self.importer.known_hashes()), 1)
        mapping = self.output / 'logs' / 'recording-short-time-map.csv'
        original = mapping.read_text()
        mapping.write_text('invalid')
        self.assertEqual(self.importer.known_hashes(), set())
        mapping.write_text(original)
        (self.output / 'logs' / 'recording-short-settings.json').write_text('{}')
        self.assertEqual(self.importer.known_hashes(), set())

    def test_missing_long_result_is_not_published(self):
        source=wav(self.downloads/'recording.wav')
        def partial(staged,output):
            fake_runner(staged,output)
            (output/'final'/(staged.stem+'-long.wav')).unlink()
        self.importer.runner=partial
        result=self.run_job()
        self.assertEqual(result['failed'],1)
        self.assertTrue(source.exists())
        self.assertFalse(list((self.output/'final').iterdir()))

    def test_external_media_metadata_and_script_command(self):
        for info, accepted in [({'Internal': False, 'BusProtocol': 'USB', 'VirtualOrPhysical': 'Physical'}, True),
                               ({'Internal': True, 'BusProtocol': 'PCI-Express'}, False),
                               ({'Internal': False, 'BusProtocol': 'Disk Image'}, False),
                               ({'Internal': False, 'VirtualOrPhysical': 'Virtual'}, False),
                               ({'Internal': False, 'BusProtocol': 'USB', 'VirtualOrPhysical': 'Virtual'}, True)]:
            result = subprocess.CompletedProcess([], 0, plistlib.dumps(info))
            with patch('importer.subprocess.run', return_value=result):
                self.assertEqual(self.importer.external_media(self.media), accepted)
        with patch('importer.subprocess.run', side_effect=OSError('unavailable')):
            self.assertFalse(self.importer.external_media(self.media))
        with patch('importer.subprocess.run') as run:
            self.importer.run_script(self.root / 'source.wav', self.root / 'result')
            args = run.call_args.args[0]
            self.assertEqual(args[1:], [str(Path(__file__).resolve().parents[1] / 'shorten_audio.py'),
                                       str(self.root / 'source.wav'), '--output', str(self.root / 'result')])

    def test_origin_guard_job_api_and_rejected_client_paths(self):
        wav(self.downloads / 'recording.wav')
        entered, release = threading.Event(), threading.Event()
        def delayed(source, output):
            entered.set()
            release.wait(5)
            fake_runner(source, output)
        self.importer.runner = delayed
        with ThreadingHTTPServer(('127.0.0.1', 0), partial(Player, directory=self.output / 'final', importer=self.importer)) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            host = f'127.0.0.1:{server.server_port}'
            origin = 'http://' + host
            def request(method='POST', headers=None, body=None):
                connection = http.client.HTTPConnection('127.0.0.1', server.server_port)
                connection.request(method, '/api/import', body=body, headers=headers or {})
                response = connection.getresponse()
                result = response.status, dict(response.getheaders()), response.read()
                connection.close()
                return result
            try:
                self.assertEqual(request()[0], 403)
                for headers in [{'Origin': 'https://evil.example'}, {'Origin': 'null'},
                                {'Origin': origin, 'Host': 'evil.example'},
                                {'Origin': origin, 'Sec-Fetch-Site': 'cross-site'},
                                {'Origin': origin + '/path'},
                                {'Origin': 'http://127.0.0.1:1', 'Host': '127.0.0.1:1'}]:
                    self.assertEqual(request(headers=headers)[0], 403)
                status, headers, body = request(headers={'Origin': origin}, body='{"path":"/secret"}')
                self.assertEqual(status, 400)
                status, headers, body = request(headers={'Origin': origin})
                self.assertEqual(status, 202)
                self.assertEqual(json.loads(body)['status'], 'running')
                self.assertNotIn('Access-Control-Allow-Origin', headers)
                self.assertTrue(entered.wait(2))
                self.assertEqual(request(headers={'Origin': origin})[0], 409)
                self.assertEqual(request('GET')[0], 200)
                self.assertEqual(request('GET', {'Host': 'evil.example'})[0], 403)
            finally:
                release.set()
                server.shutdown()
                worker.join()
                limit = time.monotonic() + 3
                while self.importer.snapshot()['status'] == 'running' and time.monotonic() < limit:
                    time.sleep(.01)


if __name__ == '__main__':
    unittest.main()
