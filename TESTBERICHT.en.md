[Deutsch](TESTBERICHT.md) · English

# Testing and acceptance

Run all commands from the project directory. The quick tests work without a running installation or real Codex sessions.

## Core and UI

```sh
python3 -m unittest discover -s tests
node --experimental-strip-types tests/plan.mjs
node --experimental-strip-types tests/quota.mjs
(cd ui && npm ci && npm run build)
```

- **Python** covers log formats, deduplication, devices, agent reports, models, costs, feeds and network rules, among other things. Some tests require `zstd` or the macOS utility `ditto`. Tests may be skipped if optional tools are missing.
- **Node.js** covers day boundaries, breaks, daylight saving time, reset windows, reserves and forecasts. The scripts load TypeScript directly.
- **Frontend** runs the TypeScript checks and the Vite build. Keep the output in `ui/dist/` out of version control.

## API with an isolated database

After [building the containers locally](INSTALLATION.en.md), run `sh tests/api.sh` to use the image from a running installation. Alternatively, specify an existing web image.

```sh
API_TEST_IMAGE=codex-monitor-web sh tests/api.sh
```

The script starts a temporary PostgreSQL instance with ephemeral storage and no published ports. The integration tests use a separate database to check pairing, permissions, repeated uploads, device filtering and revocation, among other things.

## Browser

Use a separate test server with test data. Some scripts in the project directory read the local `.env` and the public CA certificate. Some change settings or add devices. Use a private test environment without production configuration. Avoid saving any output that reveals real form entries.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/browser.py
.venv/bin/python tests/language_browser.py
.venv/bin/python tests/themes_browser.py
.venv/bin/python tests/custom_browser.py
```

| Area | Tests |
| --- | --- |
| Navigation and layout | `browser.py`, `layout_browser.py`, `controls_browser.py`, `interactive_browser.py` |
| Calendar and limits | `calendar_browser.py`, `quota_browser.py`, `reset_browser.py` |
| Sources and analytics | `devices_browser.py`, `activity_browser.py`, `agents_browser.py`, `models_browser.py`, `costs_browser.py`, `news_browser.py` |
| Sign-in and operations | `passkey_browser.py`, `network_browser.py`, `settings_browser.py` |
| Appearance | `language_browser.py`, `themes_browser.py`, `custom_browser.py`, `motion_browser.py` |

In local mode, check all 13 pages and the agent switches. In multi-device mode, also check the 14th page, **Devices**, and pairing. On **Live** (`#live`), verify the second position in the mobile bar, the active agent count, log filtering in both views, and pause and resume. Select an agent under **Graph** (`#topologien`), choose **Open in Live** and check that navigating back preserves the selection.

For tests that support it, set `SHOTS` to a private local output directory. Browser tests simulate viewport sizes. Acceptance testing on physical hardware remains a separate step.

## Optional archive comparison

`PYTHONPATH=. python3 tests/check_archive.py` reads local Codex archives and calculates totals for comparison. This manual check accesses personal data separately from the automated tests. Keep the results private. See the [counting rules](DATENQUELLEN.en.md#counting-rules-and-independent-verification) for details.

## Initial release results

On macOS ARM64, 69 Python tests, both Node.js checks, the frontend build and the isolated API tests passed. The latest Chromium run for that release covered 12 pages at six viewport sizes. The theme tests also checked all six presets, the editor and conflicts between two tabs. Full Linux and hardware acceptance testing remains open.

## GitHub installation

- The 81 Python tests cover archive paths, the installation lock, existing volumes, unrelated projects, invalid fingerprints and protection of manual pairings.
- On macOS, the test installed a fresh archive with restrictive permissions in a separate Compose project. It checked HTTPS, local pairing, restoration of the update dump, installation of a second version and a repeat run of that version. The configuration, CA and device credentials remained intact.
- A separate isolated test covered pairing with a one-time code, rejection of a mismatched fingerprint and updating the collector. Browser tests covered installation commands, device management and the 12 pages available at the time at six viewport sizes.
- The installation test simulated automatic registration of background services. The native Windows and Linux installation procedures have yet to be run on those operating systems.
