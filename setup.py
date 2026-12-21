#!/usr/bin/env python3
"""Install/check Little Listening Room and start its local website. No Python packages needed."""
import argparse
import hashlib
import http.client
import importlib.util
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

MODEL_HASH = '2aa269b785eeb53a82983a20501ddf7c1d9c48e33ab63a41391ac6c9f7fb6987'


def load_processor(root):
    spec = importlib.util.spec_from_file_location('llr_processor', root/'shorten_audio.py')
    processor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(processor)
    return processor


def verify(root):
    processor = load_processor(root)
    for label, file in [('FFmpeg', processor.FFMPEG), ('Speech detector', processor.VAD), ('Speech model', processor.MODEL)]:
        if not file.is_file():
            raise RuntimeError(label+' is missing: '+str(file))
        print(label+': '+str(file), flush=True)
    if hashlib.sha256(processor.MODEL.read_bytes()).hexdigest() != MODEL_HASH:
        raise RuntimeError('Speech model checksum mismatch. Extract a fresh copy of the transfer ZIP.')
    # Load the model and exercise the exact audio filters, not just binary filenames.
    with tempfile.TemporaryDirectory(prefix='listening-room-check-') as temporary:
        folder = Path(temporary)
        silence = folder/'silence.wav'
        with wave.open(str(silence), 'wb') as audio:
            audio.setparams((1,2,16000,0,'NONE','not compressed'))
            audio.writeframes(b'\0'*(16000*2*2))
        filters = processor.FILTER+',volume=4,alimiter=limit=0.95:level=0:latency=1'
        command = [str(processor.FFMPEG),'-nostdin','-hide_banner','-loglevel','error','-i',str(silence),'-af',filters,'-f','null','-']
        result = subprocess.run(command,capture_output=True,text=True,errors='replace',timeout=30)
        if result.returncode:
            raise RuntimeError('FFmpeg check failed: '+result.stderr[-1500:])
        command = [str(processor.VAD),'--vad-model',str(processor.MODEL),'--file',str(silence),
                   '--vad-threshold','.4','--vad-min-speech-duration-ms','150',
                   '--vad-min-silence-duration-ms','300','--vad-speech-pad-ms','0','--no-prints']
        result = subprocess.run(command,capture_output=True,text=True,errors='replace',timeout=30)
        if result.returncode or 'Detected 0 speech segments' not in result.stdout:
            raise RuntimeError('Speech detector/model check failed: '+result.stderr[-1500:])
    print('Dependency checks passed.',flush=True)


def install_files(bundle, destination):
    destination.mkdir(parents=True,exist_ok=True)
    source_app=bundle/'baby-player'
    for source in [bundle/'shorten_audio.py', bundle/'setup.py', bundle/'Setup and Start.command', *source_app.rglob('*')]:
        if not source.is_file() or source.is_symlink() or '__pycache__' in source.parts or source.suffix=='.pyc':
            continue
        target=destination/source.relative_to(bundle)
        if source.resolve()==target.resolve():
            continue
        # A new transfer must not replace a recorder calibration made on this Mac.
        if target.name=='clock-correction.json' and target.exists():
            continue
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,target)
    for folder in ['processed','final','logs']:
        (destination/folder).mkdir(exist_ok=True)


def health(port):
    connection=http.client.HTTPConnection('127.0.0.1',port,timeout=1)
    try:
        connection.request('GET','/api/health')
        response=connection.getresponse()
        if response.status!=200:return None
        data=json.loads(response.read())
        return data if data.get('app')=='little-listening-room' else None
    except (OSError,ValueError,http.client.HTTPException):
        return None
    finally:
        connection.close()


def port_busy(port):
    with socket.socket() as connection:
        connection.settimeout(.5)
        return connection.connect_ex(('127.0.0.1',port))==0


def open_player(url):
    if sys.platform == 'win32':
        import webbrowser
        webbrowser.open(url)
        return
    chrome=any(p.is_dir() for p in [Path('/Applications/Google Chrome.app'),Path.home()/'Applications'/'Google Chrome.app'])
    command=['/usr/bin/open','-a','Google Chrome',url] if chrome else ['/usr/bin/open',url]
    subprocess.run(command,check=True)


def start(destination,port=8765,browser=True,app_root=None):
    url=f'http://127.0.0.1:{port}/'
    existing=health(port)
    if existing:
        if existing.get('directory')!=str((destination/'final').resolve()):
            raise RuntimeError('Another player library is using this port. Stop it or choose --port 8766.')
        print('Player is already running: '+url,flush=True)
        if browser:open_player(url)
        return
    if port_busy(port):
        raise RuntimeError(f'Port {port} is in use. Stop the previous player or use --port 8766.')
    process=subprocess.Popen([sys.executable,str((app_root or destination)/'baby-player'/'server.py'),'--directory',str(destination/'final'),'--port',str(port)])
    try:
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            if process.poll() is not None:
                raise RuntimeError('The player stopped before it was ready. See the error above.')
            if health(port):break
            time.sleep(.15)
        else:raise RuntimeError('The player did not become ready within 15 seconds.')
        print('Ready: '+url+'\nLeave this Terminal window open. Press Ctrl+C to stop.',flush=True)
        if browser:open_player(url)
        process.wait()
    except KeyboardInterrupt:
        print('\nStopping the player.',flush=True)
    finally:
        if process.poll() is None:
            process.terminate()
        process.wait()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='Check bundled files/tools only; no install or browser')
    parser.add_argument('--install-only',action='store_true',help='Install and verify without starting the player')
    parser.add_argument('--brew',type=Path,help='Homebrew executable (launcher supplies this)')
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--no-browser',action='store_true',help='Start without opening a browser')
    args=parser.parse_args()
    if sys.platform not in ('darwin', 'win32'):raise RuntimeError('This setup is for macOS or Windows.')
    if sys.platform == 'win32' and sys.version_info < (3,12):
        raise RuntimeError('Windows requires Python 3.12 or later. Run Setup and Start.cmd.')
    if sys.version_info<(3,9):raise RuntimeError('Python 3.9 or later is required.')
    if not 1<=args.port<=65535:raise RuntimeError('Port must be between 1 and 65535.')
    bundle=Path(__file__).resolve().parent
    print('Little Listening Room setup',flush=True)
    if args.check:
        verify(bundle)
        return
    destination=Path.home()/'Downloads'
    if sys.platform == 'win32':
        import windows_tools
        windows_tools.install()
        verify(bundle)
        for folder in ('processed','final','logs'):
            (destination/folder).mkdir(parents=True,exist_ok=True)
        if not args.install_only:
            start(destination,args.port,not args.no_browser,app_root=bundle)
        return
    processor=load_processor(bundle)
    missing=[]
    if not processor.FFMPEG.is_file():missing.append('ffmpeg')
    if not processor.VAD.is_file():missing.append('whisper.cpp')
    if missing:
        brew=args.brew or next((p for p in [Path('/opt/homebrew/bin/brew'),Path('/usr/local/bin/brew')] if p.is_file()),None)
        if brew is None:raise RuntimeError('Homebrew is needed. Double-click Setup and Start.command.')
        print('Installing missing tools: '+', '.join(missing),flush=True)
        subprocess.run([str(brew),'install',*missing],check=True)
    verify(bundle)
    install_files(bundle,destination)
    if not args.install_only:
        start(destination,args.port,not args.no_browser)


if __name__=='__main__':
    try:main()
    except (OSError,RuntimeError,subprocess.SubprocessError) as error:
        print('Setup error: '+str(error),file=sys.stderr)
        raise SystemExit(1)
