# Listening with Tiny Listener

After [setup](../README.md), open [Little Listening Room](http://127.0.0.1:8765/) on the computer running the player. Keep the launcher window open.

**For a quick review**, start with **Short** at **1.5×**. If a sentence seems to jump, click **Hear context · ±10s**. To catch quieter voices throughout the recording, turn on **Long versions**.

[Import WAVs](#import-wavs) · [Find a recording](#find-a-recording) · [Playback controls](#playback-controls) · [Compare versions](#compare-versions) · [Hear what was cut](#hear-what-was-cut) · [Troubleshooting](#troubleshooting)

![Little Listening Room on Mac with the library on the left and a Short recording paused at 4:23 on the right](images/player.png)

*The screenshots use synthetic WAV files and example dates.*

## Import WAVs

1. Connect your recorder and wait until you can see its files. You can also put WAVs directly in **Downloads**, outside any subfolder.
2. Click **Find & load new recordings** below the list. This checks WAVs at the top of Downloads. It also searches recognized external drives and their subfolders. Disconnect unrelated drives first if you want to exclude them.
3. Wait for the spinner to stop before unplugging the recorder. The message shows how many files loaded, how many were already imported and how many were skipped or failed. Long recordings can take time.
4. If **When was this recorded?** appears, enter the original start or end time, or choose **Skip for now**. [See the clock guide](library.md#correct-an-inaccurate-recorder-clock).
5. Click a recording to play it. The list updates after import.

The importer leaves files on the recorder. It moves a new Downloads original into **processed** after saving and checking both versions. It skips known recordings on later scans. See [Library and file management](library.md) before moving or renaming anything.

**Refresh** checks the finished files in **final**. The player also checks that folder every 15 seconds. Use **Find & load new recordings** when you connect a device or add raw WAVs.

## Find a recording

- The newest day opens first. Click a date to expand or collapse it. Within a day, recordings run from earliest to latest. **First recording** marks the earliest dated recording in the library.
- Type part of a filename, date or displayed time into **Find a recording…**. Try `10:30` or `14 Jun`. Search temporarily expands matching days. Clear the field to restore your previous view.
- Search checks titles and filenames. It cannot search spoken words. The badge and **total listening** still count all recordings in the selected version.
- On a narrow screen, scroll below the player to find the library.

<img src="images/search.png" width="362" alt="Long versions selected. Searching for 10: reveals matching recordings across three days.">

## Playback controls

![Playback controls with the seek bar at 4:23, ten-second skip buttons around Play, volume on the left and speed set to 1.5× on the right](images/controls.png)

| To do this | Use this control |
| --- | --- |
| Play or pause | Click the yellow center button or the selected recording. Opening the page never starts playback. |
| Fast-forward or rewind | Click the curved **10** arrow on the right to skip ahead 10 seconds, or the left one to go back. Click three times for 30 seconds. |
| Jump several minutes | Click or drag the green bar. Elapsed time is on the left and total length on the right. Drag to the far left to start over. |
| Play another recording | Click the outer arrows for previous or next in time. They follow the whole selected version, even across folded days and outside search results. Playback stops at the end of a file. |
| Adjust volume | Drag the slider beside the speaker. All the way left silences the player. |
| Listen faster or slower | Open **Playback speed**. Try **0.75×** for unclear words, **1×** for normal speech, or **1.25×**, **1.5×** and **2×** for faster review. At 2×, ten minutes takes five. |

**Keyboard in Chrome.** Click a blank area of the page, then press **Space** to play or pause. Use **Tab** and **Shift+Tab** to move between controls. When the green bar has focus, **←** and **→** adjust the position in tenths of a second. When the volume slider has focus, they adjust volume instead.

**Resume later.** The browser saves playback speed, **Show cuts** and a listening position for each version. While you listen to Original, it saves the matching position in Short or Long. Reopen the same address in the same browser profile to resume. The page starts in Short with playback paused. Clearing site data removes saved preferences and positions.

## Compare versions

| Version | How to select it | What you hear |
| --- | --- | --- |
| **Short** | Leave **Long versions** off. | A shorter review of likely speech with gentle noise reduction. |
| **Long** | Turn on **Long versions** above the search box. | More sensitive speech detection can keep quieter words and more background noise. |
| **Original** | Click **Hear Original here** in either version. | The uncut recording starts playing at the matching moment, even if you were paused. |

The switch shows one version at a time. When both versions and their time maps are available, switching between Short and Long keeps the same moment and preserves play or pause. The elapsed time can change.

In the example above, **4:23 in Short** and **5:53 in Long** both match **8:13 in Original**. The recording started at **10:30:00**, so that moment was at **10:38:13** on the recorder clock. The line above the green bar shows both the original position and the clock time.

## Hear what was cut

**For a quick check**, click **Hear context · ±10s** while in Short or Long. The player switches to Original and plays up to ten seconds before and after the matching moment. In the example, you hear **8:03–8:23**, then return to **4:23** in Short. If you were paused, you return paused. Let the preview finish. Pausing, skipping, dragging the bar, changing speed or switching recordings or versions cancels the automatic return.

![Original context playing at 8:03 with shaded gaps under the bar and a Back to Short button](images/context.png)

**To review a longer gap**, click **Hear Original here**, then use the left **10** arrow or drag back to the start of the gap. Click **Back to Short** or **Back to Long** to continue playing. If you return from inside a cut, playback jumps to the next kept section, or to the end if nothing remains.

**To see the cuts**, check **Show cuts** beneath the bar. In Short or Long, small marks show where audio was removed. In Original, shaded bars show how much was removed and where. Hover over a mark to see the duration and original time range. The comparison on the right shows both full lengths. Turning this off only hides the marks and comparison.

## Troubleshooting

| Problem | What to try |
| --- | --- |
| The page cannot load | Start the launcher again and open the address it prints. Leave its window open. |
| No recordings appear | Clear search, turn off **Long versions**, then run **Find & load new recordings**. If the drive is missing, copy a WAV directly into Downloads and retry. |
| A file was skipped or failed | Wait for copying to finish. Check that the file is a complete, nonempty PCM WAV. A file with no detected speech can also fail. The importer keeps the source. |
| A voice is missing or hard to hear | Try Long at **0.75×**. For anything important, check Original. Speech detection can miss faint voices and young children. |
| Original or context is disabled | Context is available from Short and Long only. Check for the matching original in **processed** and time map in **logs**. After restoring missing files, reload the page. |
| Dates look wrong or unknown | Click **Set time** in the library and choose a recording, even if it appears under **Recording date unknown**. An **≈** marks an estimate. See [recorder clock settings](library.md#correct-an-inaccurate-recorder-clock). |
