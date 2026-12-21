# Look after your recordings

[Home](../README.md) · [Mac](mac.md) · [Windows](windows.md) · [Player controls](player.md)

## What the import button checks

**Find & load new recordings** starts a scan. The library refreshes every 15 seconds, but it only scans for new inputs when you click that button.

| Location | Where Tiny Listener looks | After a successful new import |
| --- | --- | --- |
| The Downloads folder in your home directory | WAVs directly in that folder | The original is archived in `processed` and the loose input is removed |
| A supported recorder or external drive | WAVs in folders and subfolders, including `RECORD` | The original stays on the drive and a copy goes into `processed` |

On Mac, eject unrelated external drives before scanning. On Windows, the drive needs a drive letter and must be identified as removable. If a device only appears as a phone or a fixed disk on Windows, copy the WAVs into Downloads first. The importer skips hidden names beginning with a dot, linked folders and generated folders named `processed`, `final` or `logs`.

**Try just one recording.** Copy a finished WAV into Downloads. Put unrelated WAVs in a subfolder, disconnect other media, wait a few seconds and click **Find & load new recordings**. For best compatibility use uncompressed PCM WAV. Renaming an MP3 to WAV does not convert it.

## Check the result

A recording named `R20250115-120000.WAV` produces a set like this in your home folder. Capitalization may vary.

```text
Downloads/
├── processed/
│   └── R20250115-120000-original.wav
├── final/
│   ├── R20250115-120000-short.wav
│   └── R20250115-120000-long.wav
└── logs/
    ├── R20250115-120000-short-time-map.csv
    ├── R20250115-120000-long-time-map.csv
    ├── R20250115-120000-short-settings.json
    └── R20250115-120000-long-settings.json
```

The logs folder also holds processing details and may contain a USB index. Each time map links a section of cleaned audio to the original. Renaming one file or removing the maps can disable **Hear Original here** and **Hear context**. Give someone the installer to share the app. The three library folders contain private audio, filenames or paths.

### What happens on the next scan?

The importer checks that both saved versions, their settings and their time maps still match the local original. It can skip unchanged files on an indexed recorder without copying them again. New or changed files are checked by content before copying. When the device has no stable identifier or the index is missing, that check may need to read each file again. A large local library can also take time to validate.

- **Already imported** means the local library has a complete matching recording. A duplicate loose file can remain in Downloads.
- **Skipped or failed** can mean a WAV is empty, incomplete, still being copied or has no detectable speech. Wait for the copy to finish. Check the source file in an audio player, check free disk space and retry. Keep the original if speech is too quiet to detect.
- **Same name, different audio** gets a unique suffix during web import. Keep the new set of files together.

## Back up or move the library

1. Wait for imports to finish. Stop the player with **Ctrl+C** in its launcher window.
2. Copy **processed**, **final** and **logs** together to private storage. Keep a backup outside Downloads before using any download cleanup tool.
3. On a new computer, install the app, then stop it. Copy those three folders into the new home folder’s Downloads directory. For an existing library, back it up first and check for name conflicts. Avoid overwriting existing recordings.
4. If you use a clock correction, transfer the separate file described below. Start the player and test a recording in Short, Long and Original before removing any old copy.

Playback positions and speed are saved in the browser. They do not travel with these folders.

## Correct an inaccurate recorder clock

Tiny Listener reads the start time from filenames beginning with `RYYYYMMDD-HHMMSS`. For example, `R20250115-120000.WAV` means 15 January 2025 at 12:00:00. Files with unrecognized dates still play and show **Recording time unknown**.

1. Make a short test recording. Note its actual **start** date and time. If you only know when it ended, subtract its **original** duration.
2. Calculate **actual start minus filename start**, including any difference in days. For a file labeled 12:00 that actually began at 13:00 on the same day, use `3600`. If it began at 11:30, use `-1800`.
3. Find the active `baby-player` folder. On Mac it is in Downloads. On Windows it is inside the extracted app folder. Copy `clock-correction.example.json` there as `clock-correction.json`. Use a plain-text editor and make sure the file has no extra `.txt` extension.
4. For the one-hour example, save the following content.

   ```json
   {
     "offset_seconds": 3600,
     "note": "Estimated from a known start time"
   }
   ```

5. Click **Refresh** and check another recording. Corrected times show **≈**. Move the custom JSON file out of the app folder and refresh to restore the recorder’s times.

One correction applies to the whole library. A reset, daylight saving change or clock drift can make older estimates inaccurate. This setting changes the clock display and day grouping only. The WAVs, names, and playback time maps stay the same.

## Optional command line

Use the web importer for a USB device. The command line **moves** successful input files to `processed` and expects a local file system that supports hard links. Work on copies in a separate folder with unique names. Use an empty output folder for new settings.

On an Apple Silicon Mac after setup, put a test file named `sample.wav` in a folder named `Trial` under Downloads. Run one of these commands.

```sh
/opt/homebrew/bin/python3 "$HOME/Downloads/shorten_audio.py" "$HOME/Downloads/Trial/sample.wav"
```

To process every WAV directly in that folder, run this instead.

```sh
/opt/homebrew/bin/python3 "$HOME/Downloads/shorten_audio.py" "$HOME/Downloads/Trial" --output "$HOME/Downloads"
```

On Windows, open PowerShell in the extracted app folder. Use the Python command available on your system, such as `py -3` or `python`.

```powershell
py -3 .\shorten_audio.py "$HOME\Downloads\Trial" --output "$HOME\Downloads"
```

| Option | Default | Use |
| --- | --- | --- |
| `--output` | Input folder | Parent for all three folders. Choose your home Downloads folder to show results in the default player. |
| `--threshold` | `0.4` | Try `0.3` to detect more faint speech. Lower values can keep more background noise. |
| `--padding` | `0.75` | Seconds kept on each side of detected speech. Try `1.0` if words sound clipped. |

The command line skips subfolders. The web button always uses the default settings. If Short detects no speech, processing stops before the extra Long pass. In that case, try a lower threshold on a fresh copy or listen to the original.
