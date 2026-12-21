"""Run with python3 test_server.py. Uses temporary audio, never your recordings."""
import http.client
import json
import tempfile
import threading
import wave
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from server import Player


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    folder = root/'final'
    folder.mkdir()
    recording = folder/'test recording.WAV'
    with wave.open(str(recording), 'wb') as audio:
        audio.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
        audio.writeframes(b'\0' * 32000)
    (folder/'ignore.txt').write_text('private')
    try:
        (folder/'link.wav').symlink_to(recording)
    except OSError as error:
        if getattr(error, 'winerror', None) != 1314:
            raise
        print('Skipping symlink fixture because this Windows account cannot create links.')
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Player, directory=folder.resolve())) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()

        def request(path, method='GET', headers=None, payload=None):
            connection = http.client.HTTPConnection('127.0.0.1', server.server_port)
            connection.request(method, path, headers=headers or {}, body=payload)
            response = connection.getresponse()
            status, received, body = response.status, dict(response.getheaders()), response.read()
            connection.close()
            return status, received, body

        try:
            status, headers, body = request('/')
            assert status == 200 and b'Little Listening Room' in body
            status, headers, body = request('/api/health')
            assert status == 200 and json.loads(body) == {'app':'little-listening-room','directory':str(folder.resolve())}
            status, headers, body = request('/api/recordings')
            items = json.loads(body)['recordings']
            assert len(items) == 1 and items[0]['duration'] == 1
            payload = recording.read_bytes()
            path = '/audio/test%20recording.WAV'
            status, headers, body = request(path, headers={'Range': 'bytes=10-99'})
            assert status == 206 and body == payload[10:100]
            assert headers['Content-Range'] == f'bytes 10-99/{len(payload)}'
            status, headers, body = request(path, headers={'Range': 'bytes=-20'})
            assert status == 206 and body == payload[-20:]
            status, headers, body = request(path, 'HEAD')
            assert status == 200 and body == b'' and int(headers['Content-Length']) == len(payload)
            assert request(path, headers={'Range': 'bytes=999999-'})[0] == 416
            assert request('/audio/..%2Fignore.txt')[0] == 404
            assert request('/audio/link.wav')[0] == 404
            assert request('/api/recordings', headers={'Host': 'other.example'})[0] == 403
            recording.rename(folder/'new.wav')
            assert json.loads(request('/api/recordings')[2])['recordings'][0]['name'] == 'new.wav'
            stem = 'R20251010-220438'
            clip = folder/(stem+'-speech.wav')
            clip.write_bytes(payload)
            (root/'processed').mkdir()
            (root/'logs').mkdir()
            original = root/'processed'/(stem+'-original.WAV')
            with wave.open(str(original), 'wb') as audio:
                audio.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
                audio.writeframes(b'\x01\x00' * 64000)
            mapping = root/'logs'/(stem+'-time-map.csv')
            mapping.write_text('segment,output_start_seconds,output_end_seconds,original_start_seconds,original_end_seconds\n1,0,0.5,1,1.5\n2,0.5,1,3,3.5\n')
            item = next(x for x in json.loads(request('/api/recordings')[2])['recordings'] if x['name'] == clip.name)
            assert item['original']['duration'] == 4
            assert item['original']['segments'][1]['originalStart'] == 3
            status, headers, body = request('/original/'+clip.name, headers={'Range': 'bytes=44-99'})
            assert status == 206 and body == original.read_bytes()[44:100]
            assert request('/original/..%2F'+original.name)[0] == 404
            assert request('/original/new.wav')[0] == 404
            for version in ['short','long']:
                paired=folder/(stem+'-'+version+'.wav')
                paired.write_bytes(payload)
                (root/'logs'/(stem+'-'+version+'-time-map.csv')).write_text(mapping.read_text())
                item=next(x for x in json.loads(request('/api/recordings')[2])['recordings'] if x['name']==paired.name)
                assert item['version']==version and item['recording_id']==stem
                assert item['original']['name']==original.name
                assert request('/original/'+paired.name,headers={'Range':'bytes=44-99'})[2]==original.read_bytes()[44:100]
            def save(mode, seconds, name=paired.name, origin=None):
                return request('/api/clock', 'POST', {
                    'Origin': origin or f'http://127.0.0.1:{server.server_port}',
                    'Content-Type': 'application/json'
                }, json.dumps(dict(mode=mode, seconds=seconds, name=name)))[0]

            def clock():
                return json.loads(request('/api/recordings')[2])['clock_correction']

            assert save('filename', 12, origin='https://example.com') == 403
            assert save('single', 12, name='../bad.wav') == 400
            assert save('filename', True) == 400
            assert save('usb', float('nan')) == 400
            assert save('invalid', 3600) == 400
            assert save('dismiss', None) == 200 and clock()['dismissed']
            assert save('filename', 0) == 200 and clock()['offset_seconds'] == 0
            assert save('single', 1700000000) == 200 and clock()['starts'][stem] == 1700000000
            assert save('filename', -7200) == 200 and stem not in clock()['starts']
            assert save('usb', 3600) == 200 and clock()['usb_offset_seconds'] == 3600
            assert clock()['offset_seconds'] == -7200
            assert save('reset', None) == 200
            assert json.loads((root/'logs'/'recording-times.json').read_text()) == {'dismissed':True}
            assert paired.read_bytes() == payload
            mapping.write_text('invalid mapping')
            item = next(x for x in json.loads(request('/api/recordings')[2])['recordings'] if x['name'] == clip.name)
            assert item['original'] is None
            assert request('/original/'+clip.name)[0] == 404
            print('Passed: library/streaming checks, original linking and byte ranges, exact map loading, missing/malformed maps and path restrictions.')
        finally:
            server.shutdown()
            worker.join()
