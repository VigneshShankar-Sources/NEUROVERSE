# NEUROVERSE | Four-mode edition

Windows 11 Pro, Python 3.12, MediaPipe 0.10.21, OpenCV and PySide6.

- Fourteen unit tests passed. These cover both palm orientations, edge-on and low-confidence rejection, circle detection, normalization, state transitions, tracking loss, web gesture, clipping, CSV and drill scoring, stable screen anchors, angle wraparound, brief detection gaps and immediate rejection, clockwise and counterclockwise twists, joint-based web detection and open-to-curl casting.
- The integration test saved and decoded a temporary AVI, wrote a snapshot, exported and replayed a CSV, toggled training and fullscreen, and checked shutdown.
- A synthetic camera transition from accepted palm to rejected back returned the exact unmodified input frame with landmarks disabled.
- Camera worker checks used 16-frame MJPEG clips from static MediaPipe images. Both hand-back clips passed the orientation gate on 0/16 frames. Pointing and victory passed on 15/16 each. The two-hand woman_hands fixture was unstable at 4/16. The filter does not force an uncertain palm to remain active when orientation is rejected.
- Simulated stationary x coordinate with 180 noisy samples at 30 Hz, NumPy generator seed 5, 3 pixel Gaussian noise. Standard deviation measured 2.78 pixels before smoothing and 1.35 after. These are simulation results.
- Checked 721 ray angles across a full turn. Every ray ended inside the viewport on the 12-pixel inset boundary. Portal and shield blend values passed through intermediate states before disappearing.
- Preview video uses scripted hand coordinates and a simulated signal. The exported clip decoded and reported 600 frames. The preview does not measure webcam performance.
- The supplied 93-frame AVI produced zero palm activations. It did not demonstrate a visible throw or rotation. Motion-preview.mp4 uses scripted coordinates and contains 540 frames at 30 fps.
- Real-world motion, partial occlusion, hand overlap and varied lighting remain unverified. Handedness can be wrong. No absolute depth, accuracy or live FPS guarantee.

## Live motion check

Guided 22-second rounds with no video saved. Before the marker change, left prompt produced two leftward and one nearly vertical launch. Right prompt produced two leftward and one rightward launch. Targets stayed fixed during active shots. Direction is relative to the launch wrist. The requested directions are prompts, not ground truth for actual hand orientation.
Dr. Strange registered 12 twists and Dr. Doom 9. Neither showed a brief disappearance followed by a return in under 550 ms during these rounds. The 95th percentile UI intervals were 63 and 47 ms respectively. This does not measure every visual artifact or latency.

After adding the yellow aiming marker the live retest produced no accepted palm or web shot. The separate test harness had a reporting timer error after both rounds completed. The timer was subsequently stopped before shutdown. Synthetic wrist tests in the application verified both markers stayed locked during hand motion. Live accuracy of the marker still needs verification.

## Two-sided web edition

The Spider-Man gesture accepts either side of the hand. The other modes retain the palm-facing constraint. The app uses wrist proximity to preserve identity when the tracker swaps left and right labels. Keep the wrist and all fingertips visible.

In the final 40-second webcam run, 19 launches matched the prior marker coordinates exactly. Relative to the launch wrist, 11 went right, five left and three nearly vertically. No anchor shifts were logged in 434 active hand updates. Nine gaps shorter than 550 ms occurred between visible web intervals. Deliberate releases and brief tracking interruptions cannot be separated from these counts. The test checked the target coordinates against the marker, not the user's intended point or whether every throw was detected. No webcam video was saved.

All 15 unit tests and the recording, replay and shutdown integration checks passed. Synthetic rejected-palm inputs were accepted for web casting and suppressed in the three other modes.

## HD edition

The HP camera returned 1280 × 720 frames for both 1920 × 1080 and 1280 × 720 requests, and 640 × 480 for the lower setting. Live verification confirmed source and composite at 1280 × 720 and camera release. No camera images were saved. Synthetic image tests verified a pixel-identical unmodified HD background, PNG round trip, HD AVI decoding, inset web anchors and all four effects in widescreen. All 15 unit tests passed.
