"""Library-local clock settings. All times use the recorder's wall clock."""
import json
import math
import os
import tempfile
import threading
from datetime import datetime
from pathlib import Path

from importer import is_link

_lock = threading.Lock()


def number(value):
    return type(value) in (int, float) and abs(value) < 1e11 and math.isfinite(value)


def read_config(path):
    if not path.exists() or is_link(path):
        return {}
    config = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(config, dict):
        raise ValueError('Invalid clock settings')
    return config


def load(logs):
    settings = {}
    for path in (Path(__file__).with_name('clock-correction.json'), logs/'recording-times.json'):
        try:
            if logs == path.parent and is_link(logs):
                continue
            config = read_config(path)
            for key in ('offset_seconds', 'usb_offset_seconds'):
                if number(config.get(key)):
                    settings[key] = config[key]
            if isinstance(config.get('starts'), dict):
                settings['starts'] = {k:v for k,v in config['starts'].items() if number(v)}
            if config.get('dismissed') is True:
                settings['dismissed'] = True
        except (OSError, ValueError):
            continue
    return settings or None


def recording_id(name):
    stem = Path(name).stem
    return stem.rsplit('-', 1)[0] if stem.lower().endswith(('-short','-long','-speech')) else stem


def update(logs, name, mode, seconds):
    if mode not in ('filename', 'usb', 'single', 'dismiss', 'reset'):
        raise ValueError('Unknown clock setting')
    if mode not in ('dismiss', 'reset') and not number(seconds):
        raise ValueError('Invalid time')
    if mode == 'single' and not -2208988800 <= seconds < 7258118400:
        raise ValueError('Invalid start')
    with _lock:
        path = logs/'recording-times.json'
        if is_link(logs) or is_link(path):
            raise OSError('Linked clock settings')
        logs.mkdir(exist_ok=True)
        config = read_config(path)
        key = recording_id(name)
        if not isinstance(config.get('starts', {}), dict):
            raise ValueError('Invalid clock settings')
        if mode == 'reset':
            config = {'dismissed': True}
        elif mode == 'dismiss':
            config['dismissed'] = True
        elif mode == 'single':
            config.setdefault('starts', {})[key] = seconds
        else:
            config['usb_offset_seconds' if mode == 'usb' else 'offset_seconds'] = seconds
            config.get('starts', {}).pop(key, None)
        with tempfile.NamedTemporaryFile(dir=logs, mode='w', delete=False) as output:
            temp = Path(output.name)
            json.dump(config, output)
        try:
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def indexed_times(logs):
    # Earlier imports kept the original device timestamps only in the USB index.
    result = {}
    try:
        if is_link(logs):
            return result
        index = read_config(logs/'import-source-index.json')
        if index.get('version') != 1 or not isinstance(index.get('sources'), dict):
            return result
        for entry in index['sources'].values():
            if not isinstance(entry, dict):
                continue
            digest, signature = entry.get('sha256'), entry.get('signature')
            if isinstance(digest, str) and isinstance(signature, list) and len(signature) == 4:
                modified = signature[2]
                result[digest] = modified if result.get(digest, modified) == modified else None
    except (OSError, ValueError):
        pass
    return result


def usb_start(logs, file, indexed):
    # Only the device's file-close time is usable. Processed files have the import time.
    try:
        if is_link(logs):
            return None
        settings = read_config(logs/(file.stem+'-settings.json'))
        modified = settings.get('usb_modified_ns', indexed.get(settings.get('source_sha256')))
        duration = settings.get('original_seconds')
        if type(modified) is not int or modified <= 0 or not number(duration) or duration <= 0:
            return None
        closed = datetime.fromtimestamp(modified / 1e9)
        return (closed - datetime(1970, 1, 1)).total_seconds() - duration
    except (OSError, ValueError, TypeError, OverflowError):
        return None
