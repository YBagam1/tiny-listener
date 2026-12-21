# Little Listening Room

This is the browser player included in [Tiny Listener](https://github.com/YBagam1/tiny-listener).

- [Install on Mac](https://github.com/YBagam1/tiny-listener/blob/main/docs/mac.md) or [Windows](https://github.com/YBagam1/tiny-listener/blob/main/docs/windows.md)
- [Follow the illustrated guide to playback, skipping and switching versions](https://github.com/YBagam1/tiny-listener/blob/main/docs/player.md)
- [Manage your recordings and adjust the recorder clock](https://github.com/YBagam1/tiny-listener/blob/main/docs/library.md)

## Start the server directly

After setup, open Terminal or PowerShell in this folder. On macOS run `python3 server.py`. On Windows use `py -3 server.py` with Python 3.12 or newer. Open [the player](http://127.0.0.1:8765/) on the same computer. Press **Ctrl+C** in the terminal to stop.

The default library is the `final` folder inside your home Downloads folder. Use `--directory` to select another folder of finished PCM WAVs. For example, on macOS you can run the following command.

```sh
python3 server.py --directory "$HOME/My Audio/final" --port 8766
```

Open [port 8766](http://127.0.0.1:8766/) for that example. The server expects `processed` and `logs` next to `final` for Original playback. The full processor and assets must also be installed for new imports.

**Changing the library does not change the input scan.** The import button still reads Downloads and supported external drives. It writes results to the selected library and archives successful Downloads inputs. Playing a recording alone leaves the files untouched.
