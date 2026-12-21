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
4. New time settings travel with logs. If you use a legacy clock correction, transfer the separate file described below. Start the player and test a recording in Short, Long and Original before removing any old copy.

Playback positions and speed are saved in the browser. They do not travel with these folders.

## Correct an inaccurate recorder clock

When the first recordings appear in a library without a saved clock, **When was this recorded?** opens. If you do not remember the time, choose **Skip for now**. You can always click **Set time** beside the recorder time in the library.

1. Choose a recording you recognize. You can also make a short test recording and note the exact time you stop it.
2. Select **Start** or **End**. Use the time of the full original recording. End is available when the original is linked. The player subtracts its full length, including the parts that were cut.
3. Enter the local date and time. Include the correct day if the recording crossed midnight.
4. Check which files the change will affect, then choose **Save time**. Check a second recording to make sure the adjustment fits.

<img src="images/clock.png" width="480" alt="Recorder clock setup with a recording selected, its end date and time, and the option to adjust other dated recordings">

| What the app finds | How to set the time |
| --- | --- |
| A date and time in the filename | Confirm the suggested start or enter the correct time. Leave **Apply this clock adjustment to other dated recordings** checked to apply the same difference to existing and future dated files. Uncheck it to adjust one recording. |
| An undated file with original USB timestamps | By default only the chosen recording changes. Enable **Estimate other undated USB recordings from file times** if the recorder updates its files when it stops recording. This uses each file’s last modification time and original duration. Some recorders or copy tools change those times. Verify the estimates. |
| No reliable timestamp | Set each recording separately. A sequence number alone cannot tell the app when you stopped and restarted recording. The app never treats the time it processed a file as the recording time. |

The player recognizes year-first names such as `R20250115-120000.WAV`, `20250115_120000.wav` and `REC_2025-01-15_12-00-00.wav`. For older USB imports, it looks for matching file times in the saved USB index. A new import is usually unnecessary.

**Example.** A file is labeled 12:00 and lasts 5 minutes. You know you stopped the recorder at 17:10. Select **End** and enter 17:10 on the actual date. The player shows a start of about 17:05. A second dated recording labeled 13:00 on the same recorder day will start at about 18:05 if you apply the adjustment to other files.

The **≈** symbol marks estimated times. Grouping, search and the clock during playback update together. The adjustment leaves audio, filenames and playback time maps unchanged. Each library has one adjustment for dated files and one optional adjustment for undated USB files. A time set for a single recording takes priority. If you use different recorders or a recorder resets, check before applying one adjustment to the whole library.

**Where it is saved.** The player stores choices in `logs/recording-times.json` on this computer. They survive a restart or browser change. **Reset times** clears all adjustments made through the player, including individual entries. If you used an older `baby-player/clock-correction.json`, the app still reads it as the default for dated files. Keep that file when moving an older installation.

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
