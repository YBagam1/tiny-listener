# Little Listening Room

A local player for your finished WAV recordings. Uses Python's standard library; no packages, external fonts, analytics or audio uploads.

Start from Terminal:

```sh
python3 ~/Downloads/baby-player/server.py
```

Open **http://127.0.0.1:8765** in Chrome. Leave Terminal running while listening. Press Ctrl+C there to stop the player. Bookmark the page for later.

The library reads `~/Downloads/final` and checks for new WAV files every 15 seconds. It supports play/pause, previous/next, skip 10 seconds, seeking, volume, playback speed and remembering your position in this browser. Clicking a recording starts it. Nothing plays automatically when opening the page.

To use another folder:

```sh
python3 ~/Downloads/baby-player/server.py --directory "/path/to/final"
```

The player lists valid PCM WAV files directly inside that folder. It never modifies or moves recordings. Speech selection and noise cleanup remain in `~/Downloads/shorten_audio.py`.

For a different port, add `--port 8766`. Open the printed URL. If the default port is already in use, the player may already be running.

Verification:

```sh
python3 ~/Downloads/baby-player/test_server.py
```

Recording titles start with the recorder date/time encoded as RYYYYMMDD-HHMMSS and apply the saved correction in clock-correction.json. Corrected times are marked ≈ and shown to the minute. The library is ordered earliest first. Filenames without a valid timestamp show “Recording time unknown”.

Use **Hear original here** to switch from the shortened recording to the matching timestamp in the uncut original. **Back to shortened** returns to the corresponding kept section; if you are in a removed gap, it resumes at the next kept section. The player also shows the original offset and recorder clock time. Original playback requires the matching `-original.WAV` in the sibling `processed` folder and `-time-map.csv` in `logs`. Saved positions remain in shortened-audio time, even while listening to the original.

Clock calibration is optional and specific to each recorder. Copy `clock-correction.example.json` to `clock-correction.json` beside the server, then set `offset_seconds` to the difference between actual local time and the recorder's filename time. A positive value moves displayed times forward. Verify the correction with a recording whose actual start time you know. The correction affects display only; filenames and audio time maps are preserved. The real calibration file is excluded from version control.

## Reviewing and loading recordings

- **Hear context · ±10s** plays the original audio ten seconds before and after this moment, then returns to the same shortened position and prior play/pause state. Using transport controls cancels the automatic return.
- **Show cuts** is a small default-off toggle. It shows subtle markers for removed sections and original versus shortened lengths. The preference is saved in this browser.
- Recordings are grouped by corrected day, newest day first and open by default. Older days are folded; manual folds stay during refresh. Search temporarily reveals matching days.
- **Find & load new recordings** checks WAVs directly in Downloads and recursively on mounted external media. It runs the existing shorten_audio.py locally, shows a waiting spinner and refreshes the list when done. Existing recordings are deduplicated by content. Downloads originals are archived after success; mounted-media originals stay in place. Hidden, system, symlink and generated output folders are skipped. Incomplete or changing files stay untouched and can be retried.

Only one import job runs at a time. Leave the local server running while it finishes. Mounted volumes whose external-media metadata cannot be read are skipped.

Successful USB imports are indexed in `logs/import-source-index.json`. The volume UUID, relative filename, inode, size and timestamps identify unchanged files, which are skipped without reading or copying their contents. Changed or unfamiliar files are hashed before copying; known content is skipped. The index is used only while both local versions and their time maps still validate. The first scan after an upgrade hashes existing files once to build the index. If a volume has no UUID or the index is missing or damaged, discovery falls back to hashing before copying.

## Short, Long and Original

Every new run (website or command line) creates both `NAME-short.wav` and `NAME-long.wav`. Short uses the existing speech selection. Long adds speech detected on a 4x amplified, limited detection copy; exported audio uses the same gentle cleanup. Both have their own `NAME-short-time-map.csv` / `NAME-long-time-map.csv` and settings under logs. One unmodified `NAME-original.WAV` is kept in processed. The input moves only after both versions finish.

The small **Long versions** switch starts off: off lists only Short, on lists only Long. Switching converts the listening position through the Original timeline, preserving play/pause state. **Hear Original here** and context preview work for either version. Older libraries need a complete Short/Long pair before an import is considered finished.
