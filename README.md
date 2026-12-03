Language: EN | [简中](README.zh-CN.md)

<p align="center">
  <img width="168" alt="The Recordly mark in red with gold sparkles" src="public/app-icons/recordlymac-512.png" />
</p>

<h1 align="center">Recordly for macOS, with a few fixes</h1>

<p align="center">
  A fork of <a href="https://github.com/webadderallorg/Recordly">Recordly</a> 2.0 that keeps exported audio in sync with the video, records windows and areas with a fraction of the memory, never updates itself, and leaves out the account, upgrade prompts and announcements.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/macOS-Apple%20Silicon-111827?style=for-the-badge" alt="macOS on Apple Silicon" />
  <img src="https://img.shields.io/badge/license-AGPL--3.0-dc2626?style=for-the-badge" alt="AGPL 3.0 license" />
</p>

## What this fork changes

| | Recordly 2.0 | This fork |
| --- | --- | --- |
| **Exports** | When an export mixes the audio itself, for example with a speed change, an audio region or a changed track volume, the audio lands 44 ms after the video. | Exported audio lines up with the video. |
| **Window and area recordings** | The helper captures the whole display and crops every frame in software. While it records a 1440 × 960 window for 6 seconds, the capture helper peaks at 232 MB of memory and uses 0.9 s of CPU. | ScreenCaptureKit crops the display itself. The same recording peaks at 14 MB and uses 0.3 s of CPU, at the same 58 fps. |
| **Sharpness** | On a 1x display, a window with an odd width or height is scaled by a fraction of a pixel and blurs. | Crops land on whole screen pixels. |
| **Updates** | Updates itself from upstream releases. | Never updates itself. Rebuild the fork to update. |
| **Account and promotions** | Shows sign-in, Upgrade buttons and Plus badges, share links, announcements, a Feedback dialog, error reports to upstream and a first-launch reveal with music. | Shows none of them. |

It also uses Inter for the interface, Berkeley Mono for code when it is installed, and a red icon with gold sparkles so it is easy to tell apart from an official install.

One switch, `LOCAL_ONLY` in `src/shared/localOnly.ts`, turns off updates, the account and the promotions. `src/shared/localOnly.test.tsx` fails when a component or label from one of those features renders without checking it, so a merge from upstream cannot bring one back unnoticed.

The two fixes are open upstream as [#1088](https://github.com/webadderallorg/Recordly/pull/1088) and [#1089](https://github.com/webadderallorg/Recordly/pull/1089).

## Why exported audio was late

Every AAC file starts with encoder priming. The macOS recorder's files have 2112 samples of it, 44 ms at 48 kHz, and the container marks where the real audio starts. When an export mixes audio, it decodes each file with WebCodecs, and it kept everything the decoder returned, priming included. Exported audio landed 44 ms after the video while the editor preview played in sync. The fork drops the frames decoded before each stream's start time, read from the track that is actually decoded.

## Lighter, sharper window and area recordings

To record a window or an area, Recordly 2.0 captures the whole display, which is a 3456 × 2234 BGRA frame on a 16-inch MacBook Pro, and cuts the window out of every frame with Core Image. The fork sets ScreenCaptureKit's `sourceRect` instead, so frames arrive at the recording's size and the crop follows the window as it moves.

Recordly 2.0 also rounds the crop down to an even number of pixels and scales the window into it. On a 1x display, a window with an odd width or height comes out blurred. The fork snaps the crop to whole pixels and trims it to an even size, so a recording holds the screen's own pixels.

![A 401 by 301 point window recorded on a 1x display](docs/media/fork/odd-width-window.png)

## Build and install (Apple Silicon)

```bash
brew install pkgconf cmake
git clone https://github.com/Kevin-Liu-01/Recordly.git
cd Recordly
npm ci
npx tsc && npx vite build --config vite.config.ts && npm run normalize:electron-main-cjs
npx electron-builder --mac dir --arm64 --publish never -c.mac.notarize=false
```

`npm ci` builds FFmpeg and the speech-to-text runtime from source, which needs `pkg-config` and CMake and takes several minutes.

Quit Recordly and copy `release/mac-arm64/Recordly.app` to `/Applications`. The first recording asks for Screen & System Audio Recording, Accessibility, and Microphone or Camera when they are turned on.

Add `-c.mac.identity="<codesigning identity>"` to the `electron-builder` command to sign every build with the same identity, so macOS keeps those permissions across rebuilds. If permissions stop working after the signature changes, run `tccutil reset All dev.recordly.app` and reopen Recordly.

## Staying in sync with upstream

```bash
git remote add upstream https://github.com/webadderallorg/Recordly.git
git fetch upstream
git merge upstream/main
```

Upstream rewrote its history for 2.0, so this fork was rebuilt on top of it. The 1.4-based fork is kept on the [`fork-1.4`](https://github.com/Kevin-Liu-01/Recordly/tree/fork-1.4) branch.

## Credits and license

Recordly is made by [webadderall](https://github.com/webadderall) and contributors and is licensed under [AGPL-3.0](LICENSE). This fork's changes are released under the same license. Inter is by Rasmus Andersson under the SIL Open Font License and ships in `src/assets/fonts/inter`. Berkeley Mono is a commercial font and is not included; without it, code text uses the system monospace font.

---

> [!NOTE]
> The rest of this file is the original Recordly README. Its download links point to upstream's official releases, which do not include this fork's changes.

<p align="center">
  <img width="220" alt="Recordly Logo" src="https://github.com/user-attachments/assets/414b8838-6731-45d4-a815-6e3c0aa1fe52" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/macOS%20%7C%20Windows%20%7C%20Linux-111827?style=for-the-badge" alt="macOS Windows Linux" />
  <img src="https://img.shields.io/badge/open%20source-AGPL3.0-2563eb?style=for-the-badge" alt="AGPL 3.0 license" />
</p>

### Create polished demo videos in minutes
[Recordly](https://www.recordly.dev) is your **open-source screen recorder** and editor for **walkthroughs, demos, product videos**, and more. 
**Accepting PRs.**

<img width="1280" height="720" alt="MP4 to GIF export (4)" src="https://github.com/user-attachments/assets/e6d68606-5fc0-4f70-99cd-7521982dc13b" />


---
### Backed by the community
<a href="https://coderabbit.link/recordly">
    <picture>
          <source media="(prefers-color-scheme: dark)" srcset="https://www.coderabbit.ai/content/assets/white-typemark.svg">
          <source media="(prefers-color-scheme: light)" srcset="https://www.coderabbit.ai/content/assets/orange-typemark.svg">
          <img alt="CodeRabbit" height="44" src="https://www.coderabbit.ai/content/assets/orange-typemark.svg" />
    </picture>
</a>

---

## What is Recordly?

Recordly is a desktop app for recording and editing screen captures with motion-driven presentation tools built in. Instead of sending raw footage to a motion designer just to add zooms, cursor polish, or a styled background, Recordly handles that workflow in one place for free.

Recordly runs on:

- **macOS** 14.0+
- **Windows** 10 Build 19041+
- **Linux** on modern distros

Platform notes:

- **macOS** uses native ScreenCaptureKit-based capture helpers.
- **Windows** uses a native Windows Graphics Capture (WGC) helper on supported builds, with native WASAPI audio support.
- **Linux** records through Electron capture APIs. X11 uses a screen/window source list; Wayland opens the system picker when recording starts. Cursor hiding is not supported on Linux today.

---

# Core Features

## Auto-zooms, cursor polish, and styled frames
Recordly can automatically emphasize activity with zoom suggestions, smooth cursor movement, add motion effects, and place the final composition inside a styled frame with wallpapers, colors, gradients, blur, padding, and shadows.

<p>
  <img src="./docs/media/feature1.gif" width="450" alt="Recordly cursor and zoom demo video">
</p>

## Dynamic webcam bubble overlays
Add webcam footage as an overlay bubble, position it with presets or custom coordinates, mirror it, control shadow and roundness, and optionally make it react to zoom so it stays visually balanced during motion.

<p>
  <img src="./docs/media/feature2.gif" width="450" alt="Recordly webcam overlay demo video">
</p>

## Timeline editing built for demos
Use drag-and-drop timeline tools for zooms, trims, speed regions, annotations, extra audio regions, and crop-aware edits. Save and reopen work as `.recordly` project files.

<p>
  <img width="450" alt="timeline editor" src="https://github.com/user-attachments/assets/3692bd8f-7b8d-4a93-b696-d17c828487ea" />
</p>

---

## All Features

### Recording

- Record an entire display or a single app window
- Jump directly from recording into the editor
- Capture microphone audio and system audio
- Press Ctrl+Alt+Z (Cmd+Option+Z on macOS) while recording to mark a zoom at the pointer
- Use native capture backends where supported
- Resume editing from saved `.recordly` project files
- Open existing recordings or existing project files from the app

### Timeline and Editing

- Drag-and-drop timeline editing
- Trim unwanted sections
- Add manual zoom regions
- Use automatic zoom suggestions based on cursor activity
- Add speed-up and slow-down regions
- Add text, image, and figure annotations
- Add extra audio regions on the timeline
- Crop the recorded frame
- Save and reopen projects with editor state preserved

### Cursor Controls

- Show or hide the rendered cursor overlay
- Cursor size adjustment
- Cursor smoothing
- Cursor motion blur
- Cursor click bounce
- Cursor sway
- Cursor loop mode for cleaner looping exports
- macOS-style cursor assets for the rendered overlay

### Webcam Overlay

- Enable or disable webcam overlay footage
- Upload, replace, or remove webcam footage
- Mirror webcam footage
- Size control
- Preset positions and custom X/Y placement
- Margin control
- Roundness control
- Shadow control
- Optional zoom-reactive webcam scaling

### Frame Styling and Backgrounds

- Built-in wallpapers
- Runtime wallpaper discovery from the wallpapers directory
- Custom uploaded backgrounds
- Solid color backgrounds
- Gradient backgrounds
- Frame padding
- Rounded corners
- Background blur
- Drop shadows
- Aspect ratio presets for the final frame

### Export

- MP4 export
- GIF export
- Export quality selection
- GIF frame-rate selection
- GIF loop toggle
- GIF size presets
- Aspect ratio and output dimension controls
- Reveal exported files in the system file manager

### Workflow and Usability

- Customizable keyboard shortcuts
- In-app shortcut reference
- Feedback and issue links from the editor
- Project persistence for editor preferences
- Faster preview recovery after export
---

# Screenshots

<p align="center">
  <img src="https://i.postimg.cc/8CrQtGJf/Screenshot-2026-04-30-at-5-11-52-pm.png" width="700" alt="Recordly recording interface screenshot">
</p>

<p align="center">
  <img src="https://i.postimg.cc/pLSMfrTM/Screenshot-2026-04-30-at-5-11-45-pm.png" width="700" alt="Recordly editor screenshot">
</p>

<p align="center">
  <img src="https://i.postimg.cc/Zn9VY6bg/Screenshot-2026-03-18-at-6-32-59-pm.png" width="700" alt="Recordly timeline screenshot">
</p>

---

# Installation

## Download a build

Prebuilt releases are available at:

https://github.com/webadderallorg/Recordly/releases

## Windows ZIP

If a release provides `Recordly-windows-x64.zip`, extract the entire archive to a folder and open `Recordly.exe` from that folder. To update without running an installer, download and extract the ZIP from a newer release.

---

## Linux AppImage

If the AppImage appears to do nothing when opened from a file manager, run it from a terminal to see the error.
Open the terminal in the folder containing the downloaded AppImage before running these commands.

```bash
chmod +x ./Recordly-linux-x64.AppImage
./Recordly-linux-x64.AppImage
```

If you see `libfuse.so.2` in the error, install the FUSE 2 compatibility package for your distribution. See the [AppImage FUSE guide](https://docs.appimage.org/user-guide/troubleshooting/fuse.html) for package names such as `libfuse2` and `libfuse2t64`.

You can also extract and launch the AppImage without FUSE.

```bash
./Recordly-linux-x64.AppImage --appimage-extract-and-run
```

### Ubuntu: sandbox launch error

On Ubuntu 24.04 and later, the downloaded AppImage can abort at startup with a fatal error from `setuid_sandbox_host.cc`: the SUID sandbox helper was found, but `chrome-sandbox` is not configured correctly. The same abort has been reported on TUXEDO OS.

AppArmor can restrict unprivileged user namespaces. Chromium then falls back to its `chrome-sandbox` helper and exits, because that helper inside an AppImage is not setuid root. This is a different problem from the missing FUSE dependency above. Installing FUSE, or building Recordly from source, does not lift this restriction.

If the AppImage already opens, launch it with no extra flags. The commands below are only for this sandbox error, and only for a trusted build from the releases page above. They do not fix unrelated launch failures.

From the directory that contains the AppImage:

```bash
chmod +x ./Recordly-linux-x64.AppImage
./Recordly-linux-x64.AppImage --no-sandbox
```

If your system also lacks FUSE, combine both flags:

```bash
./Recordly-linux-x64.AppImage --appimage-extract-and-run --no-sandbox
```

`--no-sandbox` disables Chromium's sandbox and reduces process isolation. Include it each time you start this AppImage. Electron documents running without the sandbox as a testing-only option (see the [Electron sandbox documentation](https://www.electronjs.org/docs/latest/tutorial/sandbox)), so treat this as a short-term workaround.

For a stable setup that keeps the sandbox on, use a per-application AppArmor profile that allows user namespaces for Recordly instead of turning the restriction off system-wide. Ubuntu describes this approach in its [notes on unprivileged user namespace restrictions](https://documentation.ubuntu.com/release-notes/24.04/#unprivileged-user-namespace-restrictions).

## Arch Linux / Manjaro (yay)

Install from the AUR ([recordly-bin](https://aur.archlinux.org/packages/recordly-bin)):

```bash
yay -S recordly-bin
```

PKGBUILD, desktop entry, release sync, and optional **local-from-source** packaging live in **[recordly-aur](https://github.com/firtoz/recordly-aur)** so this repository stays free of Arch release chores. For maintainer contact and how the package is updated, see that repo or the AUR package page.

---

## Build from source

### Prerequisites

**macOS:** Install Xcode Command Line Tools (`xcode-select --install`) for development. To package the app, select a full Xcode 26 or later installation with `xcode-select` so Electron Builder can compile the icon with `actool`. Xcode 26 requires macOS 15.6 or later.

**Linux (Ubuntu/Debian):**

```bash
sudo apt install build-essential cmake libx11-dev libxtst-dev libxrandr-dev libxt-dev
```

**Windows:** Visual Studio 2022 (or Build Tools) with the C++ workload and CMake.

### Steps

```bash
git clone https://github.com/webadderallorg/Recordly.git
cd Recordly
npm install
npm run dev
```

For packaged builds:

```bash
npm run build
```

Target-specific build commands are also available:

- `npm run build:mac`
- `npm run build:win`
- `npm run build:linux`

---

## macOS: "App cannot be opened"

Locally built apps may be quarantined by macOS.

Remove the quarantine flag with:

```bash
xattr -rd com.apple.quarantine /Applications/Recordly.app
```

---

# System Requirements

| Platform | Minimum version | Notes |
|---|---|---|
| **macOS** | macOS 14.0 (Sonoma) | Required for ScreenCaptureKit audio and microphone capture. |
| **Windows** | Windows 10 20H1 (Build 19041, May 2020) | Required for the native Windows Graphics Capture (WGC) helper and best cursor-hiding behavior. |
| **Linux** | Any modern distro | Recording works through Electron capture. System audio generally requires PipeWire. |

> [!IMPORTANT]
> On Windows builds older than 19041, recording can still work through fallback capture, but the real OS cursor may remain visible in recordings.

---

# Usage

## Record

1. Launch Recordly.
2. Select a screen or window.
3. Choose microphone and system-audio options.
4. Start recording.
5. Stop recording to open the editor.

## Edit

Inside the editor you can:

- add trims, zooms, speed regions, and annotations
- tune cursor behavior and preview volume
- style the frame with wallpapers, colors, gradients, blur, padding, and corners
- add or adjust webcam overlay footage
- add extra audio regions
- crop the frame and choose an aspect ratio

Save your work anytime as a `.recordly` project.

## Export

Export options include:

- **MP4** for standard video output
- **GIF** for lightweight sharing and loops

You can adjust format-specific settings such as quality, GIF frame rate, GIF looping, and output size before export.

---

# Limitations

### Cursor capture

Recordly renders a polished cursor overlay on top of the recording. Platform cursor-hiding behavior still depends on OS support.

**macOS**
- ScreenCaptureKit can exclude the real cursor cleanly.

**Windows**
- Best results require Windows 10 Build 19041+ and the native capture helper.
- Older builds fall back to Electron capture, so the real cursor may remain visible.

**Linux**
- Electron desktop capture does not currently support cursor hiding.
- If you also enable the rendered cursor overlay, exports may show both the real cursor and the styled cursor.

### System audio

System audio support varies by platform.

**Windows**
- Native WASAPI support

**Linux**
- Usually requires PipeWire

**macOS**
- Requires macOS 14.0+ and the ScreenCaptureKit-based workflow

---

# How It Works

Recordly combines a platform-specific capture layer with a renderer-driven editor and export pipeline.

**Capture**
- Electron coordinates recording and application flow
- macOS uses native ScreenCaptureKit helpers
- Windows uses a native Windows Graphics Capture (WGC) helper and native audio helpers where available

**Editing**
- Timeline regions define zooms, trims, speed changes, audio overlays, and annotations
- Cursor and webcam styling are applied in the editor state

**Rendering**
- Scene composition is handled by **PixiJS**

**Export**
- The same scene logic used in preview is rendered into exported MP4 or GIF output

**Projects**
- `.recordly` files store the source media path plus editor state so work can be reopened later

---

# Contribution

Contributions are welcome.

Areas where help is especially useful:

- Linux capture and cursor behavior
- Export performance and stability
- UI and UX refinement
- Localisation work
- Additional editor tools and workflow polish

Please keep pull requests focused, test recording/edit/export flows, and avoid unrelated refactors.

See `CONTRIBUTING.md` for guidelines.

---

# Community

Bug reports and feature requests:

https://github.com/webadderallorg/Recordly/issues

Pull requests are welcome.

---

# Hall of Supporters

[![Ko-Fi](https://img.shields.io/badge/Ko--fi-F16061?style=for-the-badge&logo=ko-fi&logoColor=white)](https://ko-fi.com/webadderall)

- Tom Egan @tomegan on X
- Robin Ebers @robinebers on X
- Tadees
- buildwithfur
- piccinato
- Tobias
- Anonymous Supporter
- Tandava Appadoo
- Digitalfastmind
- Roberto Marcelino
- Tony
- Rajan RK
- Francesco
- Erwan
- Anonymous supporter

---

# License

Recordly is licensed under the **[GNU AGPLv3](LICENSE.md)**.

Copyright (C) 2026 webadderall

Third-party copyright and license notices are provided in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

---

# Credits

## Acknowledgements

Recordly originally started as a fork of [OpenScreen](https://github.com/siddharthvaddem/openscreen). Over 80% of code has diverged since.
Many features of OpenScreen such as its zoom animations are directly ported from early versions of Recordly.

Created by  
[@webadderall](https://x.com/webadderall)

---
