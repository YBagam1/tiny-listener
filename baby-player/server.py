#!/usr/bin/env python3
"""Local audio player. Run: python3 server.py [--directory PATH] [--port 8765]."""
import argparse
import csv
import json
import math
import os
import re
import wave
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

import recording_clock
from importer import Importer, is_link


class Player(BaseHTTPRequestHandler):
    def __init__(self, *args, directory, importer=None, **kwargs):
        self.directory = directory
        self.importer = importer
        super().__init__(*args, **kwargs)

    def respond_headers(self, status, content_type, length):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(length))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self'; connect-src 'self'; frame-ancestors 'none'")

    def json_response(self, status, value):
        data = json.dumps(value).encode()
        self.respond_headers(status, 'application/json; charset=utf-8', len(data))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)

    def trusted_request(self):
        try:
            host = urlsplit('http://' + self.headers.get('Host', ''))
            origin = urlsplit(self.headers.get('Origin', ''))
            return (host.hostname in {'127.0.0.1', 'localhost'} and not host.username and
                    not host.password and not host.path and not host.query and not host.fragment and
                    origin.scheme == 'http' and origin.netloc == host.netloc and
                    not origin.path and not origin.query and not origin.fragment and
                    host.port == self.server.server_port and
                    self.headers.get('Sec-Fetch-Site', 'same-origin') == 'same-origin')
        except ValueError:
            return False

    def do_POST(self):
        if not self.trusted_request():
            self.send_error(403)
            return
        if self.path == '/api/clock':
            self.set_clock()
            return
        if self.path != '/api/import' or self.importer is None:
            self.send_error(404)
            return
        # The request cannot choose paths or processing options.
        if self.headers.get('Content-Length', '0') != '0' or self.headers.get('Transfer-Encoding'):
            self.send_error(400, 'This endpoint does not accept a request body')
            return
        started = self.importer.start()
        self.json_response(202 if started else 409, self.importer.snapshot())

    def set_clock(self):
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if (not 0 < size <= 4096 or self.headers.get('Transfer-Encoding') or
                    self.headers.get_content_type() != 'application/json'):
                raise ValueError('Invalid request')
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict) or not isinstance(data.get('name'), str) or not self.audio_file(data['name']):
                raise ValueError('Unknown recording')
            recording_clock.update(self.directory.parent/'logs', data['name'], data.get('mode'), data.get('seconds'))
            self.json_response(200, {'saved': True})
        except (ValueError, TypeError, RecursionError):
            self.send_error(400, 'Check the recording and clock settings')
        except OSError:
            self.send_error(500, 'Could not save the clock settings')

    def do_HEAD(self):
        self.do_GET()

    def audio_file(self, name):
        file = self.directory/name
        if (not name or (os.name == 'nt' and ':' in name) or Path(name).name != name or is_link(file) or
                not file.is_file() or file.suffix.lower() != '.wav' or
                file.resolve().parent != self.directory):
            return None
        return file

    def original_link(self, file, duration):
        match=re.fullmatch(r'(.+)-(short|long|speech)\.wav',file.name,re.I)
        if not match:
            return None
        stem, version=match.groups();version=version.lower()
        processed = self.directory.parent/'processed'
        prefix=stem if version=='speech' else stem+'-'+version
        mapping = self.directory.parent/'logs'/(prefix+'-time-map.csv')
        try:
            if is_link(processed) or is_link(mapping) or is_link(mapping.parent):
                return None
            originals = [p for p in processed.iterdir() if p.name.lower() == (stem+'-original.wav').lower()
                         and p.is_file() and not is_link(p)]
            if len(originals) != 1:
                return None
            original = originals[0]
            with wave.open(str(original), 'rb') as audio:
                original_duration = audio.getnframes()/audio.getframerate()
            segments = []
            previous_short = previous_original = 0
            with mapping.open(newline='') as data:
                for row in csv.DictReader(data):
                    a, b, c, d = [float(row[name]) for name in ['output_start_seconds', 'output_end_seconds',
                                                              'original_start_seconds', 'original_end_seconds']]
                    if (not all(math.isfinite(v) for v in [a,b,c,d]) or
                            not 0 <= a < b or not 0 <= c < d or
                            abs(a-previous_short) > .001 or c < previous_original-.001 or
                            abs((b-a)-(d-c)) > .001 or d > original_duration+.001):
                        return None
                    segments.append(dict(shortStart=a, shortEnd=b, originalStart=c, originalEnd=d))
                    previous_short, previous_original = b, d
            if not segments or abs(previous_short-duration) > .001:
                return None
            return dict(file=original, duration=original_duration, segments=segments)
        except (OSError, ValueError, KeyError, csv.Error, wave.Error, EOFError):
            return None

    def do_GET(self):
        # Reject other origins/hosts; this service only needs a loopback browser tab.
        if self.headers.get('Host', '').split(':')[0] not in {'127.0.0.1', 'localhost'}:
            self.send_error(403)
            return
        path = urlsplit(self.path).path
        try:
            if path == '/':
                data = Path(__file__).with_name('index.html').read_bytes()
                self.respond_headers(200, 'text/html; charset=utf-8', len(data))
                self.end_headers()
                if self.command != 'HEAD':
                    self.wfile.write(data)
            elif path in {'/timeline.js', '/cuts.js', '/groups.js', '/versions.js'}:
                data = Path(__file__).with_name(path[1:]).read_bytes()
                self.respond_headers(200, 'text/javascript; charset=utf-8', len(data))
                self.end_headers()
                if self.command != 'HEAD':
                    self.wfile.write(data)
            elif path == '/api/health':
                self.json_response(200,dict(app='little-listening-room',directory=str(self.directory)))
            elif path == '/api/import' and self.importer is not None:
                self.json_response(200, self.importer.snapshot())
            elif path == '/api/recordings':
                recordings = []
                logs = self.directory.parent/'logs'
                indexed = recording_clock.indexed_times(logs)
                if self.directory.is_dir():
                    for file in sorted(self.directory.iterdir()):
                        if is_link(file) or not file.is_file() or file.suffix.lower() != '.wav':
                            continue
                        try:
                            stat = file.stat()
                            with wave.open(str(file), 'rb') as audio:
                                duration = audio.getnframes()/audio.getframerate()
                            linked = self.original_link(file, duration)
                            original = dict(name=linked['file'].name, duration=linked['duration'], segments=linked['segments']) if linked else None
                            match=re.fullmatch(r'(.+)-(short|long)\.wav',file.name,re.I)
                            version = match[2] if match else 'short'
                            recordings.append(dict(name=file.name, duration=duration, size=stat.st_size, original=original, version=version.lower(), recording_id=recording_clock.recording_id(file.name),
                                                   usb_start_seconds=recording_clock.usb_start(logs, file, indexed),
                                                   key=f'{file.name}:{stat.st_size}:{stat.st_mtime_ns}'))
                        except (OSError, wave.Error, EOFError):
                            continue
                data = json.dumps(dict(directory=str(self.directory), recordings=recordings, clock_correction=recording_clock.load(logs))).encode()
                self.respond_headers(200, 'application/json; charset=utf-8', len(data))
                self.end_headers()
                if self.command != 'HEAD':
                    self.wfile.write(data)
            elif path.startswith('/audio/') or path.startswith('/original/'):
                name = unquote(path.split('/', 2)[2])
                file = self.audio_file(name)
                if file is None:
                    self.send_error(404)
                    return
                if path.startswith('/original/'):
                    with wave.open(str(file), 'rb') as audio:
                        duration = audio.getnframes()/audio.getframerate()
                    linked = self.original_link(file, duration)
                    if linked is None:
                        self.send_error(404)
                        return
                    file = linked['file']
                self.stream(file)
            else:
                self.send_error(404)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (OSError, wave.Error, EOFError):
            self.send_error(404)

    def stream(self, file):
        with file.open('rb') as audio:
            size = file.stat().st_size
            start, end, status = 0, size-1, 200
            requested = self.headers.get('Range')
            if requested:
                match = re.fullmatch(r'bytes=(\d*)-(\d*)', requested)
                if not match or not any(match.groups()):
                    self.send_error(416)
                    return
                left, right = match.groups()
                if left:
                    start = int(left)
                    end = min(int(right), size-1) if right else size-1
                else:
                    start = max(0, size-int(right))
                if start > end or start >= size:
                    self.respond_headers(416, 'audio/wav', 0)
                    self.send_header('Content-Range', f'bytes */{size}')
                    self.end_headers()
                    return
                status = 206
            length = end-start+1
            self.respond_headers(status, 'audio/wav', length)
            self.send_header('Accept-Ranges', 'bytes')
            if status == 206:
                self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
            self.end_headers()
            if self.command == 'HEAD':
                return
            audio.seek(start)
            while length:
                data = audio.read(min(length, 128*1024))
                if not data:
                    break
                self.wfile.write(data)
                length -= len(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=Path.home()/'Downloads'/'final')
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    directory = args.directory.expanduser().resolve()
    importer = Importer(directory.parent)
    with ThreadingHTTPServer(('127.0.0.1', args.port), partial(Player, directory=directory, importer=importer)) as server:
        print(f'Little Listening Room: http://127.0.0.1:{args.port}', flush=True)
        print(f'Recordings: {directory}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
