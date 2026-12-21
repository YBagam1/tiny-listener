# Third-party notices

## Silero VAD model

`baby-player/assets/ggml-silero-v6.2.0.bin` is the bundled Silero VAD v6.2 speech detection model in GGML format. Copyright belongs to the Silero Team under the MIT license in `baby-player/assets/SILERO-LICENSE.txt`.

- Upstream project: https://github.com/snakers4/silero-vad
- Distribution used: https://github.com/chidiwilliams/buzz/releases/tag/v1.4.5
- SHA-256: `2aa269b785eeb53a82983a20501ddf7c1d9c48e33ab63a41391ac6c9f7fb6987`

The installer verifies this checksum before using the model. The Buzz application is not needed.

## Separately installed tools

FFmpeg and whisper.cpp are installed through Homebrew, not included as executables in this repository. They retain their upstream licenses and dependency notices.

- FFmpeg: https://ffmpeg.org/legal.html
- whisper.cpp: https://github.com/ggml-org/whisper.cpp
- Homebrew: https://brew.sh/

The application runs these tools locally. No paid transcription service is used.
