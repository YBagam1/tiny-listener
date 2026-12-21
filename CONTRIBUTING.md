# Contributing

Issues and pull requests are welcome. Explain the behavior you are changing and how you checked it. Keep changes focused and use synthetic audio for tests. Avoid attaching private recordings, transcripts, or logs that contain personal information.

## Project layout

- `shorten_audio.py`: local cleanup, Short/Long speech selection, original-time maps, and archiving.
- `baby-player/server.py`: loopback HTTP server and WAV byte-range streaming.
- `baby-player/importer.py`: USB discovery, stable copying, duplicate detection, validation, and publishing.
- `baby-player/index.html` and JavaScript helpers: browser player.
- `setup.py`, `Setup and Start.command`, `Setup and Start.cmd` and `windows_tools.py`: dependency checks, installation, and startup.
- `baby-player/assets`: bundled speech model and its upstream license.

## Local development

Clone the repository and open the project folder.

```sh
git clone https://github.com/YBagam1/tiny-listener.git
cd tiny-listener
```

Use the [Mac launcher](docs/mac.md) or the [Windows launcher](docs/windows.md) if you need the audio tools. For development, you can serve a temporary library directly from the checkout.

On Mac, run the following commands in Terminal.

```sh
mkdir -p /tmp/tiny-listener-demo/final
python3 baby-player/server.py --directory /tmp/tiny-listener-demo/final --port 8766
```

On Windows, run the following commands in PowerShell with Python 3.12 or newer.

```powershell
$demo = Join-Path $env:TEMP 'tiny-listener-demo\final'
New-Item -ItemType Directory -Force $demo
py -3 baby-player/server.py --directory $demo --port 8766
```

Open http://127.0.0.1:8766/. Place synthetic PCM WAVs in the demo `final` directory to test playback. The import button still discovers Downloads WAVs and mounted media, so use it only when you intend to import those sources. Web imports preserve mounted originals and archive Downloads inputs after successful processing.

The processor and speech model are resolved relative to the source checkout. On Mac the launcher copies the app into Downloads. On Windows it runs directly from the checkout. Stop an old server before testing changed Python modules.

## Tests

Python uses only the standard library. Node.js runs the JavaScript tests. Start in the repository root.

**Mac**

```sh
python3 -m unittest -v test_setup.py
cd baby-player
python3 -m unittest discover -v
for test_file in test_*.js; do node "$test_file"; done
```

**Windows PowerShell**

```powershell
py -3 -m unittest -v test_setup
py -3 -m unittest discover -v -s baby-player
Get-ChildItem baby-player/test_*.js | ForEach-Object { node $_.FullName }
```

The tests generate temporary WAVs and use temporary libraries. They do not need your own recordings. Importer and server tests bind an ephemeral loopback port. `python3 setup.py --check` on Mac or `py -3 setup.py --check` on Windows is an optional native dependency/model smoke test and requires installed FFmpeg and whisper.cpp.

If you change speech selection, compare output durations, actual samples, and time maps on a controlled fixture. Do not assume matching durations prove identical output. If you change import behavior, check duplicate skipping, source changes during a copy, malformed files, and preservation of originals.

## Reporting a problem

Include the operating system version, processor type, the command used, and the error message. Remove personal paths and recording details from logs before sharing them.
