# Tiny Listener

Turn hours of WAV audio into a shorter listen. **Tiny Listener** keeps two speech-focused versions and the untouched original. When a cut sounds abrupt, you can hear what happened around it without hunting through the full recording.

[**Mac download**](https://github.com/YBagam1/tiny-listener/releases/latest/download/tiny-listener-macos.zip) · [**Windows download**](https://github.com/YBagam1/tiny-listener/releases/latest/download/tiny-listener-windows.zip) · [**Illustrated player guide**](docs/player.md)

[![Little Listening Room showing a sample library, recording timeline and playback controls](docs/images/player.png)](docs/player.md)

## Install

Choose your computer. Extract the ZIP before opening the launcher. You need internet access for the first setup.

| Computer | Open this file | Step-by-step help |
| --- | --- | --- |
| Mac, preferably Apple Silicon with macOS 15 or later | `Setup and Start.command` | [Mac setup and Homebrew](docs/mac.md) |
| Windows 11, 64-bit Intel or AMD | `Setup and Start.cmd` | [Windows setup and prerequisites](docs/windows.md) |

The player opens in your browser as **Little Listening Room** at [127.0.0.1:8765](http://127.0.0.1:8765/). Keep the launcher window open. The address works on the computer running Tiny Listener.

## Your first recording

1. **Prepare the files.** Connect your recorder as a USB drive, or copy a finished PCM WAV directly into Downloads. For a trial, use a copy of a short voice recording.
2. **Check what will be imported.** The button scans **all** WAVs directly in Downloads and looks inside folders on supported external drives. Move unrelated Downloads WAVs into a subfolder and disconnect unrelated drives first.
3. Click **Find & load new recordings**. Leave the recorder connected until the spinner stops. The app leaves files on the recorder. It moves successfully imported Downloads originals into `Downloads/processed`.
4. **Check the clock.** On first use, enter a known start or end time for one original recording, or skip this step. You can return to [Set time](docs/library.md#correct-an-inaccurate-recorder-clock) even if the filename has no date.
5. **Click a recording** to play the Short version. Try **1.5×** playback and the forward **10** button. Turn on **Long versions** if quiet speech seems missing.
6. **Check a cut.** Try **Hear context · ±10s** for a quick replay with the surrounding audio. Choose **Hear Original here** to keep listening to the uncut version.

For the next batch, reopen the launcher and click **Find & load new recordings** again. Completed imports are skipped. **Refresh** only checks the finished library. When processing is done, press **Ctrl+C** in the launcher window to stop the player.

## Which version should I use?

| Version | What you hear | When to use it |
| --- | --- | --- |
| **Short** | Likely speech with background noise reduced and long gaps removed | First pass through the day |
| **Long** | Everything kept in Short, plus any extra speech found in a louder detection pass | Quiet or distant voices |
| **Original** | The untouched recording with all gaps, sounds and voices | Check a transition or listen for sounds the detector may skip |

Short and Long can be identical. Both can miss soft words, crying or other important sounds, and both can keep noise. Keep the originals and a separate backup.

## Learn more

- [Player guide with screenshots](docs/player.md) covers playback speed, skipping, search, time jumps and cut markers.
- [Library and recorder guide](docs/library.md) covers backups, fixing the displayed clock, duplicate imports and command-line options.
- [Contributing](CONTRIBUTING.md) explains how to run the source and tests. [Report an issue](https://github.com/YBagam1/tiny-listener/issues) without uploading private recordings or logs.

**Privacy and cost.** Audio stays on your computer. The app detects likely speech in any language without converting it to text. There is no account, API key or per-minute fee. Processing and playback work offline once the tools are installed.

[MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [Releases and checksums](https://github.com/YBagam1/tiny-listener/releases)
