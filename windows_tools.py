"""Install pinned Windows x64 audio tools outside the recording library."""
import hashlib
import os
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

# Each archive has its own directory so different releases never mix DLLs.
ARCHIVES = {
    'ffmpeg': (
        'https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip',
        'b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd',
        'ffmpeg-9.1-essentials_build/bin/ffmpeg.exe',
    ),
    'whisper-vad-speech-segments': (
        'https://github.com/ggml-org/whisper.cpp/releases/download/v1.9.2/whisper-bin-x64.zip',
        '49dcc16de826f20bd53d44f947a1ae49dfa81f86cad67a64d80820cb192d674a',
        'Release/whisper-vad-speech-segments.exe',
    ),
}


def tool_path(name):
    _, digest, member = ARCHIVES[name]
    return Path(os.environ['LOCALAPPDATA']) / 'Tiny Listener' / 'tools' / digest[:12] / Path(member).name


def install():
    for name, (url, digest, member) in ARCHIVES.items():
        executable = tool_path(name)
        if executable.is_file():
            continue
        target = executable.parent
        if target.exists():
            raise RuntimeError(f'Incomplete {name} installation. Move {target} aside and try again.')
        target.parent.mkdir(parents=True, exist_ok=True)
        print(f'Downloading {name} from {url}', flush=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as temp:
            archive = Path(temp) / 'download.zip'
            with urllib.request.urlopen(url, timeout=90) as response, archive.open('wb') as output:
                shutil.copyfileobj(response, output)
            with archive.open('rb') as data:
                if hashlib.file_digest(data, 'sha256').hexdigest() != digest:
                    raise RuntimeError(f'{name} checksum mismatch. Download discarded.')
            staging = Path(temp) / 'staging'
            staging.mkdir()
            with zipfile.ZipFile(archive) as files:
                members = [member] + [f for f in files.namelist()
                                      if f.endswith('.dll') and Path(f).parent == Path(member).parent]
                for entry in members:
                    with files.open(entry) as data, (staging / Path(entry).name).open('xb') as output:
                        shutil.copyfileobj(data, output)
            staging.rename(target)
