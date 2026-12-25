# Kobo Workshop for Windows

The workshop as a Windows program, made to be used with a Bluetooth controller. The finished setup is in `release/`.

**Install.** Run `Kobo-Workshop-Setup-1.2.0.exe`. It installs for you only and asks for no administrator password. The program is not signed, so Windows will warn that it does not know it: choose *More info*, then *Run anyway*. To check that the file is the one built here, compare it with `release/SHA256.txt` (`Get-FileHash` in PowerShell).

**Needs.** 64-bit Windows 10 or 11. It draws with WebView2, which is part of Windows 11; setup fetches it from Microsoft if it is missing. After that it needs no internet.

**The picture** uses sixteen drawing techniques. Settings, *How the picture is made*, explains each and switches it on or off. On *Automatic* the program leaves some out if the computer cannot keep up.

**Your guitars** are files in *Documents\Kobo Guitars*, saved as you work. Uninstalling leaves them alone. If something goes wrong, the program notes it in `%LOCALAPPDATA%\luthier.kobo.workshop\trouble.txt`.

| Folder | What is in it |
|---|---|
| `desk/` | The app's own pages: the curtain, the shelf of guitars, settings, the talk with Windows |
| `shell/` | The Windows program (Rust, Tauri 2): window, files, Bluetooth settings, battery, keeping the screen awake |
| `installer/` | The setup program (NSIS) and `art.js`, which draws the icon |
| `fonts/` | The three fonts, cut down to the characters in use |
| `test/` | `windows_test.py`: installs the setup on a real Windows machine and plays it with a virtual controller. GitHub runs it on every new setup. |

`sh release.sh` builds the setup from source on Linux. The workshop itself lives in `../web` and is the same one the web page runs.
