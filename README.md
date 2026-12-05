English | [繁體中文](README.zh-TW.md)

# JenAI

> A high-level robot decision agent that selects reliable ROS 2 workflows.

JenAI lets an LLM understand a task and choose a registered high-level workflow; deterministic flows then execute it through ROS 2 / Nav2, bound retries, keep evidence and decide whether the task is complete. The agent does not replace local planning, velocity/steering control or hardware safety control.

The product documentation source lives in [`website/`](website/), and the stable text entry point starts at [`docs/QUICKSTART.md`](docs/QUICKSTART.md). Owner-only links are no longer provided until a new shareable deployment of the site is finished. Most linked documents are written in Traditional Chinese.

You can start the local documentation site with:

```bash
cd website
npm ci
npm run build
npm start -- --host 127.0.0.1 --port 4173
```

Then open `http://127.0.0.1:4173/`; the QuickStart is also available directly at `http://127.0.0.1:4173/docs/quickstart`.

---

## Core capabilities

- **Natural-language task planning and execution**: `/plan` and `/run` drive the agent through multi-step tasks
- **Workflow-first decisions**: the LLM chooses a high-level capability once; normal task steps are not run as a token-by-token tool loop
- **Semantic area patrol**: automatically covers the required areas of the active Site Profile, saves a photo per visit, retries within limits, returns home and produces a typed report
- **Site asset contract**: map SHA-256, locations, routes, dock, home, patrol areas and validation evidence must all belong to one explicitly activated Site Profile
- **Visible progress without exposing private reasoning**: the TUI shows the understanding, tool execution, verification and completion stages in real time; measurements in status queries are produced deterministically by tools and the LLM may not rewrite them
- **ROS 2 integration**: topic discovery, schema parsing, echo monitoring, pub control
- **Live navigation**: `/route` and `/mission` go through Nav2 with live remaining distance; Esc cancels the goal and also sends zero velocity (rclpy bridge)
- **Bounded autonomous roaming**: `/explore` navigates randomly with low repetition among saved safe points, with limits on time, number of goals and consecutive failures; natural-language `/run` can trigger the same capability
- **Location management**: `/loc add here <name>` saves the robot's current position, building map points as you go
- **Visual understanding**: `/vision image <path>` analyzes an image; `/vision camera` grabs a camera frame and answers "what do you see"
- **Continuous perception**: `/perception start` runs a fixed-rate camera → VLM loop that outputs structured scene analysis (affordances can trigger daemon rules; observation only — any action always goes through approval)
- **Switch between cloud and local models**: `/provider` and `/model` switch between NVIDIA cloud and local Ollama on the fly, with numbered quick picks
- **Emergency stop**: TUI `/stop`, the red STOP button in the WebUI, and the MCP `stop` tool cancel navigation and send zero velocity without approval, pre-empting even while busy; a bridge-side watchdog stops the vehicle when the client disconnects; halt/cancel require an exact acknowledgement, and missing or malformed data is never reported as success
- **Human-in-the-loop approval**: sensitive operations always pause for human approval; menus show Yes/No explicitly, P2, host commands and robot control default to No, and Esc always rejects
- **TUI + WebUI**: terminal first; the WebUI has a chat console, live map and mobile approval
- **Daemon mode**: `jenai daemon` runs rule triggers (e.g. return to charge on low battery); by default it only notifies, and acts only with explicit authorization
- **MCP server**: `jenai mcp` exposes robot tools to MCP clients such as Claude Code / Desktop (read-only by default; `--allow-actions` enables navigation)
- **Three permission modes**: Shift+Tab in the TUI cycles through "approve / plan / auto" — bare natural language is routed by mode (plan mode only produces a plan without executing; auto mode only auto-approves bounded, non-host P0/P1 actions and says so, while HOST_COMMAND/P2 still ask each time); emergency stop and hard speed limits are never relaxed in any mode
- **Development copilot**: `JenAI scaffold "<description>"` generates a ROS 2 package from natural language (deterministic boilerplate + LLM-written node body + review before submission; `--build` verifies with colcon right after generation); `skills/*.toml` files define skills that extend slash commands
- **Decision core and evaluation**: `decision_core` makes single-choice decisions over a bounded action set (anything out of bounds is downgraded to refer) + `JenAI eval` E1 scenario evaluation (accuracy / unsafe rate / refer rate)
- **Traceable task loop**: every TUI run automatically saves a structured task receipt on completion (duration, tools, approvals, result and standard failure codes), queried with `/report task` / `task list`. Daemon rule triggers and action results are written to the same audit store and viewed with `/report event`
- **Daily patrol report**: `/report` gives a deterministic daily report + LLM summary (degrading honestly when offline); `/report list` shows past reports

---

## Quick start

```bash
# Development environment
uv sync
uv run pytest

# First run (enters the setup wizard automatically)
uv run JenAI

# Reconfigure (backs up config first; keeps .env and locations)
uv run JenAI onboard

# Environment health check
uv run JenAI doctor

# Start the WebUI monitoring center
uv run JenAI web
```

### Installing on a new machine (recommended: immutable release wheel)

The repository is currently public; the v2.6.0 Release publicly provides the wheel, matching constraints, a CycloneDX SBOM, `SHA256SUMS`, and Sigstore bundles for the build provenance and SBOM. Assets count as published and verifiable only when they actually appear in the Release and pass checksum/attestation verification.

Pick a release version and download that version's wheel, constraints and `SHA256SUMS` together. All three must come from **the same release**: the constraints pin the dependency resolution that passed that version's release gate, and the checksum confirms that the downloaded assets match the same manifest. Only releases whose asset list actually contains all three apply; for example, the older `v1.1.4` lacks constraints and checksums, so it cannot be assumed to have passed this supply-chain gate. Use `v2.6.0` for the current stable release.

The verified copy-paste flow below targets Linux/Ubuntu and uses the system's GNU `sha256sum`. macOS is still Experimental in the [SUPPORT_MATRIX](docs/operations/SUPPORT_MATRIX.md); you can install GNU coreutils and replace the command with `gsha256sum`, but that does not give it the same verification level as Linux. At the prompt, enter the release tag without the `v` — for `vX.Y.Z`, enter `X.Y.Z`:

```bash
read -r -p "JenAI release version (without v): " VERSION
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "invalid version"; exit 2; }
INSTALL_DIR="$HOME/Downloads/jenai-$VERSION"
mkdir -p "$INSTALL_DIR"
cd "$INSTALL_DIR"
BASE_URL="https://github.com/rennn0223/JenAI/releases/download/v${VERSION}"
curl --fail --location --remote-name \
  "$BASE_URL/jenai-${VERSION}-py3-none-any.whl"
curl --fail --location --remote-name \
  "$BASE_URL/jenai-${VERSION}-constraints.txt"
curl --fail --location --remote-name "$BASE_URL/SHA256SUMS"
grep -Fq " *jenai-${VERSION}-py3-none-any.whl" SHA256SUMS
grep -Fq " *jenai-${VERSION}-constraints.txt" SHA256SUMS
sha256sum --check --ignore-missing SHA256SUMS
uv tool install \
  --constraints "jenai-${VERSION}-constraints.txt" \
  "./jenai-${VERSION}-py3-none-any.whl"
uv tool update-shell
```

Only when the repository was **public** at the time that version was released, the release notes explicitly state that GitHub attestations were published, and the assets actually include `.sigstore.json` bundles, can you optionally run a second layer of verification after the checksum passes (requires a recent GitHub CLI with `gh attestation` support, signed in):

```bash
gh attestation verify "jenai-${VERSION}-py3-none-any.whl" \
  --repo rennn0223/JenAI
gh attestation verify "jenai-${VERSION}-constraints.txt" \
  --repo rennn0223/JenAI
```

This optional second layer is only possible for public releases; for private or older releases without attestations, you cannot run it or claim this layer has passed.

After reopening the shell, both `JenAI version` and `jenai --help` should work. The wheel creates both upper- and lower-case entry points, so no shell wrapper or symlink is needed. If you previously linked the repo's `scripts/jenai` to `~/.local/bin/jenai`, first remove the old link as described in the [next section](#repo-development-launcher-script-not-the-normal-install-method); it cannot coexist with the wheel's lower-case entry point.

These files are **not in the repo** (user settings / secrets) and must be recreated on a new machine:

| File (`~/.config/jenai/`) | How to create it |
|---|---|
| `config.toml` (provider / model) | Created by the setup wizard on the first `JenAI` run |
| `.env` (API keys) | One line by hand (see "API keys" below); loaded automatically when JenAI starts |
| `locations.toml` (locations) | Fill in from [`locations.example.toml`](locations.example.toml) |
| `site-profile.toml` (site import document) | Run `JenAI site init` to create an inactive draft, review it, then explicitly activate it; [`site-profile.example.toml`](site-profile.example.toml) is the full reference |

When installing from source, use only a reviewed **exact tag or full commit SHA**, and record the resolved commit. This path is listed as Supported in the support matrix, but it is not yet equivalent to the isolated-environment verification of the release wheel:

```bash
read -r -p "Reviewed tag (vX.Y.Z) or full commit SHA: " REF
if [[ ! "$REF" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ \
   && ! "$REF" =~ ^[0-9a-fA-F]{40}$ ]]; then
  echo "REF must be vX.Y.Z or a full 40-character commit SHA"
  exit 2
fi
git clone https://github.com/rennn0223/JenAI.git ~/JenAI
cd ~/JenAI
SOURCE_SHA="$(git rev-parse --verify "${REF}^{commit}")"
git switch --detach "$SOURCE_SHA"
test "$(git rev-parse HEAD)" = "$SOURCE_SHA"
printf "Source commit: %s\n" "$SOURCE_SHA"
uv tool install .
uv tool update-shell
```

Developers who want source changes to take effect immediately should keep the repo workflow: `uv sync` + `uv run JenAI`; use `uv sync --frozen` for CI or to replay a locked environment. Regular users do not need to clone the repo.

- **ROS 2 is optional**: on machines without ROS, `/ros*`, `/drive` and `/route` honestly report unavailable (no crash), while chat and `/plan` work as usual; ROS 2 Jazzy + Nav2 are only needed to control a real vehicle.
- Calling a model requires network access + a key (or local Ollama). A cloud provider receives the prompt/task context of that request, and vision sends the full selected image or camera frame. For sensitive sites use a local endpoint; see [SECURITY.md](SECURITY.md).

### Repo development launcher script (not the normal install method)

The launcher script [`scripts/jenai`](scripts/jenai) is a development convenience for source checkouts only. The official `JenAI` / `jenai` entry points and `uv run JenAI` also automatically source ROS 2 (default `/opt/ros/jazzy/setup.bash`) and the Isaac ROS Jazzy workspace (default `$HOME/IsaacSim-ros_workspaces/jazzy_ws/install/setup.bash`) when no usable ROS environment is active yet. Another ROS distribution that is already active and usable is not overridden by the default Jazzy environment. The script itself is not in the wheel; link it onto your PATH only if the **wheel tool is not installed**:

```bash
mkdir -p ~/.local/bin
ln -s "$PWD/scripts/jenai" ~/.local/bin/jenai
jenai            # source ROS 2 → enter the TUI
jenai doctor     # environment check
jenai web        # WebUI dashboard
# Override the workspace; set to an empty string to disable sourcing the workspace
ROS_WORKSPACE_SETUP=/path/to/ws/install/setup.bash jenai
```

This link has the same name as the `~/.local/bin/jenai` managed by `uv tool install`. Before switching to the wheel, run `ls -l ~/.local/bin/jenai` to confirm it really points to the repo's `scripts/jenai`, then remove that symlink; do not overwrite the wheel entry point with `ln -sf`. Wheel users can run `JenAI` directly; to override the auto-load paths, use `ROS_SETUP=/path/to/setup.bash` and `ROS_WORKSPACE_SETUP=/path/to/ws/install/setup.bash`. Setting `ROS_WORKSPACE_SETUP` to an empty string disables workspace auto-loading. Terminals that need `ros2`, RViz2 or HIL shell scripts directly should still source the corresponding environment explicitly, because JenAI does not modify the parent shell.

### Updating, rolling back and uninstalling

Both updating and rolling back re-verify the target version's wheel, matching constraints and `SHA256SUMS`, then replace the tool with `uv tool install --force --constraints ... <wheel>`. Do not mix files from different releases, and do not roll back from a moving `main`. The full executable procedure is in [ROLLBACK](docs/operations/ROLLBACK.md).

Before uninstalling you can safely export local data; removing the package **does not delete** `~/.config/jenai`:

```bash
JenAI data status
JenAI data export "jenai-data-$(date +%F).tar.gz"
JenAI data purge --dry-run
uv tool uninstall jenai
```

The export contents, what the default purge keeps, and the explicit full-wipe option are described in [DATA_LIFECYCLE](docs/operations/DATA_LIFECYCLE.md).

**Use `.env` for API keys (recommended)**: put provider keys in `~/.config/jenai/.env` (`chmod 600`, in the same directory as `config.toml`), and **JenAI loads it automatically at startup** — whether launched via `jenai`, `uv run JenAI` or a venv script. Variables already exported in the shell take precedence over the file. This is better than `.bashrc` because it is not limited to interactive shells. The setup field expects a variable name such as `NVIDIA_API_KEY`; if you paste the key itself by mistake, since v0.25.1 it is automatically moved into a `.env` with permissions `0600` so the secret is not left in `config.toml`:

```bash
printf 'NVIDIA_API_KEY=nvapi-…\n' > ~/.config/jenai/.env && chmod 600 ~/.config/jenai/.env
# Override the path: JENAI_ENV_FILE=/path/to/.env jenai
```

With a custom config file (e.g. `JenAI --config /lab/config.toml`), JenAI reads `/lab/.env` from the same directory by default and no longer implicitly falls back to `~/.config/jenai/.env`. For existing deployments, move `.env` next to the custom config, point `JENAI_ENV_FILE` at the old file, or export the required variables in the launch environment.

### Vehicle settings (`[vehicle]`)

The Vehicle Profile is the first configuration boundary for vehicle differences. If a new platform already provides the same high-level capability schema, usually only topics, message wrapping and speed limits need adjusting; if the interface or motion capabilities differ, a thin adapter is still needed and it must be re-accepted per [`VEHICLE_POC`](docs/validation/VEHICLE_POC.md) — physical generalization cannot be inferred from a config file:

```toml
[vehicle]
type = "ackermann"          # ackermann | diff | quadruped
domain_id = 20              # Physical vehicle deployment domain; which side is controlled is still decided by ROS_DOMAIN_ID
robot_base_frame = "base_link" # TF body frame used for the post-stop endpoint check (e.g. base_footprint)
cmd_vel_topic = "/cmd_vel"
cmd_vel_stamped = false     # publish TwistStamped when true
camera_topic = "/camera/image_raw"   # default for /vision camera and MCP camera_look
max_linear = 1.0            # m/s — runtime hard speed limit (larger values from the LLM/user are clamped).
max_angular = 2.0           # rad/s — the above are safe defaults; tune after testing your vehicle
                            # (e.g. Leatherback uses 2.0 / 0.53)
arrival_position_tolerance_m = 0.05 # max position error JenAI checks independently after Nav2 success
arrival_yaw_tolerance_rad = 0.15    # max heading error; product defaults are 0.05 / 0.15
odom_timeout_s = 1.0        # if odom is not updated within this many seconds, direct drive zeroes immediately and fails
nav_timeout_s = 240.0       # max seconds for one live Nav2 task; on timeout it cancels and sends zero velocity
nav_endpoint_retry_limit = 1        # on a near-goal stall, resend the same goal at most once under control
nav_endpoint_stall_radius_m = 0.10  # near-goal stall is detected only inside this radius
nav_endpoint_stall_timeout_s = 20.0 # max near-goal wait without a Nav2 terminal state
nav_endpoint_retry_timeout_s = 60.0 # shorter deadline for the recovery goal
```

`Nav2 SUCCEEDED` only means the robot entered Nav2's own goal-checker tolerance. JenAI waits for the vehicle to stop, requires a fresh `map → <robot_base_frame>` TF newer than the verification request, and then checks the two limits above; a stale cache, frame mismatch, missing evidence or exceeding the limits stops the task and honestly reports failure even if Nav2 reported success. 0.05 m / 0.15 rad are product limits that cannot be relaxed; a specific site may tighten them, and anything that cannot meet them must report failure or use a dedicated docking controller rather than hiding the gap with larger tolerances. Near-goal stall recovery resends only a limited number of times, after the halt has been delivered and cancellation of the old Nav2 goal confirmed. The one-command Nav2 profile also fixes `general_goal_checker.stateful=false`, so position keeps being re-checked while aligning heading, preventing Ackermann-type chassis from being reported successful after once approaching the goal and then driving away. The Isaac Sim profile additionally applies AMCL `alpha1..5=0.01` and `update_min_a/update_min_d=0.02` in a temporary copy, reducing over-noising of ideal simulated odometry and small final corrections that would not update localization; these are Nova Carter simulation values and cannot be used directly as physical vehicle calibration.

Pure Isaac Sim uses the default `deployment_mode = "simulation"`; before any physical vehicle may go live, change the top-level setting to `deployment_mode = "physical"`. In physical mode, if `[twin].domain_id` equals the current `ROS_DOMAIN_ID`, JenAI blocks navigation before acquiring the control bridge.

### Using local Ollama

Ollama provides an OpenAI-compatible endpoint. Key settings:

- `base_url` = `http://localhost:11434/v1` (**must include `/v1`**)
- model uses the plain tag (e.g. `qwen3.6:35b`, **without** an `ollama/` prefix)
- leave `api_key_env` empty (local is keyless)

Config file location: `~/.config/jenai/config.toml`.

---

## Documentation guide

| Document | Description |
|---|---|
| [docs/README.md](docs/README.md) | **Full documentation index**: grouped into getting started, ROS 2, development, validation, product and history |
| [docs/QUICKSTART.md](docs/QUICKSTART.md) | **Beginner's manual**: from install and setup to the first conversation; completion time is not yet guaranteed by a formal cold-start study |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | **Single source of truth for the current architecture**: decision boundaries, workflows, the Robot Runtime seam and dependency rules |
| [docs/TECHNICAL_GUIDE.md](docs/TECHNICAL_GUIDE.md) | **From-zero technical guide**: build, architecture, what each module does, how to extend (new developers start here) |
| [docs/ONBOARDING.md](docs/ONBOARDING.md) | **Step-by-step robot bring-up**: bare ROS 2 → mapping → localization → Nav2 → first `/route` (the nav checks in `jenai doctor` are the progress bar) |
| [docs/COMMANDS.md](docs/COMMANDS.md) | Full CLI + slash command specification |
| [docs/validation/EVIDENCE_LEDGER.md](docs/validation/EVIDENCE_LEDGER.md) | **Single evidence ledger**: official numbers and limits shared by the thesis, README and slides |
| [docs/product/QUALITY_REVIEW_2026-07-25.md](docs/product/QUALITY_REVIEW_2026-07-25.md) | **v2.4.0 quality report**: refactoring, tests, HIL and remaining risks |

---

## Tech stack

- **Language**: Python 3.12+ (dependencies managed by [uv](https://docs.astral.sh/uv/); `uv.lock` pins development/CI resolution, and tool installs follow the package version ranges)
- **TUI**: Textual; **WebUI**: stdlib `http.server` (zero extra dependencies); **CLI**: Typer
- **LLM provider**: the `openai` SDK against any OpenAI-compatible endpoint (NVIDIA NIM cloud / local Ollama)
- **Agent framework**: openai-agents SDK (multi-agent handoffs, local tracing)
- **ROS 2**: Jazzy; Nav2 (Smac Hybrid-A* + RPP, Ackermann); rclpy runs in a separate bridge subprocess (system Python)
- **MCP**: the official `mcp` SDK (FastMCP, stdio transport)

---

## Status (v2.6.0, 2026-07)

> ✅ **Safety chain**: emergency stop (TUI `/stop` / WebUI STOP button / MCP `stop` / daemon `halt`, approval-free and pre-emptive, cross-process cancel-all), bridge watchdog (stops on its own when the client disconnects), runtime hard speed limits (`[vehicle]`), numbered HITL approval cards, explicit-authorization gating for the daemon, and a safety net of natural-language routing exceptions for permission modes.
>
> ✅ **Operations**: streaming chat, multi-agent `/plan` / `/run`, FIFO command queue while busy (managed with `/queue`), the full set of ROS 2 tools, natural-language driving with `/drive`, live navigation with `/route` (the product path only uses supervised Nav2, with remaining distance + a real Esc cancel; legacy odom is only for bridge bring-up), `/mission` / `/patrol` (looping patrol + VLM photo report at each point) / `/explore` (bounded random roaming among known points) / `/dock`, on-site point creation and GPS registration with `/loc add here|gps`, `/vision image|camera`, continuous perception with `/perception`, daily patrol report with `/report`, and live cloud/local switching with `/model` / `/provider`.
>
> ✅ **Interfaces**: Claude-style TUI (animated mascot + three permission modes via Shift+Tab), multi-page WebUI (Console / Camera / Status / API, token auth + mobile approval + live map + STOP), MCP server, resident daemon, and skills defined by `skills/*.toml` files. All of them share one set of primitives (navigation dispatch, emergency stop, camera analysis and location loading each exist exactly once).
>
> ✅ **Copilot and decision core**: `JenAI scaffold` generates ROS 2 packages from natural language (`--build` closes the generate-and-verify loop); `decision_core` bounded-action decisions + `JenAI eval` E1 evaluation; the ROS Developer agent discovers topics/schemas from the live graph and uses a single `ros_drive_verified` capability that atomically combines baseline odometry, a one-time approved motion, automatic stop and post-hoc feedback, without holding an arbitrary shell.
>
> ✅ **Deterministic fast path**: explicit, purely read-only natural-language status queries (position, LaserScan, Nav2 readiness) go straight to the same logged ROS 2 tools the agent uses, without waiting for the local 35B model; mixed requests involving navigation, patrol, advice or other decision/actuation semantics still go through the full LLM, approval and execution boundaries, so no action is lost through keyword routing.
>
> ✅ **Engineering**: a complete automated test suite (runs fully in CI without ROS), a Python 3.12 / 3.13 / 3.14 CI matrix with three gates (execution-boundary coverage regression check + architecture rules + wheel smoke test), a pure-stdlib fake of the rclpy bridge protocol, approval interrupts that resume across restarts, and an honest-reporting principle on every path.
>
> ✅ **Execution boundaries and digital-twin verification** ([TWIN_SETUP.md](docs/operations/TWIN_SETUP.md)): the agent is confined to five kinds of boundary — observation, decision, capability, permission and execution verification; navigation can optionally be rehearsed in a digital twin first, producing pass / block / refer based on G1 collision / G2 timeout / G3 no-go zone / G4 endpoint deviation / G5 Nav2 failure. The digital twin is one mechanism of execution verification, not the whole agent.
>
> 🚧 **Research evidence status** (see [EVIDENCE_LEDGER](docs/validation/EVIDENCE_LEDGER.md)):
>
> - E2 is a paired descriptive re-analysis on a fixed goal set; A/B are derived from deterministic policy, and C is an older live observation.
> - E3 only verifies an isolated mock fixture with ROS_DOMAIN_ID=42.
> - B4 is a post-hoc fixed, rebuildable subset of 102 reports; it does not support an exact 20-hour exposure or zero safety incidents.
> - E1, E4 and A6 are to be interpreted within the boundaries listed in the ledger; cross-vehicle physical generalization, physical Sim-to-Real and user-efficiency comparisons are still future work.

---

## License

JenAI is licensed under the [Apache License 2.0](LICENSE).
