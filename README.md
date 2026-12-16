<p align="center">
  <img src="assets/readme/vdown-mark.webp" alt="vdown launcher mark" width="88">
</p>

<h1 align="center">vdown</h1>

<p align="center">Inspect a media link, choose a format, and save it for offline playback.</p>

<p align="center">
  <a href="https://github.com/dularacharith/vdown/releases/download/android-v2.1.1/vdown.apk"><strong>Download Android APK</strong></a>
  · <a href="https://github.com/dularacharith/vdown/releases/tag/v2.1.0">Desktop downloads</a>
  · <a href="#command-line">Command-line examples</a>
</p>

## Get vdown

| Platform | Get started |
| --- | --- |
| **Android 8.0 or later** | [Download vdown 2.1.1](https://github.com/dularacharith/vdown/releases/download/android-v2.1.1/vdown.apk) · [Android release notes](https://github.com/dularacharith/vdown/releases/tag/android-v2.1.1) |
| **Windows** | [Installer](https://github.com/dularacharith/vdown/releases/download/v2.1.0/vdown-setup.exe) · [Portable EXE](https://github.com/dularacharith/vdown/releases/download/v2.1.0/vdown.exe) |
| **Linux x86-64** | [AppImage](https://github.com/dularacharith/vdown/releases/download/v2.1.0/VDown-x86_64.AppImage) |
| **macOS, Linux, or Windows from source** | [Desktop and CLI installation](#install-from-source) |

## Android

<table>
  <tr>
    <td width="25%">
      <img src="assets/readme/android-home.webp" alt="vdown Android Home with an inspected sample link and video and audio options">
    </td>
    <td width="75%">
      <img src="assets/readme/android-themes.webp" alt="vdown Android Settings in Terracotta, Purple and White, and AMOLED Black">
    </td>
  </tr>
</table>

*Android app screenshots captured from the native Views in a test environment. Home shows sample media.*

1. Paste a URL on **Home**, tap the chain-link shortcut from any tab, or share a link to **vdown** through the Android share menu.
2. Tap **Check link**, choose **Video** or **Audio**, and confirm the download. Available streams and resolutions depend on the source.
3. Follow progress in **Downloads**. Tap a completed entry in **History** to find it in **Library**.
4. Tap a thumbnail for a centered preview. **Open in player** lets you choose a compatible app installed on the phone. The three-dot menu also offers sharing and deletion.

**Settings** includes Terracotta, Purple & White, and AMOLED Black themes, preferred video and audio options, and a **Save location** folder picker. The default folder is `Downloads/vdown`. New transfers use the selected folder. Background transfers use Android system notifications.

<details>
  <summary>View the Android design board</summary>

  <img src="assets/readme/android-design-board.webp" alt="Approved Terracotta design mockups for Home, Downloads, and Library">
  <p><em>Design mockups with illustrative media.</em></p>
</details>

To install with ADB, connect a device with USB debugging enabled and run `adb install -r vdown.apk`. Android requires matching signing certificates for an in-place update. The APK for this release uses a different certificate from the public v2.1.0 APK.

## Desktop

![vdown desktop app showing the link inspector and format controls with sample media](assets/readme/desktop-inspection.webp)

*Screenshot of the PyQt6 desktop app with a sample media entry.*

The desktop app has light and dark themes, video and audio selectors, a playlist item picker, and a searchable library. Inspect a link to see its metadata, set a destination, then follow transfer speed and ETA. From the library, you can play a file or open its containing folder.

On Linux, make the downloaded AppImage executable with `chmod +x VDown-x86_64.AppImage`, then run `./VDown-x86_64.AppImage`.

### Install from source

Use Python 3.9 or later. Install FFmpeg for stream merging and audio conversion, then clone the repository.

```bash
git clone https://github.com/dularacharith/vdown.git
cd vdown
```

| Platform | Install | Launch |
| --- | --- | --- |
| **macOS / Linux** | `bash install.sh` | `vdown-gui` or `vdown` |
| **Windows** | `.\install.bat` | `.\vdown-gui.bat` or `.\vdown.bat` |
| **Python environment** | `python -m pip install -e .` | `vdown-gui` or `vdown` |

The macOS installer also creates `~/Applications/VDown.app`. You can launch the interface from the CLI with `vdown --gui`.

## Command line

Run `vdown` by itself for the interactive wizard, or pass a URL and options directly. On Windows, use `.\vdown.bat` with the same arguments if you installed using the script.

```bash
# Inspect a link and list its formats
vdown "https://example.org/media.mp4" --info

# Choose a video quality and destination folder
vdown "https://example.org/media.mp4" -q 1080p -d ./downloads

# Convert a source to FLAC with FFmpeg
vdown "https://example.org/media.mp4" --audio-only --audio-format flac

# Download items 1 through 5 from a supported playlist
vdown "https://www.youtube.com/playlist?list=PLAYLIST_ID" --playlist-items 1-5

# Download the URLs listed in a text file
vdown --batch links.txt -d ./downloads
```

Run `vdown --help` for the full list, including stream IDs, audio bitrate, browser session options, subtitles, and rate limiting.

## How it works

```mermaid
flowchart LR
    Link["Pasted or shared media URL"]
    Link --> Mobile["Native Android app"]
    Link --> Desktop["Desktop app or CLI"]
    Mobile --> Resolve["Android link resolvers"]
    Resolve --> Transfer["Background transfer"]
    Transfer --> Media["Android Downloads, History, and Library"]
    Desktop --> Extract["Python extraction via yt-dlp or direct HTTP"]
    Extract --> Convert["FFmpeg when merging or converting"]
    Convert --> Files["Desktop output folder and library"]
```

| Code | Role |
| --- | --- |
| [`android/`](android/) | Java and AndroidX app. Link inspection, background transfers, folder access, download history, and preview playback. |
| [`simple_downloader/`](simple_downloader/) | Python download engine and command-line interface. |
| [`simple_downloader/gui/`](simple_downloader/gui/) | PyQt6 desktop interface for inspection, downloads, and the local library. |
| [`tests/`](tests/) | Python unit and integration tests. |

The Android and Python apps use different media pipelines. The desktop app and CLI offer FFmpeg conversion. Android saves the stream supplied by its resolver, and support varies by site and source.

## Build and test

**Android.** Install JDK 17 and Android SDK Platform 34. From the repository root, run:

```bash
cd android
bash ./gradlew assembleRelease lintRelease
```

On Windows with Java on `PATH`, run the same Gradle wrapper from `android/`:

```powershell
java -classpath gradle/wrapper/gradle-wrapper.jar org.gradle.wrapper.GradleWrapperMain assembleRelease lintRelease
```

The APK is written to `android/app/build/outputs/apk/release/app-release.apk`.

**Python.** With the project dependencies installed, run `python -m unittest discover -s tests`.

Report problems in [GitHub Issues](https://github.com/dularacharith/vdown/issues). Include your platform, app version, and a link or steps that reproduce the issue.
