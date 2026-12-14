# ReproPilot • local preview 0.2
Find the clicks that make a carousel wider than the screen. Open index.html for the original interactive experiment. The new reducer runs separately from the command line.

From the repository root with Python 3.12 installed, run

    python -m pip install -r requirements.txt
    python -m playwright install chromium
    python test.py
    python verify.py

The last command replays six clicks in fresh browser contexts, removes one action at a time until no individual deletion preserves the target overflow, then verifies the bundled repair. Inspect report/result.json and the three screenshots. Rerun the reduced test independently with

    python repro.py report/regression.json --check
    python repro.py report/regression.json --check --fixed

Expected exit codes are 10 for overflow, 0 for a fitting target and 2 for an incomparable state. Other errors are execution failures. For your own trusted offline fixture, copy case.json and run python repro.py yourcase.json from the project root. Use a relative HTML path, direct hash, repair query, width, visible target selector and ordered CSS click selectors. Output overwrites report. Only use synthetic data. This is a local test tool, not a sandbox.

Limitations include click-only input, a manually supplied repair and no global shortest-path guarantee. Equal text and width approximate matching states. The tool detects page overflow intersecting the target's right edge. It cannot prove the target caused the overflow. 


# PathPair • feasibility build
Open index.html in a browser. This experiment compares direct and tab-switch paths in a synthetic sales dashboard. It only runs the bundled fixture. No installation or network needed for the demo.

## Hypothesis
A carousel measured before its hidden tab becomes visible may retain stale geometry. A useful regression report should record both paths, a failing width, and proof that remeasurement restores parity. This is a proposed debugging aid for developers maintaining responsive tabs and sliders.

## Acceptance
Compare 320–480 CSS pixels inclusively in Chromium. No overflow on direct entry. Detect overflow after switching to Offers. Repeat with a fresh measurement on activation. Preserve internal scrolling. Export the observed data. Test with python -m pip install playwright then python -m playwright install chromium and python test.py.
