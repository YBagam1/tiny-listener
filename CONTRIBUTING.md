# Contributing

Issues and pull requests are welcome. Explain the behavior you are changing and how you checked it. Keep changes focused and use synthetic audio for tests. Avoid attaching private recordings, transcripts, or logs that contain personal information.

## Project layout

- `shorten_audio.py`: local cleanup, Short/Long speech selection, original-time maps, and archiving.
- `baby-player/server.py`: loopback HTTP server and WAV byte-range streaming.
- `baby-player/importer.py`: USB discovery, stable copying, duplicate detection, validation, and publishing.
- `baby-player/index.html` and JavaScript helpers: browser player.
- `setup.py` and `Setup and Start.command`: dependency checks, installation, and startup.
- `baby-player/assets`: bundled speech model and its upstream license.

## Local development

Run the normal setup first if you need the audio tools. You can serve the UI directly from a clone:

```sh
mkdir -p /tmp/tiny-listener-demo/final
python3 baby-player/server.py --directory /tmp/tiny-listener-demo/final --port 8766
```

Open http://127.0.0.1:8766/. Create a demo `final` directory and place synthetic PCM WAVs there to test playback. The import button still discovers Downloads WAVs and mounted media, so use it only when you intend to import those sources. Web imports preserve mounted originals and archive Downloads inputs after successful processing.

The processor and speech model are resolved relative to the source checkout. To run the normal installed version again, run the launcher from the checkout; it copies the code to Downloads. Stop an old server before testing changed Python modules.

## Tests

From the repository root:

```sh
python3 -m unittest -v test_setup.py
cd baby-player
python3 -m unittest discover -v
for test_file in test_*.js; do node "$test_file"; done
```

The tests generate temporary WAVs and use temporary libraries. They do not need your own recordings. Importer and server tests bind an ephemeral loopback port. `python3 setup.py --check` is an optional native dependency/model smoke test and requires installed FFmpeg and whisper.cpp.

If you change speech selection, compare output durations, actual samples, and time maps on a controlled fixture. Do not assume matching durations prove identical output. If you change import behavior, check duplicate skipping, source changes during a copy, malformed files, and preservation of originals.

## Reporting a problem

Include the macOS version, Apple Silicon or Intel, the command used, and the error message. Remove personal paths and recording details from logs before sharing them.
