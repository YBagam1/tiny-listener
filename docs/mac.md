# Install Tiny Listener on a Mac

[Home](../README.md) · [Windows setup](windows.md) · [Player guide](player.md)

## Before you start

- Choose **Apple menu → About This Mac** to check your chip and macOS version. Apple Silicon and macOS 15 or later are recommended. [Homebrew lists its supported systems here](https://docs.brew.sh/Installation#macos-requirements). Older versions or Intel Macs may need lengthy builds that can fail.
- Use an internet connection for the first setup. Allow space for the tools, a local original, two cleaned files and temporary audio.
- Setup uses your home folder’s **Downloads** directory. If it already contains unrelated files named `setup.py`, `shorten_audio.py`, `Setup and Start.command` or a folder named `baby-player`, move those unrelated items somewhere safe first. Setup copies its own files to those names.

## 1. Download and open the launcher

1. [Download tiny-listener-macos.zip](https://github.com/YBagam1/tiny-listener/releases/latest/download/tiny-listener-macos.zip). If Safari already extracted it, look for **tiny-listener** in Downloads. Otherwise double-click the ZIP in Finder.
2. Open the extracted **tiny-listener** folder. Keep its contents together.
3. Double-click **Setup and Start.command**. If Terminal opens, keep it open and [continue to step 2](#2-let-setup-check-the-tools). The first run can take several minutes.

### If you see “unidentified developer” or “Apple could not verify”

The launcher is unsigned. macOS may block it before Terminal opens. Only continue if you trust the download and got it from [Tiny Listener’s GitHub releases](https://github.com/YBagam1/tiny-listener/releases). You can [check the ZIP’s checksum](#optional-checks) first. **Stop if macOS reports malware or a damaged file.**

1. Click **OK** or **Done** to close the warning.
2. Open **Apple menu → System Settings → Privacy & Security**.
3. Scroll down to **Security**. Find the message naming **Setup and Start.command**.
4. Click **Open Anyway** for that file. On some versions of macOS, click **Open** first.
5. Confirm the prompt. If asked, enter your Mac login password. Leave Terminal open and [continue to step 2](#2-let-setup-check-the-tools).

**Can’t find the button?** It appears for about an hour after a blocked launch. Double-click the launcher again, dismiss the warning and return to **Privacy & Security**. Keep system-wide protection enabled. [Apple’s guide to this warning](https://support.apple.com/guide/mac-help/open-a-mac-app-from-an-unknown-developer-mh40616/mac)

### Optional Terminal launch

To start from Terminal, open **Applications → Utilities → Terminal**. With the extracted folder in its default location, run these lines together.

```sh
cd "$HOME/Downloads/tiny-listener" && /bin/zsh "Setup and Start.command"
```

If the folder has a different name, type `cd` followed by a space, drag the extracted folder into Terminal and press Return. Then run `/bin/zsh "Setup and Start.command"`.

## 2. Let setup check the tools

Already have Homebrew? The launcher finds it in the standard location and continues.

If the Homebrew page opens, **leave the launcher window open**. Homebrew installs the tools Tiny Listener needs. On Apple Silicon you can download the **.pkg** installer from the [official Homebrew release](https://github.com/Homebrew/brew/releases/latest) and follow its prompts. The [Homebrew installation guide](https://docs.brew.sh/Installation) also describes the Terminal method. When installation finishes, return to the waiting launcher and press **Return**.

The launcher checks Python, [FFmpeg](https://formulae.brew.sh/formula/ffmpeg) and [whisper.cpp](https://formulae.brew.sh/formula/whisper.cpp). It installs missing tools, checks the bundled speech model and runs a short audio test. No Buzz app or transcription model is needed.

## 3. Confirm the player is ready

Wait for `Ready: http://127.0.0.1:8765/` or `Player is already running`. Chrome opens if installed. Otherwise the launcher uses your default browser. You can also [open the player](http://127.0.0.1:8765/) yourself.

An empty library on the first launch is normal. Connect the recorder or put a **copy** of a WAV in Downloads. Click **Find & load new recordings**. If prompted, let Terminal access Downloads and the removable volume you want to import. The button scans all eligible WAVs and moves successful Downloads inputs to **Downloads → processed**. The files on the recorder stay in place.

[Follow the illustrated walkthrough](player.md) to play, skip, change speed and hear the original.

## Open it again or update

- **Stop** after the import finishes. Press **Control+C** in the Terminal window that started the player. Closing the browser tab alone leaves the server running.
- **Reopen** by double-clicking **Setup and Start.command** directly in Downloads. After installation you can also use this command from any Terminal folder.

  ```sh
  /bin/zsh "$HOME/Downloads/Setup and Start.command"
  ```

- **Update** by stopping the old player, [backing up the library](library.md), extracting the new ZIP and running the launcher **inside the new folder**. Setup preserves your library and existing clock correction. Reload the browser tab after restarting.

## Troubleshooting

| Symptom | What to try |
| --- | --- |
| Homebrew opens every time | Finish installing it in the standard location, then press Return in the waiting window. Check with `/opt/homebrew/bin/brew --version` on Apple Silicon. |
| A long build fails with a `make` error | Check your macOS version first. On a supported system, follow any prompts for Command Line Tools. Run `/opt/homebrew/bin/brew doctor` on Apple Silicon and check the first reported error. |
| The browser cannot connect | Find the Terminal window and check for **Ready**. If the window closed, reopen the launcher. Use the exact local address it prints. |
| Port 8765 is busy | Stop the earlier player, or run `/bin/zsh "$HOME/Downloads/Setup and Start.command" --port 8766` after installation. Open [port 8766](http://127.0.0.1:8766/). |
| The USB recorder is missing | Check that it appears in Finder under Locations. Review **System Settings → Privacy & Security → Files & Folders** for Terminal access. If necessary, copy the WAVs directly into Downloads and run **Find & load new recordings**. |
| Speech model checksum mismatch | Extract a fresh ZIP from the official release and run its launcher. Keep the bundled assets together. |

### Optional checks

To verify the download before extracting it, run the command below if the ZIP is still in Downloads. Compare the full result with the Mac entry in **SHA256SUMS.txt** on the [same release](https://github.com/YBagam1/tiny-listener/releases/latest).

```sh
shasum -a 256 "$HOME/Downloads/tiny-listener-macos.zip"
```

After installation, check the installed tools and model without starting the player.

```sh
/opt/homebrew/bin/python3 "$HOME/Downloads/setup.py" --check
```

Expect `Dependency checks passed.` This command assumes the standard Apple Silicon Homebrew location.
