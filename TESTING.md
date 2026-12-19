# Release verification

Use Python 3.12 with Tk in an isolated environment. Install requirements-test.txt and run:

    python -m pip check
    python -m pytest -q -rs

For headless Linux with Xvfb installed, use the following command.

    xvfb-run -a python -m pytest -q -rs

The final expanded suite passed 31 checks on Linux with a virtual display, with no skips. Earlier checks exposed two regressions. Model construction tried to validate evaluation metrics before computing them, and the sample profile IDs sorted in lexical order differently from their numeric sequence. The initial fit now computes the benchmark before validating the complete model, and the sample uses padded IDs.

The suite covers held-out target isolation, numerical inference against Torch, cancellation, sparse cohorts, invalid CSV, similarity, diversity, profile isolation, undo, restart, version switching, damaged backups and export consistency. Desktop journeys at 1000 × 700 and 1240 × 840 use Tk controls and generated keyboard and pointer events. Dialog answers and file picker paths are simulated.

A Linux launcher check also verified a new environment and a second startup with the package index disabled. Windows, hosted CI and physical-device scaling remain unverified.
