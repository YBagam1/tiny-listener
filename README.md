# Tiny Listener

A playful local audio player that turns long WAV recordings into shorter versions you can review. It combines speech detection, gentle noise reduction, and a browser player. The player opens as **Little Listening Room**.

Audio processing stays on your Mac. There are no API keys, transcription fees, analytics, or audio uploads. This app detects likely speech; it does not transcribe conversations.

## What it does

- Creates **Short** and **Long** versions with one unmodified **Original**.
- Maps every kept section back to its original timestamp.
- Jumps from a shortened recording to the same point in the original, including a ten-second context preview.
- Groups recordings by day and remembers playback positions in the browser.
- Finds WAVs in Downloads and mounted USB media on demand.
- Skips completed USB recordings using a persistent file index. Changed or unfamiliar files are hashed before copying.

Speech detection can miss faint speech or toddlers' words and can retain noise. Keep and review the originals when accuracy matters.

## Install on a Mac

Recommended: **Apple Silicon and macOS 15 or newer**, with [Homebrew](https://docs.brew.sh/Installation). Older macOS and Intel configurations can require unsupported source builds; they are not tested for this project.

1. Download the repository ZIP using **Code → Download ZIP**, then extract it. Or clone it:

   ```sh
   git clone https://github.com/YBagam1/tiny-listener.git
   cd tiny-listener
   ```

2. In Terminal, enter the extracted project folder and run:

   ```sh
   /bin/zsh "Setup and Start.command"
   ```

   You can also double-click that launcher when macOS allows it. If Homebrew is missing, the launcher opens its official installation instructions. Install Homebrew, then return to Terminal and press Return.

3. The launcher installs missing Python, FFmpeg, and whisper.cpp tools, verifies the bundled Silero speech model, installs the app into `~/Downloads`, and opens [the local player](http://127.0.0.1:8765/).

Leave the Terminal window open while using the player. Ctrl+C stops a server started by the launcher. Internet access is needed to install dependencies; ordinary processing and playback work offline afterward.

To verify dependencies without installing or opening a browser:

```sh
python3 setup.py --check
```

## Import recordings

Click **Find & load new recordings**. It checks WAV files directly inside `~/Downloads` and recursively on recognized external USB volumes. Mounted recorder files stay on the recorder. A Downloads input is archived only after both generated versions finish successfully.

The library uses three sibling folders:

```text
~/Downloads/
  processed/  NAME-original.wav
  final/      NAME-short.wav and NAME-long.wav
  logs/       time maps, settings, processing logs, and the USB import index
```

Keep those three folders together when moving a library. They are excluded from this repository, along with recordings and personal clock calibration.

For command-line processing:

```sh
python3 shorten_audio.py /path/to/recording.wav
python3 shorten_audio.py /path/to/folder
```

The folder form handles WAVs directly inside that folder. `--output /path/to/library` selects the parent folder for the three output directories. Originals are moved to `processed` after both versions finish. For a recorder on another volume, use the web importer, which stages files locally and leaves mounted originals in place.

## Recorder clock correction

Filename timestamps use `RYYYYMMDD-HHMMSS`. The default display uses those raw values. If your recorder clock is wrong, copy `baby-player/clock-correction.example.json` to `~/Downloads/baby-player/clock-correction.json` after setup, then set `offset_seconds` for your recorder. The real calibration file is local and ignored by Git. See the [player notes](baby-player/README.md).

## Develop and contribute

Python code uses the standard library. JavaScript uses browser APIs without a build step or package dependencies. Node.js is only needed for the JavaScript tests.

Read [CONTRIBUTING.md](CONTRIBUTING.md) for the project layout, local development, and test commands. Contributions through issues and pull requests are welcome. Use generated audio fixtures instead of private recordings.

## License and dependencies

The application is [MIT licensed](LICENSE). The bundled Silero model has its own included MIT notice. FFmpeg and whisper.cpp are installed separately through Homebrew and keep their own licenses; see [third-party notices](THIRD_PARTY_NOTICES.md).
