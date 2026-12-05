# GalleryFlow validation

Recorded 2026-12-04 on macOS with Python 3.15.2.

`python3 -m unittest discover -s tests -v`: **13 tests passed**.

Nine domain tests, including 52 single-room hand-oracle combinations, 30 randomized multi-room conservation checks at every snapshot, exact simultaneous-event order, horizon censoring, not-yet-arrived visitors, revisit routes, malformed input and determinism. Four HTTP tests cover both presets, malformed input, declared size rejection and the static surface.

The test server binds to an ephemeral loopback port and is shut down after the suite. Runtime and test dependencies are standard-library only. The frontend uses local static files and system fonts.

A separate headless Chrome check loaded the current default result at a 390 × 844 viewport: document width was exactly 390 pixels for this project, and wide tables scrolled within a 320-pixel wrapper. JavaScript syntax passed `node --check web/app.js`. This mobile containment check does not establish all browser interactions. Linux execution remains unverified. No live integrations or physical-model calibration have been tested.
