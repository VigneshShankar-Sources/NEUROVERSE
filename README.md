# NEUROVERSE

**Cast spells, fire a repulsor and sling webs with your hands.** NEUROVERSE is a Windows desktop app that tracks up to two hands and draws animated effects over a live webcam feed. Try it with a mouse first. No external sensors or cloud account are required.

[Watch the 18-second demo](https://github.com/VigneshShankar-Sources/NEUROVERSE/raw/refs/heads/main/docs/media/demo.mp4) · [Quick start](#quick-start) · [Gesture guide](#gesture-guide) · [Test results](TEST_REPORT.md)

[![Animated preview of a golden portal, blue repulsor, web and green shield](docs/media/preview.gif)](https://github.com/VigneshShankar-Sources/NEUROVERSE/blob/main/docs/media/demo.mp4)

The accelerated preview and [full-speed MP4](docs/media/demo.mp4) use scripted hand movements in the effects renderer. The screenshots below show the app with the camera off. The demo contains bright animated light effects.

## Quick start

Use Windows 11, 64-bit Python 3.12 and Git. In PowerShell, run these commands from a folder with several GB of free space.

```powershell
git clone https://github.com/VigneshShankar-Sources/NEUROVERSE.git
cd NEUROVERSE
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Move your pointer over the preview to steer the golden rings. To try live tracking, choose **720p HD** or **480p**, select **Start camera** and hold up a well-lit open hand. Enable **Show landmarks** to see what the tracker detects.

![NEUROVERSE desktop app with the golden spell, activation graph and effect controls](docs/media/studio.png)

## Gesture guide

| Dr. Strange | Iron Man |
| --- | --- |
| ![Golden spell circle and sparks](docs/media/strange.jpg) | ![Blue repulsor with concentric targeting rings](docs/media/iron.jpg) |
| Show your palm to summon the rings. Twist your wrist like a dial or trace a broad circle within 2.6 seconds to open the portal. | Charge with an open palm. Twist your wrist or pinch your thumb and index finger to fire along the wrist direction. |
| **Spider-Man** | **Dr. Doom** |
| ![Web stretched from the emitter to a fixed anchor](docs/media/web.jpg) | ![Emerald hexagonal shield and plasma arcs](docs/media/doom.jpg) |
| Show either side of your hand. Aim the yellow marker and curl the middle and ring fingers to cast. | Hold your palm up for the shield. Twist for a vortex or pinch to concentrate the plasma. |

### Aim a web

1. Spread your fingers with your wrist and fingertips in frame. Either side of the hand works for Spider-Man. The other modes require the palm to face the camera.
2. Tilt your hand until the yellow marker reaches the desired screen edge. Click the viewport to override the endpoint.
3. Curl your middle and ring fingers together within 1.65 seconds. Keep your index and little fingers extended and separated. Your thumb can relax.
4. Hold the gesture and move your wrist. The web stretches to the last marker position. Reopen your hand to release and rearm.

The anchor stays fixed in the video frame. It does not track physical surfaces. A single webcam estimates orientation and apparent hand size, so overlapping hands or fingers outside the frame can interrupt tracking.

## Controls and recording

| Control | What it does |
| --- | --- |
| **F** / **Esc** | Toggle fullscreen or return to the controls. |
| **Manual** + **Space** | Hold to charge and release to fade. Leave the activation slider at zero for keyboard-only control. Camera input still requires the selected gesture. |
| **Effects** | Tune smoothing, tracking grace, gesture delay, glow, particles, twist sensitivity and mode-specific settings. Save a preset per ability. |
| Double-click the gesture instruction | Remap a gesture for the current session. A custom web gesture bypasses the default open-to-curl sequence. |
| **Aim drill** | Hold an active hand inside the target for 0.35 seconds. The drill runs for 30 seconds with a rest after every four hits. |
| **Snapshot** / **Record** | Save a PNG or silent MJPEG AVI at the current output size. Recording targets 25 fps. Changing input ends recording. |
| **Save CSV** / **Replay** | Export up to 18,000 recent updates. Replay uses the recorded activation signal with your current pose. |

Camera and recording start off. Frames are processed locally. The app keeps recent activation and position data in memory for CSV export. The charge graph shows software-generated values, not physical muscle measurements.

## How it works

- [vision.py](vision.py) captures mirrored video with OpenCV and runs MediaPipe hand tracking on a worker thread.
- [motion.py](motion.py), [casting.py](casting.py) and [fusion.py](fusion.py) smooth poses, recognize casts and manage charge, release and cooldown.
- [effects.py](effects.py) and [rings.py](rings.py) draw the light layers, particles and animated geometry. [main.py](main.py) displays the composite in PySide6.
- At 720p, the original 1280 × 720 camera image stays at native resolution. Tracking uses a 640 × 360 copy. Only the effects layer is enlarged. CSV coordinates use the centered 640 × 480 workspace. For HD pixels, use `(2*x, 2*(y-60))`.

## Test and package

Run from the repository root after installation.

```powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe integration.py
```

The [test report](TEST_REPORT.md) covers gesture recognition, tracking loss, web placement, capture and playback. To build a Windows folder distribution, use a dedicated output directory. PyInstaller can replace a previous build of the same name.

```powershell
.\.venv\Scripts\Activate.ps1
.\build.ps1 -BuildRoot "$PWD\build"
```

Launch `build\dist\NEUROVERSE\NEUROVERSE.exe`. Keep its `_internal` directory alongside the executable when copying it.

### Optional Blender workflow

[Observatory.blend](Observatory.blend) contains the editable portal scene. The app loads [portal.png](portal.png) at runtime. Blender is only needed for authoring. [world.py](world.py) regenerates both files, so back up edits first.

With Blender 3.6 on PATH, export a session as `Activity.csv` and use a new output filename to generate keyframes.

```powershell
blender -b Observatory.blend -P animate.py -- Activity.csv Recorded.blend
```

## Troubleshooting

- **No camera feed** — Close other camera apps, check Windows camera access, then restart the input. NEUROVERSE uses device 0.
- **Unsteady tracking** — Keep the wrist visible, use even lighting and increase smoothing gradually. Higher smoothing adds response delay.
- **Slow preview** — Try **Lower detail** or stop the camera and switch to **480p**. The FPS display measures UI updates and may include repeated camera frames.
- **Light sensitivity** — Reduce brightness and enable **Reduced flashing**. Bright motion remains visible.
