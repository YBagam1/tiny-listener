# Install Tiny Listener on Windows

[Download the Windows ZIP](https://github.com/YBagam1/tiny-listener/releases/latest/download/tiny-listener-windows.zip) · [Player guide with screenshots](player.md) · [Mac setup](mac.md)

Use **Windows 11 on a 64-bit Intel or AMD PC** with a local NTFS Downloads folder. Windows on ARM is untested. You need an internet connection for the first setup and room for the recordings, temporary work files and two listening copies.

## First launch

1. [Download the Windows ZIP](https://github.com/YBagam1/tiny-listener/releases/latest/download/tiny-listener-windows.zip) from the project's GitHub release.
2. In File Explorer, right-click the ZIP and choose **Extract All…**. Pick a folder you plan to keep. Open the extracted folder until you see `baby-player` and `setup.py`.
3. Double-click **Setup and Start.cmd**. If the extensions are hidden, use **View → Show → File name extensions**. The similarly named `.command` file is for Macs.
4. A command window opens. Allow time for the first download. Review any Windows installation prompts. On a PC without the Microsoft Visual C++ runtime, installing it may require administrator approval.
5. Wait for **Dependency checks passed** and **Ready**. The default browser opens **Little Listening Room**. If the tab does not appear, open [the player](http://127.0.0.1:8765/) in Edge or Chrome on this PC.

**Leave the command window open.** The app runs from the extracted folder. For easy access, right-click the `.cmd` file and choose **Show more options → Send to → Desktop (create shortcut)**.

## Try one recording

1. Use a copy of a short WAV with clear talking. Press **Win+R**, enter `%USERPROFILE%\Downloads`, and put the WAV directly in this folder. This path can differ from a redirected Downloads shortcut.
2. Check the other WAVs there. **Find & load new recordings** processes all WAVs directly in this folder and searches removable drives, including subfolders. Move unrelated WAVs into a local subfolder and disconnect unrelated removable drives first.
3. Click **Find & load new recordings** and wait for the spinner to stop. Open the newest day and select the recording. Try **Long versions** for quieter speech or **Hear Original here** for the uncut audio.
4. For the next batch, plug in your recorder. Check that File Explorer shows a drive letter such as `E:\`. Click **Find & load new recordings** again. Keep the recorder connected until processing finishes, then eject it from Windows.

The player leaves recorder files on the device. It moves a successful Downloads input into `processed` as the original. The listening copies go to `final`, and time maps and import history go to `logs`. All three folders live in `%USERPROFILE%\Downloads`. Back them up together. See [library and recorder settings](library.md) for details.

**Stop and restart.** After any import finishes, press **Ctrl+C** in the command window. If asked to end the batch job, confirm. To listen again, double-click **Setup and Start.cmd**. Once installed, processing and playback work offline.

## What setup installs

- The launcher uses Python 3.12 or newer and the Microsoft Visual C++ x64 runtime. If either is missing, it uses [Windows Package Manager (WinGet)](https://learn.microsoft.com/windows/package-manager/winget/install) to install Python 3.13 for your account or the missing runtime.
- Setup downloads the [FFmpeg essentials build](https://github.com/GyanD/codexffmpeg/releases/tag/9.1) and [whisper.cpp x64 build](https://github.com/ggml-org/whisper.cpp/releases/tag/v1.9.2) for audio cleanup and speech detection. These two ZIPs total about 128 MB. It checks their SHA-256 hashes before extracting the tools into `%LOCALAPPDATA%\Tiny Listener\tools`.
- Setup verifies the bundled speech model and runs the tools on temporary silent audio. Your recordings stay on the computer. No microphone access, cloud account or API key is needed.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| Windows warns about an unfamiliar download | Check that the ZIP came from [the official release](https://github.com/YBagam1/tiny-listener/releases/latest). Compare the download with the checksum below. Keep protection enabled. If a policy blocks the launcher, contact the PC administrator. |
| WinGet is missing | Install or update [App Installer](https://apps.microsoft.com/detail/9nblggh4nns1). Alternatively install [Python for Windows](https://www.python.org/downloads/windows/) and the [Microsoft Visual C++ x64 runtime](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist) manually. Then reopen the launcher. |
| The setup reports a checksum mismatch | Stop and download a fresh release. If it repeats, report the failing tool name on [GitHub](https://github.com/YBagam1/tiny-listener/issues). Leave out recordings and private paths. |
| The recorder appears in Explorer but no recordings load | Some USB devices appear as fixed disks or portable devices. Automatic discovery only scans removable drive letters. Copy finished PCM WAVs into `%USERPROFILE%\Downloads` and retry after a few seconds. |
| Browser reports a connection error | Reopen the launcher. If port 8765 is busy, open PowerShell in the extracted folder and run `& ".\Setup and Start.cmd" --port 8766`. Use [port 8766](http://127.0.0.1:8766/). |

To verify the ZIP, open its containing folder in File Explorer, right-click an empty area, select **Open in Terminal**, and run this in PowerShell. Compare the hash with the Windows line in **SHA256SUMS.txt** for the [same release](https://github.com/YBagam1/tiny-listener/releases).

```powershell
Get-FileHash .\tiny-listener-windows.zip -Algorithm SHA256
```

## Update or remove the app

Stop the player first. To update, extract the new release into a fresh folder. New clock settings stay in the library. If you previously used a manual JSON calibration, copy `baby-player\clock-correction.json` from the previous installation into the new one. Start the new launcher. It reuses the same Downloads library.

To remove the player, remove the extracted folder, its desktop shortcut and `%LOCALAPPDATA%\Tiny Listener\tools`. Preserve your library and any custom calibration you need. Python and the Microsoft runtime can be shared by other apps.
