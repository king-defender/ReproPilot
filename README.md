# ReproPilot · Offline layout regression preview

Compare direct entry with a sequence of clicks. ReproPilot removes one click at a time while preserving a right-edge overflow, then checks the supplied repair in a fresh browser context.

| Fixture | Viewport | Expected reduced path | Expected overflow before / after repair |
| --- | --- | --- | --- |
| Shop | 375 px | Offers | 125 / 0 px |
| Planner | 390 px | Teams → Next week | 84 / 0 px |
| Delivery | 360 px | Express | 72 / 0 px |
| Reading shelf | 375 px | Saved | 75 / 0 px |

## Setup and replay

Use Python 3.12 in a fresh virtual environment. From this folder run the commands below. Installation needs internet. The supplied cases use local files. Run trusted fixtures only.

    python -m pip install -r requirements.txt
    python -m playwright install chromium
    python repro.py tabs.json

Open report/index.html. The Saved tab should keep one of four clicks. The shelf may scroll internally after the repair. The page itself should fit. Report generation replaces the previous comparison. A failed run can leave the previous report in place. Check the exit code first.

For the full local checks run the following commands.

    python test.py
    python verify.py

The first script sweeps the dashboard. The second tests all four fixtures and rejects the wrong tab even when both tabs show identical books and overflow. To inspect the planner separately, run the following commands in order. They replace files in report/. Save prior results separately.

    python repro.py planner.json
    python render_report.py
    python repro.py report/regression.json --check
    python repro.py report/regression.json --check --fixed

Open report/index.html after successful generation. The planner should retain Teams then Next week. Expected exits are 10 for overflow and 0 after repair. Exit 2 signals an invalid comparison. Other errors require investigation. If a comparison fails, the previous successful report remains in place. Check the command outcome before using it.

For the shop substitute case.json for planner.json. Neither fixture demonstrates a production defect.

## Record a journey

Recording and import accept case.json, planner.json and delivery.json. The tabs case supports direct JSON replay only. Use a desktop browser with a graphical display for manual recording. Keep exported paths, screenshots and captures private.

From the project folder run `python record.py planner.json`. In the browser click Today, Teams, Next week, Today, Next week. Choose Finish recording. Then run these commands.

    python repro.py report/recorded.json
    python render_report.py

Only trusted clicks on buttons with unique IDs are collected. No pointer coordinates, typed text, timing, page navigation or video is recorded. Use the bundled fixtures only. The template supplies viewport, target and controls. The recorder refuses to overwrite a previous recording. Move report/recorded.json before recording again.

For an automated exercise run `python record.py planner.json --demo`. This saves report/demo.json using Playwright-driven clicks. It is not a human recording. verify.py runs the automated exercise in a temporary folder.

## What counts as the same state?

New exports compare viewport width, target text and the aria-selected and aria-pressed values of elements with IDs. In the planner, Next week alone fits but leaves Teams closed. A fresh regression rejects that path with exit 2. Older exports check only the state fields they contain. Regenerate them to include button states.

Unrelated toggles may prevent a match. Other state changes can go undetected. The check measures document overflow intersecting the target's right edge. It cannot establish causality or guarantee the shortest path. The supplied repair is fixture-specific.

## Additional fixtures

Copy case.json and set the local HTML path, direct hash, repair query, width, visible target selector and ordered CSS click selectors. Run `python repro.py yourcase.json` from the project root. Use only trusted synthetic pages. The runner provides no isolation from local files.

## Original dashboard

Open index.html directly to explore the separate 320–480 px dashboard sweep. The interactive page works offline without Python. The automated sweep checks both paths at 161 widths before and after remeasurement.

## Report integrity and recovery

A successful reduction creates report/index.html automatically. The optional render_report.py command checks screenshots and JSON against the SHA-256 manifest before rebuilding the page. A legacy report without a manifest must be regenerated. Hashes detect accidental changes, but do not authenticate the author.

Each run stages files separately. The publisher locks the folder during replacement, saves the previous generated files and installs the HTML last. Recordings remain separate. Close any open report and reload after a run. Avoid simultaneous runs in one folder.

A process kill or power loss can leave .publishing or .previous in report/. Once all runs have stopped, rename the entire report folder as a backup, then rerun from the original case or the saved recording in the backup. Keep that backup until you have verified the new result.

## Import a Chrome Recorder click sequence

Open the bundled planner.html from disk with no query or hash. Set a desktop viewport of 390 × 720 CSS pixels with touch disabled. In Chrome DevTools Recorder, capture Today → Teams → Next week → Today → Next week. Export as JSON outside the repository. From the project folder run the following commands, substituting your export path.

    python import_flow.py planner.json ../flow.json
    python repro.py report/imported.json

For shop.html use case.json and width 375. The importer accepts optional desktop viewport setup at the fixture width and 720 px height, one local fixture navigation and 1–50 primary button clicks with a unique supported CSS ID per step. It rejects unsupported actions, selector chains, frames and conflicting IDs. Move report/imported.json before another import.

This extracts ordered button IDs only. Playback uses the bundled page, template width and 720 px height. It ignores timing, offsets, alternative non-ID selectors and page titles. It never visits a recorded URL. Use only synthetic recordings. The tests use constructed JSON and compare replay with automated browser clicks. A human DevTools export still needs validation.

### Delayed delivery estimate

Run `python repro.py delivery.json` to replace the current report with a
synthetic checkout example at 360 CSS pixels. The quote loads asynchronously.
With `"settle": true`, replay waits for visibility, then allows 1.5 seconds for
100 ms of unchanged sampled geometry, text, selected and pressed states and page width
while the target and its ancestors are clear of aria-busy="true".
Fixtures must mark pending updates promptly. Later changes can escape this
window. The check is for the final state only. Run `python verify.py` to
exercise a continuously resizing control that fits but must return exit 2.

### Record a delayed quote

Run `python record.py delivery.json`. Click Standard → Express → Standard → Express and finish recording. Run `python repro.py report/recorded.json`. For Chrome Recorder use delivery.html at 360 × 720 with desktop input, then run `python import_flow.py delivery.json ../flow.json` and `python repro.py report/imported.json`.

Both paths preserve click order. Replay waits for the final quote and discards the original click timing. The automated comparison uses synthetic JSON. The busy control keeps the correct price and fitting layout while leaving aria-busy true. Its regression should exit 2.

## Local preflight

Run `python preflight.py` from the project root after installing dependencies. It uses a temporary directory, runs all four cases and verifies that the reduced shelf regression exits 10 before repair and 0 after repair. A mismatched exit stops the command. This local check leaves the existing report alone. The GitHub workflow runs the same two scripts directly.

## Candidate review

This preview covers four trusted synthetic cases. A reduced path is a greedy result. Other sequences may be shorter. Matching text and tracked button or tab states cannot establish full application equivalence. If a command fails, save the previous report separately and rerun the original case before using any output.

Two checks were deferred on 16 December 2026. Before final submission, revisit both and record the evidence or disclose the remaining gaps.

- Import a genuine Chrome DevTools Recorder export from the planner at 390 × 720. Preserve the original privately, including failures. Confirm the correct week and sidebar, the two retained clicks and 84 → 0 px.
- Review paired human trials of Recorder with ReproPilot versus Playwright on the same planner task. Alternate the starting tool, separate setup from elapsed time, and retain retries and failed attempts. Automated runtimes do not establish human time savings.
