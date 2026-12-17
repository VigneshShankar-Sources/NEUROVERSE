# NEUROVERSE  •  Four-mode Windows edition

NEUROVERSE is a local Windows AR studio with hand tracking, four animated powers, mouse simulation, recording and a timed aim drill. See [Source and rebuild](#source-and-rebuild) to run from this checkout. If you have the packaged build, keep NEUROVERSE.exe and its _internal folder together.

## HD webcam

Choose 720p HD (default) or 480p before starting the camera. Stop input before switching. The header shows the actual composite dimensions. The mouse preview remains 640 × 480. Use fullscreen to see more detail. PNG snapshots and AVI recordings use the current composite resolution. Switching inputs stops recording. HD AVI files can take substantial disk space.

With 1280 × 720 input the camera image stays at native resolution. Tracking and effects use a separate 640 × 360 working image, centered in the existing 640 × 480 coordinate system. Only the effect layer is enlarged. Exported hand positions still use the original coordinate system. For HD pixel positions multiply x by two and subtract 60 from y before doubling it.

## First session

1. Move your pointer across the preview to steer the golden rings. In Automatic gesture mode the preview supplies an active signal.
2. Select Start camera and show a well-lit open palm facing the camera. Wait for the local model to load. Enable Show landmarks to inspect tracking. Stop input returns to preview. Video file accepts a local clip and mirrors it like a webcam.
3. Select Manual, leave the activation slider at zero, then hold Space to charge and release to fade. The slider sets a minimum while in Manual. Camera mode still requires a matching gesture. Simulated pulse cycles independently of the keyboard.
4. Press F to toggle fullscreen. Escape leaves fullscreen. Stop recording before entering fullscreen if you want to see the recording status.
5. Double-click the gesture instruction under the effect selector to change that effect's gesture for this session. Choose Default to restore it.

| Ability | Default camera control |
|---|---|
| Dr. Strange | Open palm for the golden spell. Twist clockwise or counterclockwise to send rings outward and reveal the portal. Move the whole palm in a broad circle in under 2.6 seconds to reveal the portal for five seconds. |
| Iron Man | Open palm charges the repulsor. Twist or pinch thumb and index to fire the blue-white beam. You can also release Space in Manual. |
| Spider-Man | Spread your fingers with either side facing the camera, then fold the middle and ring fingers. See the web casting steps below. |
| Dr. Doom | Open palm for an electrical hex shield. Twist for a vortex that follows your direction and resolves into the shield. Pinch for the smaller plasma effect. |

Spider-Man accepts either side of your hand. For the other three powers, camera and video modes check palm orientation before applying your gesture mapping. Turning the hand away clears its emitter, including in Manual and Replay. Debug landmarks can still be shown on rejected hands. Mouse preview bypasses tracking. The webcam input is mirrored once. Already mirrored video may give unreliable handedness.

Open Effects to tune size, speed, particles, bloom and palm strictness. Larger strictness values require a more front-facing palm. Save preset stores these values per ability in local application data. Optional sound is off initially. Use Always show portal to preview the environment without tracing a circle. Gesture remapping is session-only. In fullscreen return with Escape before changing settings.

## Casting with your hands

Use Automatic gesture. Keep your palm visible and rotate as if turning a dial. A quick 50–65 degree turn works better than a slow drift. The default Twist trigger is 38 degrees of accumulated motion, which decays over time. Turn the hand edge-on to shrink the effect. The back of the hand clears it. Set Beam width in the Iron Man preset.

### Spider-Man

1. Show a spread hand with either the palm or back facing the lens. Wait for the yellow guide.
2. Aim from the wrist toward the screen edge. Within 1.65 seconds of leaving the open palm, curl middle and ring fingers toward the palm together. Keep index and little finger straight and separated. The thumb is free.
3. The beam of webbing starts at the wrist. It uses the wrist-to-middle-knuckle direction at launch. Hold the gesture to stay attached. A short cast remains visible for at least 380 ms while tracking continues.
4. Open your palm to release and prepare another throw. Click to override the automatic endpoint. Gesture remapping bypasses this default sequence.

Mouse preview demonstrates the effects without the gesture gate and does not capture wrist turns. Use a camera or a hand video for wrist rotation.

## Motion and lighting

Each ability has its own preset. In Effects, raise Smoothing for quieter movement, or lower it for faster response. Tracking grace holds the previous pose through missing detections for 135 ms by default. Set this to zero if you want missing detections to clear immediately. Detected back-facing hands are rejected immediately. Gesture delay ignores short classification changes. Lower it for faster casting.

Transition sets how quickly energy ramps up or fades. Motion controls ring and arc speed. Spark reach affects particle velocity. Particle density and Glow affect bright highlights. Lower detail cuts particle count and disables the wide halo. Golden aura controls that halo on Dr. Strange. For Dr. Doom, Arc intensity changes how far the lightning reaches. Web flight controls travel time and Web elasticity controls the curvature of the strands.

The Spider-Man anchor uses the direction from the wrist to the middle knuckle when casting. It stays in the video frame rather than tracking a physical object. In mouse preview the initial aim is nearly vertical. Click for a new anchor or use Manual and Space to cast again.

Aim drill runs for 30 seconds. Center an active hand on the green target for 0.35 seconds. Rest after every four hits. Stop drill exits early.

## Local files

Snapshot saves a PNG. Record saves silent MJPEG AVI at a nominal 25 fps until stopped. Timing may vary on slower machines. Save CSV writes up to the last 18,000 updates from an in-memory buffer, including the highest activation and charge and the first hand's gesture and coordinates. Replay reads seconds and signal from an exported CSV and applies that signal to your current pose. Select Replay again to restart. No files are sent to a server.

## Troubleshooting

If the camera fails, close competing camera apps, check camera access and restart the input. Device 0 is used. The graph shows calculated charge, not biological data. Use Lower detail for fewer sparks. Reduced flashing slows lightning variation. Animated bright effects remain visible. Set brightness lower as needed. The FPS counter measures UI updates, which may reuse camera frames.

## Source and rebuild

Use 64-bit Python 3.12 and a fresh environment in a writable directory with several GB free. From this source directory run in PowerShell

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe main.py
    .\.venv\Scripts\python.exe -m unittest -v
    .\.venv\Scripts\python.exe integration.py

To package, activate the environment and run ./build.ps1 with an empty dedicated BuildRoot. PyInstaller replaces prior build output with that name. The check.py script accepts a local hand photo path and optionally live to test the default webcam.

## Blender 3.6

Open Observatory.blend for the editable scene. world.py regenerates it and portal.png in the script folder. Back up edits first. To animate a new ring with exported charge and position data, run from the source directory with Blender on PATH

    blender -b Observatory.blend -P animate.py -- Activity.csv Recorded.blend

Use a new destination name. The live renderer uses a pre-rendered background and procedural OpenCV graphics. The scene is never rendered per webcam frame.

## Scope

This software preview has no physical EMG acquisition, firmware or sensor calibration. The control signals are synthetic or gesture-derived. Tracking uses 2D heuristics and apparent hand size. No real surface detection, accurate depth, custom GLSL editing, GPU rendering or multi-user profiles are included. The drill is the first training activity. Treat the effects as experimental.
When using the default Spider-Man gesture, the yellow guide previews the screen anchor. Aim with a spread hand and curl the middle and ring fingers once the dot reaches your intended location. The app locks the last open-palm point so finger motion during the throw cannot redirect the web.



