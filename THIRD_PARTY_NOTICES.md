# Third-party notices

## Silero VAD model

`baby-player/assets/ggml-silero-v6.2.0.bin` is the bundled Silero VAD v6.2 speech detection model in GGML format. Copyright belongs to the Silero Team under the MIT license in `baby-player/assets/SILERO-LICENSE.txt`.

- Upstream project: https://github.com/snakers4/silero-vad
- Distribution used: https://github.com/chidiwilliams/buzz/releases/tag/v1.4.5
- SHA-256: `2aa269b785eeb53a82983a20501ddf7c1d9c48e33ab63a41391ac6c9f7fb6987`

The installer verifies this checksum before using the model. The Buzz application is not needed.

## Separately installed tools

Tiny Listener installs FFmpeg and whisper.cpp separately. Each tool retains its upstream license and dependency notices.

- On Mac, setup uses Homebrew.
- On Windows, setup downloads the [FFmpeg essentials build](https://github.com/GyanD/codexffmpeg/releases/tag/9.1) and the [whisper.cpp x64 build](https://github.com/ggml-org/whisper.cpp/releases/tag/v1.9.2). The exact download URLs and SHA-256 checksums are in [windows_tools.py](windows_tools.py). The launcher uses WinGet for missing Python or Microsoft Visual C++ runtime prerequisites.

### Upstream projects

- FFmpeg: https://ffmpeg.org/legal.html
- whisper.cpp: https://github.com/ggml-org/whisper.cpp
- Homebrew: https://brew.sh/

The application runs these tools locally. No paid transcription service is used.
