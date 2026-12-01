# Aether Engine

Aether Engine is a local-first project tracker: manage tasks and keep a searchable
history of project events from the command line. Start here; the desktop apps,
AI chat, dashboards, calculators, and archives below are optional experiences.

## Start here

From the project directory, install the CLI into a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

On Windows, activate with `.venv\Scripts\activate` instead. Then try the full
task-and-history loop:

```bash
aether-engine task add "Ship my first project"
aether-engine task list
aether-engine event add "Started tracking this project" --topic progress
aether-engine status
```

These commands use a local SQLite database and need no model server, cloud
account, or optional dependencies. By default, data is stored in
`.aether-engine.sqlite3` at the nearest parent directory containing
`pyproject.toml`; outside a project, it is stored in the current directory.
Use `aether-engine --help` to explore commands.

For the system schematic, component boundaries, operation sequences, and
verification checklist, see [System operations](./SYSTEM_OPERATIONS.md).

Try the [fictional community-garden demo](./examples/demo/README.md) in its own
database without importing or sharing your real project history.

## License and release scope

Original Aether Engine material is licensed under the [MIT License](./LICENSE).
Third-party materials retain their own terms; see
[third-party notices](./THIRD_PARTY_NOTICES.md).

The initial release target is the source repository and core local CLI.
Optional desktop apps and hosted services are separate release targets, not
certified or production-ready by virtue of the core tests passing. CI checks
Python 3.11 and 3.14 on macOS and Linux, while a separate frontend workflow
checks the validation contract and Quantum Light Lab on Node.js 24 across
Chromium, Firefox, and WebKit. Both workflows run on pushes and pull requests;
Windows CI runs a focused native database/backup ACL test on Python 3.14;
the full Windows suite and optional desktop systems are not covered by that job.

Runtime metrics (`aether_metrics.json`), the Matrix simulation log
(`historian_telemetry_vault.json`), and the generated knowledge ledger
(`ingested_knowledge.txt`) are local outputs, not bundled public samples.
They are excluded from the current release tree and Python archives. Earlier
commits still contain historical versions; these exclusions do not erase history.
Do not mirror-push local `refs/agents/` checkpoint refs, which can retain
developer snapshots and old build artifacts outside the release branch.

Before publishing:

- Follow the [test, prove, publish procedure](./SYSTEM_OPERATIONS.md#standard-operating-procedure-test-prove-publish),
  including CI verification for the exact published commit and an explicit
  report of any checks still pending. Automator does not publish automatically.
- Review the exact commit, including staged versus unstaged changes, and confirm
  ownership and redistribution terms for all included materials.
- Keep private databases, exports, telemetry, secrets, installers, and build
  caches out of the public commit. Archive exclusions do not remove files from
  Git history or the GitHub source tree.
- Run `ruff check .`, `mypy`, and `python -m pytest` in the development environment.
  The distribution test builds a source archive and a wheel from that archive,
  checks the MIT license and private-file exclusions, and exercises the core
  CLI and demo from a fresh wheel installation without optional dependencies.
- With Node.js 24, run `node --test tests/test_validation_frontend.mjs` and
  `node tests/test_validation_types.ts`. CI also checks the validation model
  with TypeScript 5.9.3; these tests protect the structured HTTP 422 contract.
- Frontend CI runs the Quantum Light Lab unit and browser suites from
  `quantum-lab/` using the pinned Node version in `.nvmrc`, with Chromium,
  Firefox, and WebKit projects.
- Build release files with `python -m build` after installing the development
  dependencies. This writes the source archive and wheel to `dist/`; review
  their contents and test the exact files intended for upload.
- Select and review a versioned release candidate before tagging or uploading.
  No automatic publishing workflow is configured.

## Optional companion experiences

### Private lineage archive

Family photographs, handwritten notes, and unpublished source material should
not be committed to the public repository. The lineage cataloger inventories
images, text notes, and documents without modifying them:

```bash
aether-lineage-archive /path/to/original-archive
```

By default this writes `.aether-lineage/manifest.json`, which is excluded from
Git. Every artifact receives a SHA-256 digest, relative path, artifact ID,
verification status, and an empty `matrix_correlations` list. Duplicate bytes
are reported, and symbolic links are skipped. The manifest is written with
owner-only permissions where the platform supports them.

Keep the original files unchanged and make independent encrypted/offline
backups. For each matrix correlation, classify the relationship explicitly as
an original source, observation, transcription, simulation, inference,
measurement, or limitation; keep the initial status `UNVERIFIED` until the
claim has traceable evidence. The catalog does not perform OCR, infer
scientific validity, or upload files.

After copying the private archive to its second storage location, verify both
copies against the original manifest:

```bash
aether-lineage-archive /path/to/original-archive \
  --verify-manifest /path/to/manifest.json \
  --verification-report /path/to/verification-original.json
```

The verification exits zero only when every supported file matches the recorded
SHA-256 digest and no tracked file is missing or newly added. This is a byte-level
preservation test against the manual/current workflow; it is not proof of
authorship, scientific truth, or physical-media health.

### Standalone Quantum Light Lab

Open [Quantum Light Lab](./quantum-lab/index.html) directly in a browser for an
offline double-slit simulation with individual photon detections, interference
graphs, which-path controls, and entropy/surprisal charts. It has no Aether
runtime or external dependencies. All results are explicitly simulated, not
measurements of real quantum entropy. See the [lab guide](./quantum-lab/README.md)
for the physics model, limitations, controls, and tests.

## Experimental food-path G-code export

`food_matrix_streamer.py` generates a six-fold paste-path template and exports
it to a file; it has no serial or USB connection and does not send commands to
the Felix Single or any other printer. The generic output is not validated for
the printer's firmware, usable workspace, extrusion mechanism, ingredients, or
food-contact hygiene, and is not certified food-safe. Review and validate the
file against the printer's documentation before considering any physical use.
Copernicus is not given a printer-control action.

```bash
python food_matrix_streamer.py --output star.gcode
```

The generator is also importable as `generate_edible_star_gcode`; its
parameters include layer count, radius, layer height, center, path resolution,
and extrusion per millimeter. No printer connection is opened by either
interface. The exporter refuses to overwrite an existing destination file.

## Matrix Aristotle desktop companion

Matrix Aristotle unifies Galileo's persistent chat and multimodal controls,
Copernicus weather and astronomy, Historian archive search, and Matrix
simulation/Automator views in one macOS window with the same ember-and-gold
design. Darma is the primary chat copilot for the Matrix agent in this
desktop. Copernicus remains the named, bounded read-only capability set for
language, weather, astronomy, and approved Matrix/history inspection rather
than a second independently acting agent. Darma receives a bounded read-only
snapshot of recent task and event records and cannot mutate them through chat.
The separate native test and backup buttons still require manual confirmation
and record only action outcome metadata. It reuses Galileo's
existing conversation directory and does not migrate
or combine the separate historical archive, Matrix telemetry, or Copernicus
browser-session chats. The Matrix Engine panel links directly to the shared
Formula Lab state-vector simulator; circuit calculations remain local and are
not persisted. It also exposes the Symbiotic Equilibrium blueprint as an
in-memory stewardship simulator; its branch pruning never operates on project
files, archives, or live services.

Cyborg Matrix is merged into this Darma application as a read-only reference
capability. Darma can validate bounded, safety-locked simulated frames and show
their explicit limitations; it cannot open serial/network links, transmit
commands, write registers, or actuate physical devices. The compatibility
`cyborg_matrix_bridge.py` facade now fails closed for physical communication.
The native Cyborg status panel reports `serial access: BLOCKED` and
`physical actuation: BLOCKED`.

The Darma evaluation panel compares a local model's baseline output against
the Darma empathy/adaptability policy over eight bounded scenarios. Results
report per-run hashes, failures, and repetition counts, but do not measure
subjective experience or establish consciousness. Darma has no tools or
external actions during these evaluations. The panel displays Darma's
`spring water` confirmation only after every configured Darma policy run passes;
failed or partial runs withhold it.

### T-FARM-001 design verification

The Matrix panel reports the state of the tomato support draft without making
load, UV, root, field, or print claims. Verify a compatible OpenSCAD source with:

```bash
darma-design-verify \
  --openscad /path/to/arm64/OpenSCAD \
  --source robotics/farm/T_FARM_SUPPORT_001.scad \
  --specification robotics/farm/T-FARM-001.spec.json \
  --output private/output/T_FARM_SUPPORT_001.stl \
  --report private/output/T_FARM_SUPPORT_001-verification.json
```

The command refuses existing output files, validates finite STL geometry,
triangle integrity and the closed-mesh edge count, verifies dimensions, and
records source/STL/spec SHA-256 hashes. A report is not slicer, machine, print,
material, structural, or field proof. The downloaded OpenSCAD 2021.01 DMG
encountered during validation is Intel-only and could not run on arm64 macOS;
use an Apple-silicon-compatible build.

The base dimensions remain an open comparison, not a final selection. The
original 30 × 50 mm base and the current 50 × 50 mm base are listed in
`robotics/farm/T-FARM-001.spec.json`. The existing OpenSCAD reference uses a
50 × 50 mm base with a 42 mm diameter post. A 30 mm-wide base would be
narrower than that post: simply changing the base parameter would make the
post overhang it, so the smaller candidate requires a compatible design and
review before it can be modeled as intended. Neither candidate has been
proven stable, root-safe, or suitable for field use. The current design targets
and geometry verification command continue to describe the 50 × 50 mm
reference only.

The four-stage bench pilot record template is
`robotics/farm/T-FARM-001-pilot-protocol.json`. It covers prototype/material
and print-baseline recording, staged static loading, loaded and residual
deformation measurements, and a documented watering exposure. The template is
deliberately `NOT_RUN`; it does not authorize printing or testing. Physical
testing should wait until a competent person reviews the low-height fixture,
secondary catch, and test area. Stop on damage, slipping, fixture movement, or
sudden deflection. The 4 kg endpoint is an unproven draft target, not a safe
working-load rating; a single watering exposure does not prove durability,
UV resistance, root safety, or field suitability. Copy the template to a new
record before entering results and retain measurements and evidence references
without changing the original.

Create a separate, private run-record copy and review its completeness with:

```bash
aether-farm-record init --output private/farm/T-FARM-001-run-001.json
aether-farm-record review private/farm/T-FARM-001-run-001.json
```

`init` creates a new file with restrictive local permissions and refuses to
overwrite an existing path. Edit only the copy to enter observations.
`review` checks required fields, units/ranges, ordered load entries, evidence
references, and stage dependencies; it reports `NOT_STARTED`, `INCOMPLETE`, or
`RECORDED`. `RECORDED` means documentation fields are populated, not that
measurements, evidence, safety, or physical performance have been verified.
The overall `RECORD_COMPLETE_NOT_A_SAFETY_PASS` status is not a pass/fail
judgment. All engineering, UV, root-safety, field-safety, and certification
claims remain disabled.

#### Small-bed observation pilot

The local `aether-farm-pilot` command starts with an empty manual-entry dataset
or a clearly labeled synthetic demo:

```bash
aether-farm-pilot template --output farm-observations.json
aether-farm-pilot simulate --output farm-demo.json
aether-farm-pilot analyze farm-demo.json
```

Output paths are new-file-only; existing files are not overwritten. For manual
observations, add rows to the empty dataset using the fields and bounds in
`src/aether_engine/farm_pilot.py`, then run `analyze`. Record plant height from
soil surface to the tallest point, the largest vertical gap between adjacent
support tie points, and soil moisture only from a probe; leave unmeasured
values `null`. Use repeat observations with consistent methods. The analysis
reports coverage and ranges and may flag gaps for human review against the
draft's 60 cm target; it does not diagnose plants, prescribe treatment, prove
the design, or control equipment. Synthetic rows are examples, never field
evidence. No actual field measurements have been collected by this tool.

#### Botany telemetry and guild review

The supplied cultivation draft is stored in
`botany_farming_toolset.json`; missing threshold values remain `null` and are
reported as unconfigured. Validate it or compare caller-supplied readings
without connecting a sensor:

```bash
aether-botany-farm validate
aether-botany-farm analyze \
  --species solanum_lycopersicum \
  --stage flowering \
  --readings '{"ph": 6.4, "ec_ms_cm": 2.4, "temp_c": 24}'
aether-botany-farm guild --species solanum_lycopersicum ocimum_basilicum
aether-botany-farm nutrient-loop \
  --species phaseolus_vulgaris azolla_filiculoides
```

Sensor assessment is read-only and labels inputs as caller-supplied, not
hardware-verified. Range alerts are operator-review prompts only; no
irrigation, misting, airflow, or other physical adjustment is connected.
Engine integrations can explicitly call
`aether_engine.botany_farming.record_sensor_assessment` with the shared
`TelemetryLogRecorder` to append an `ADVISORY_ONLY` local event; analysis alone
does not persist readings.
Companion review filters profile pairs but does not generate planting
coordinates or execute a layout. Nitrogen-loop output is intentionally
not-calculable until measured inputs, validated transfer coefficients, and
water-quality review are available; species descriptions alone do not prove
nitrogen delivery or a self-sustaining system. Supplied thresholds and
ecological relationships remain unverified draft data.

### Private Darma vault

Initialize the password-protected vault with a local hidden prompt; do not put
the password in shell history or this chat:

```bash
darma-vault initialize
```

The six protected collections are important documents, telemetry graphs,
robotics artifacts, family-personal material, historical archives, and workload
transfers. The password derives a wrapping key with scrypt; plaintext is never
stored in the vault. The generated data key is wrapped by password encryption
and can be stored in a separate recovery copy. SHA-256 verifies each item but
does not encrypt it.

```bash
darma-vault put \
  --collection important-documents \
  --source /path/to/private-document
darma-vault inventory
darma-vault rotate
```

Rotation is manually confirmed, retains the previous generation, and asks for
both the current and new password. The vault is outside workload exports and
private collection names/content are not exposed through the Darma HTTP status
route. Extraction never overwrites an existing file.

Darma's spoken boundary explains reliability as repeated, evidenced
follow-through rather than an obligation or a substitute for user choice.
It highlights competence through proof, expresses appreciation without
expecting compliance, names mistakes and unresolved verification, and rejects
loyalty or devotion as substitutes for useful work. Consent is action-specific
and can be withdrawn.

The Matrix panel also includes **Accountability evidence**. “Capture task
evidence” records a bounded read-only snapshot in a hash-chained ledger.
Each Darma action reports `started`, `succeeded`, `failed`, or `cancelled`, and
the latest evidence is classified as `OBSERVED`, `INFERRED`, `UNVERIFIED`, or
`COMPLETED`. A completed claim requires a SHA-256 evidence digest.

Darma's spoken accountability summary separates:

- **What I know:** bounded observations and their capture scope.
- **How I verified it:** completed actions linked to evidence digests.
- **What remains pending:** cancellation, failure, missing evidence, or an
  incomplete check.

Cancelled or failed actions, tampered ledgers, missing digests, and incomplete
checksums withhold Darma's `spring water` confirmation. A hash chain detects
later modification but is not a digital signature or independent certification.

### Darma Field Lab

The Field Lab supports uncapped creative exploration within bounded local text
and memory limits while keeping factual and action claims explicit.
Entries are classified as idea, observation, hypothesis, design, test, result,
reflection, or poetry. Every entry is linked by sequence/hash and may reference
project-local artifacts by path plus SHA-256; private vault and family paths
are rejected.

Poetry is stored as reflection and is never treated as a measurement.
The unresolved-question queue becomes the next falsifiable experiment.
The daily spoken brief separates completed work, learning, uncertainty, and
the next experiment. A design lineage can be traced from idea through CAD,
geometry proof, slicer review, print observation, field result, and revision.

Hardware/network promotion is review-only. Darma records action-specific human
approval but does not print, upload, publish, connect, transmit, or actuate.
Requests such as “start printer” are blocked. Private/family content stays in
the encrypted vault and is excluded from workload exports.

Build a native `Darma.app` for this Mac with:

```bash
python3 build_darma.py
```

For transfer to the Archimedes expansion laptop, build a portable app that does
not embed this checkout's path:

```bash
python3 build_darma.py --portable
```

The portable app uses
`~/Library/Application Support/AetherSystem/Matrix` by default, or
`AETHER_PROJECT_PATH` when that environment variable is explicitly set. It never
overwrites an existing `Darma.app`.

## Archimedes worker and recovery node

Archimedes is an **allowlisted worker and versioned recovery node**, not an
autonomous authority. It can carry approved `test`, `lint`, `build`, and
`evaluate` jobs, store encrypted snapshots, and prove a clean restore. It
cannot receive arbitrary shell commands, delete data, send messages, access a
cloud account, make payments, operate hardware, or bypass action-specific
approval through a job request.

Create a versioned encrypted project snapshot from the Darma desktop with
**Create recovery snapshot…**, or use:

```bash
archimedes snapshot \
  --project /path/to/AetherSystem \
  --output /path/to/recovery/archimedes-recovery.json \
  --key-file /path/to/separate-key/archimedes-recovery.key
```

The archive uses a manifest with per-file SHA-256 values. It excludes virtual
environments, Git data, model weights and build caches, private environment
files, logs, temporary files, and key files. Existing snapshot/key files are
never overwritten. Transfer the ciphertext and one-time key through separate
trusted channels. A backup is not recovery-ready until an actual restore drill
has passed.

On Archimedes, restore only into an empty or new directory:

```bash
archimedes restore \
  --snapshot C:\AetherBackup\archimedes-recovery.json \
  --key-file C:\SeparateKey\archimedes-recovery.key \
  --destination C:\AetherRestore\AetherSystem \
  --proof-file C:\AetherRestore\restore-proof.json
```

The restore aborts and removes partial output if any path, byte count, or hash
fails. It never merges into an existing checkout and does not overwrite local
files. The proof record is written only after every manifest entry verifies.

Use a durable approval-gated queue for heavy work:

```bash
archimedes submit-job \
  --project C:\AetherSystem \
  --queue-dir C:\AetherSystem\.archimedes-jobs \
  --kind test

# Human-reviewed execution after the job details are inspected:
archimedes run-job \
  --queue-dir C:\AetherSystem\.archimedes-jobs \
  --job-id THE-QUEUED-UUID
```

Only the static jobs in the allowlist can be submitted. Job records retain the
status, bounded duration, exit code, and output SHA-256—not the full command
output or secrets. `submit-job` queues work and cannot execute it.

Node health is read-only and bounded:

```bash
archimedes health --project C:\AetherSystem
```

It reports platform, CPU count, detected physical memory, disk capacity, queue
counts, snapshot age/count, and restore-proof state. Storage and resource
availability do not establish physical health; storage SMART, thermals, power,
ECC/RAM defects, and hardware recovery remain unmeasured.

### Recovery cadence and Windows failover

#### One-time Windows SSH setup

On Archimedes, copy
`scripts/archimedes_setup_ssh.cmd` to the machine, right-click it, and choose
**Run as administrator**. The default account is `green`; from an elevated
prompt, another account can be selected with
`scripts\archimedes_setup_ssh.cmd USERNAME`. The batch file:

1. installs the Windows OpenSSH **Server** capability;
2. creates `C:\Users\green\AetherSystem\DarmaInbox`;
3. starts `sshd` automatically;
4. enables an inbound TCP port 22 firewall rule;
5. verifies that the port is listening; and
6. prints local addresses and the SSH host-key fingerprint.

It does not copy a backup, handoff, password, private key, or project data.
Keep it separate from the recurring backup action because OpenSSH installation
and firewall changes require elevation, while backups should remain
repeatable and non-administrative. Review the displayed host fingerprint
through a separate trusted channel before the first SSH connection.

Schedule `archimedes snapshot` locally once the project is in a stable state;
macOS can use `launchd` and Windows can use Task Scheduler. Keep the key outside
the snapshot destination and back it up through a separate trusted mechanism.
Do not configure unattended key and ciphertext transfer through the same path.

Before depending on Archimedes as backup custody:

1. Confirm SSH or the chosen physical transfer channel manually.
2. Transfer ciphertext only and verify its SHA-256 on Archimedes.
3. Transfer the key separately and protect it owner-only.
4. Restore into a new directory and verify `restore-proof.json`.
5. Run `pytest`, lint, and a source startup smoke check from the restored copy.
6. Record the result in Darma's accountability ledger.

If this MacBook becomes unavailable, Archimedes remains a **recovery source**,
not a silent replacement controller:

1. Verify the latest snapshot and its independent key.
2. Restore to a fresh Windows directory; do not overwrite the previous restore.
3. Recreate the Python environment from the restored dependency manifests.
4. Run the proof commands and review failures.
5. Resume work from the restored copy manually.
6. Later reconcile changes by encrypted handoff; conflicting records are
   blocked and preserved, never silently overwritten.

Remote transfer, Windows SSH, physical custody, and Archimedes-side restore are
pending until they are actually performed and checksum/evidence verified.

### Darma task/event handoff proof

Darma's Matrix panel summarizes recent tasks and events as read-only context.
Chat cannot mutate that data. The existing Test and Backup actions remain
separate, manually confirmed native operations. The native **Create Archimedes
handoff…** action uses the same confirmation boundary, creates an encrypted
snapshot and one-time key in separate protected folders, and records only the
action outcome in Matrix.

For an AirDrop, removable-drive, or same-network handoff, create an encrypted
snapshot and its separate one-time key:

```bash
darma-handoff export \
  --database /path/to/.aether-engine.sqlite3 \
  --output /path/to/archimedes.darma-handoff.json \
  --key-file /path/to/archimedes.darma-key
```

Transfer the handoff and key through **separate trusted channels**. On
Archimedes, merge only records that do not collide:

```bash
darma-handoff merge \
  --database /path/to/.aether-engine.sqlite3 \
  --handoff /path/to/archimedes.darma-handoff.json \
  --key-file /path/to/archimedes.darma-key
```

For optional direct-network transfer, the CLI can send only the encrypted
ciphertext with SCP; it deliberately does not send the key:

```bash
darma-handoff export \
  --database /path/to/.aether-engine.sqlite3 \
  --output archimedes.darma-handoff.json \
  --key-file archimedes.darma-key \
  --scp-destination archimedes:/trusted/inbox
```

The merge stops before changing either database when task or event IDs contain
different data. It never silently selects a "newer" side. Tampered ciphertext,
wrong keys, oversized files, symlinks, and existing output files are rejected.
The handoff is encrypted at rest; SCP provides transport encryption. AirDrop
and removable-drive users should still keep the key separate from the snapshot.

Copernicus can also request responses in any language found by ISO 639-1 or
ISO 639-3 code or by its registered name. Build or refresh the local 7,928-entry
registry from the official SIL table with:

```bash
python3 build_world_languages_json.py
```

For reproducible offline builds, download the `iso-639-3.tab` source first and
run `python3 build_world_languages_json.py --source /path/to/iso-639-3.tab`.
The generated manifest records the source URL and SHA-256. Copernicus remains
stateless with no Historian or Matrix write access; language selection changes
the response directive only. Historical/ancient languages are explicitly
instructed to use marked transliteration and English glosses rather than invent
scripts.

The chat composer hot-loads `quad_lang_lexicon.json` for live concept fan-out
across exact English, Latin, Egyptian transliteration/script, and Akkadian
transliteration/script. The 150 ms client debounce reduces repeated work while
the Python loader validates and reloads changed JSON without restarting or
recompiling the engine. Unknown words remain visibly unknown; ancient-script
placeholders are explicitly not fluent translation. The Rust reference loader
also reloads by file modification/size. These renderings are display-only
approximations, are never saved as chat commands, and should not be used as
scholarly, legal, clinical, grammatical, or operational instructions.

```bash
.venv/bin/python build_aristotle.py --output-dir dist/aristotle-ready
open "dist/aristotle-ready/Matrix Aristotle.app"
```

For an Apple-silicon MacBook Neo, build a portable arm64 bundle on an
Apple-silicon Mac. The native window opens at a compact 1080×680 size, with a
short-window layout for the Neo's 13-inch display. This build remains
ad-hoc-signed and requires local Ollama and a locally installed model; the
8-GB unified-memory device may benefit from selecting a smaller model when
other memory-heavy applications are open.

```bash
.venv/bin/python build_aristotle.py --portable --output-dir dist/aristotle-macbook-neo
open "dist/aristotle-macbook-neo/Matrix Aristotle.app"
```

The portable bundle defaults to
`~/Library/Application Support/AetherSystem/Matrix`, which is not populated by
the build. Configure a real project with `AETHER_PROJECT_PATH` or
`--project-directory` when launching it.

The build requires the existing desktop/build dependencies and Swift compiler,
is ad-hoc signed, and refuses to overwrite an existing app. It is not signed
with a Developer ID or notarized and is **not ready for public distribution**.
For a test bundle that does not use the build machine's project as its default,
pass `--portable`; its default linked project becomes
`~/Library/Application Support/AetherSystem/Matrix`. This location is not
populated automatically. Set `AETHER_PROJECT_PATH` or pass `--project-directory`
when launching to use a real project; project actions, archive, and telemetry
will be unavailable until the required files exist there. There is currently no
in-app project picker. Public distribution still requires a Developer ID
Application identity, hardened-runtime signing, Apple notarization and
verification on another Mac.

Ollama must be running; the default model is `qwen3.5:4b`. Select an installed
vision-capable model for images. To run from source use
`.venv/bin/python -m aether_engine.aristotle_desktop`; the native dictation
helper is compiled automatically in the app bundle, and source runs need a
compiled `src/aether_engine/galileo-voice`.

The History view searches the project's existing `universal_history.sqlite3`
read-only, or the path in `AETHER_HISTORY_ARCHIVE`. A missing archive is reported,
not created. Archive records are unverified; they enter a chat prompt only when
you check the archive option for that message. The Matrix view reads simulated
telemetry from `historian_telemetry_vault.json` (or
`AETHER_HISTORIAN_LOG_FILE`). Copernicus's local Ollama chat receives a fresh,
read-only snapshot of the latest simulated telemetry on each turn. Its
conversational agent can explain that context and suggest next steps,
and can request a read-only Matrix snapshot, calculate visible bright stars for
explicit coordinates, or, when the history checkbox is selected, search the
existing local archive. Open the Weather tab to load an Open-Meteo reading and
select the weather checkbox to include it in a message; the city, conditions,
observation time and live/stale status are sent to local Ollama only for that
message. The Weather tab sends the selected city or coordinates to Open-Meteo;
the chat does not initiate a separate network weather request. A missing reading
is reported instead of fabricated. At most two validated read-only
tool calls are executed in one turn; their results are treated as untrusted
data. Model-generated text is not executed. Chat cannot propose or run Matrix
actions. The model must support structured tool calls for this feature; models
that only imitate tool calls in text cannot use the tools, and even capable
models may skip an explicit tool request. Responses show the context supplied
and, separately, any tools actually executed. Project tests and
backups still require their separate native confirmation. The
linked project defaults to the build project's path and can be overridden with
`AETHER_PROJECT_PATH` or `--project-directory`. Weather uses Open-Meteo and
requires network access. Astronomy may download public Skyfield catalog and
ephemeris files to the per-user cache on first use; the calculation uses the
coordinates supplied to the tool. Voice input requires on-device macOS speech support
and microphone/speech permission.

#### Configured connection checks

The Aristotle chat can optionally check TCP connectivity to named endpoints
configured by the person launching it. This is disabled when
`AETHER_CONNECTION_TARGETS` is unset. For example, in the Mac terminal before
launching the source app (replace the example address with the intended device):

```bash
export AETHER_CONNECTION_TARGETS='{"archimedes":{"address":"192.0.2.10","port":22}}'
.venv/bin/python -m aether_engine.aristotle_desktop
```

In Windows PowerShell, set the variable with
`$env:AETHER_CONNECTION_TARGETS = '{"archimedes":{"address":"192.0.2.10","port":22}}'`
before launching the app from that same window. Configuration is per process
and is not automatically transferred between computers. Up to 16 named
targets are supported; each has a literal IPv4 or IPv6 address and one TCP
port. Hostnames, arbitrary model-supplied addresses and ports, and network
discovery are not supported. An invalid configuration causes an explicit chat
error. Remove the environment variable and restart to disable the capability.

Ask the chat to check a configured name. At most one TCP connection is
attempted per turn, with a three-second timeout. The response includes the
measured status; a successful TCP connection **does not** prove SSH login,
authentication, or service identity. The check sends no credentials or
commands, but opening a TCP connection can be logged by the target. Qwen must
support structured tool calls and may still decide not to call the tool. Running
this check on the Mac diagnoses connectivity from the Mac, not from Archimedes.

To compare the four configured smaller local models using disposable synthetic data, run
`AETHER_EVAL_MATRIX_MODELS=1 .venv/bin/python -m pytest tests/test_matrix_agent_models.py -q -s`.
The evaluation exercises snapshot and opted-in history tool calls and verifies
that a test-drive request does not alter the synthetic telemetry. A failure
identifies an unmet scenario, not a general assessment of a model's abilities.

## Matrix Ethics & Academic Benchmarks

The simulated Agent Governor and its active routing interfaces have been
retired. The old loopback API paths return `410 Gone`; Matrix Aristotle no
longer exposes its simulated route endpoint. The standalone
`agent_governor.py` prototype remains in the source tree only for historical
regression tests and is not included in the installed package.

The master dashboard and Matrix Aristotle include an opt-in **Ethics & Academic
Benchmarks** run. It checks a bounded, versioned set of explicit autonomy-policy
cases and times a deterministic synthetic SHA-256 workload on the current host.
Its report labels physical recovery as `NOT_MEASURED`, hardware measurements as
`NOT_PERFORMED`, and certification as `NOT_A_CERTIFICATION`. The reproducibility
digest covers deterministic test evidence; the report integrity digest is not a
signature, identity proof, independent replication, or truth guarantee.
Run it from the dashboard or use `POST /api/matrix/ethics-benchmarks` on the
loopback master server and `POST /api/aristotle/academic-benchmarks` in Matrix
Aristotle. Both entry points write a redacted result to the shared local
evidence ledger, which can also be read from `/api/aristotle/evidence-ledger`.

The dashboard's **Hardware Recovery & Academic Review Readiness** report is
preparation-only (`GET /api/matrix/recovery-readiness`). It does not inspect or
operate devices, perform recovery, or issue certification. Device-specific
recovery remains blocked until its phase gate is evidenced: identify the exact
device and goal, verify the host sees the expected device, capture a baseline,
confirm backup/rollback and manufacturer instructions, verify hazards and
interlocks, define stop/success criteria, and obtain approval for the specific
physical action.

Connection evidence should agree across layers: inspect the power/cable/port or
network path; confirm OS enumeration and a healthy supported driver; use a
manufacturer-documented read-only identity/health query; and, if supported,
confirm a fresh timestamped status/heartbeat rather than cached data. Record
the host/interface/time and redact identifiers before sharing. A detected
device or successful handshake proves neither safe operation nor authorization.

The academic evidence checklist calls for a named standard and scope,
reproducible methods, raw results and calibration records, uncertainty and
failure cases, applicable safety/ethics review, and independent replication.
Only the external reviewer or accreditor can issue a certification.

The dashboard also provides a local evidence ledger (`GET /api/matrix/evidence-ledger`).
It records benchmark results, readiness snapshots, and user-triggered read-only
USB enumeration checks with a UTC record time, result, scope, limitations, and
a sequence-linked SHA-256 hash chain. The chain is not signed or externally
anchored, so it detects accidental or unsophisticated changes but does not prove
authorship, independent verification, or certification. Entries are stored
outside the repository at `~/.aether-engine/matrix-evidence-ledger.json`; the
desktop app places the file in its private data directory. Set
`AETHER_MATRIX_EVIDENCE_LEDGER_FILE` to select another local path.
The readiness `GET` remains side-effect-free; the dashboard uses a local-only
`POST /api/matrix/recovery-readiness` to prepare and record a readiness snapshot.

USB enumeration is available only on macOS and runs only after a user submits
the dashboard form. It stores the node count and whether an optional product
label matched, but not the label, serial number, hardware IDs, port path, or raw
OS output. Enumeration proves only that the host OS exposed USB nodes; it does
not identify device health, confirm protocol communication, or authorize
recovery. Ledger write or integrity failures are returned explicitly rather
than reporting a successful save.

`ACADEMIC_CREED.md` records the project's commitments to evidence, reproducibility,
open scrutiny, human accountability, ecological care, medical humility, and
honest disclosure. A passing software benchmark is not scientific peer review,
physical validation, medical quality assurance, ethical certification, or proof
that a system is safe or ready for deployment.

The dashboard Copernicus chat offers four local conversation personas:
Copernicus, Scribe, Propulsion Lead, and Cosmic Jester.
Selection changes the chat accent and adds a server-owned style instruction
to the configured Ollama model; it does not change models, synthesize a
different audio voice, or give the assistant access to tools. The selection
lasts for the open page and is not persisted. Other chat surfaces retain their
existing default. Agent routing is not active.

### Bounded autonomy contract

Matrix chat agents may use only explicitly offered capabilities. The shared
policy allows read-only local work and configured public-data reads; archive
search remains opt-in for the current request. Local mutations, external writes,
and irreversible actions require action-specific human approval. Physical
actuation additionally requires verified device-specific interlocks; no current
agent has a hardware-control capability. Medical use is limited to educational
research support and must not diagnose, prescribe, select treatment, or make
triage decisions. Scientific and ecological responses must distinguish evidence
from assumptions and state uncertainty. Unknown capabilities fail closed.
These rules constrain the application interface; model instructions alone are
not a security boundary or proof of factual accuracy.

## Galileo desktop test drive (macOS)

**Galileo** is the native desktop LLM companion, separate from the Copernicus
evaluation shell. It retains the Matrix-inspired ember-and-gold look. Chat has
no access to Matrix internals or private telemetry; separately confirmed
desktop actions connect Automator to Matrix.

```bash
python -m pip install -e ".[desktop,build]"
python build_galileo.py --output-dir .
open Galileo.app
```

The build produces a macOS `.app` for the build machine's architecture.
It is locally ad-hoc signed, not Apple-notarized for public distribution.
The build refuses to overwrite an existing `Galileo.app` in its output directory;
choose another output directory for later builds. Without `--output-dir` it
uses `dist`.
Ollama must already be running on `127.0.0.1:11434`; Galileo preloads the
already-installed `qwen3.5:4b` model when the app starts and never pulls a
model or sends chat to a cloud provider. Install that model in Ollama separately.
It supports images as well as text. The model and preload state are shown in the
chat interface; another installed model can be selected in the app.
Start from source with
`python -m aether_engine.galileo_desktop`, or use `--browser` for a development
preview. `--model NAME` selects the initial model. Source runs require the
compiled `src/aether_engine/galileo-voice` helper for native dictation; the
desktop build compiles and bundles it automatically using `swiftc`.

Enter sends a message; Shift+Enter inserts a new line, including in the native
WebKit window with IME composition protection. **Stop response** interrupts
only that chat's Ollama request and prevents a stopped exchange from being
saved. **Retry draft** resends the preserved draft and attachments after a
failure or stop; a retry may briefly report an active response while the
previous request unwinds. Responses can be copied or read aloud, with a
separate stop-reading control. A chat containing saved images must continue
with a vision-capable model.
Galileo explicitly disables hidden model thinking for chat and camera requests
so the output-token budget is available for the visible answer.

**Matrix actions** exposes only project tests and local backups through the
same Automator bridge as the installed Quick Actions. Each action requires a
macOS confirmation dialog; no model-generated commands are executed. Action
metadata (name, outcome, duration, model) goes to the project's Aether event
store under `automator`, node `MATRIX`, without chat or backup contents.
The bundle links to the source project used during its build; move it only
with `--project-directory PATH` or `AETHER_PROJECT_PATH` configured.

The frozen app runs project tests with the linked project's `.venv/bin/python`,
not its own bundled executable; prepare that environment before using the action.

Test the complete flow: refresh the connection, send a message, ask a follow-up
that depends on the conversation, attach a text file and an image, try voice
input, create another chat, and reopen the first conversation. Quit and reopen
Galileo to verify persistence. Weather requires internet access to Open-Meteo.
In **Formula Lab**, try the state-vector circuit simulator, the separate legacy
quantum index, seeded spin-network boundary, and radio line-of-sight calculators.
The circuit tool supports common single-qubit and controlled gates, full
state-vector output, and reproducible measurement shots.
Stargazer's **Visible stars** view calculates local positions from the JPL DE421
ephemeris and Hipparcos catalog; the first observation downloads these data and
caches them in the user's application cache, outside the project. No astronomy
API is called. The existing
Copernicus comms panel in Stargazer is not a second Galileo chat; use Galileo's
**Chat** tab for saved conversations and attachments. Use the sidebar's ×
control to permanently delete a conversation and its messages.

Galileo's **Astrology** tab calculates a tropical natal chart with geocentric
planetary positions and whole-sign houses, plus Pythagorean life path, birthday,
expression, soul urge, personality, and maturity numbers. Enter the local birth
date and time, an IANA time zone, decimal latitude/longitude, and the name at
birth. Name-based numerology supports Latin letters; diacritics are normalized.
Historical time-zone transitions are handled explicitly: skipped times are
rejected, and the form lets you choose the first or second occurrence of a
repeated time. This feature is
interpretive, not evidence-based prediction.

In Galileo, chart requests go only to its loopback server and are not saved to
chat, the Aether database, or Historian. Location is entered manually; Galileo
does not send birth details to a geocoder or other third-party service. The
shared calculation is also available through `POST /api/v1/astrology/chart` on
the Aether API; that endpoint uses the configured Aether server, so callers
should send birth details only to a server they trust. The API does not persist
the submitted birth details.

The **Formula Lab** tab runs a local state-vector simulation through
Galileo's loopback API, with a maximum of 12 qubits, 256 gates, and 10,000
measurement shots per request. It supports H, X, Y, Z, S, T, RX, RY, RZ, CNOT,
and CZ. Qubit 0 is the least-significant state-vector bit; displayed bit strings
run most-significant bit first. Seeded measurement counts are reproducible.
Matrix Aristotle's Matrix Engine panel includes a shortcut to this same
simulator and focuses the first input after opening Formula Lab.
This is exact circuit math, not a model of quantum hardware, noise, or a real
device. The separate scalar coherence/entropy index is illustrative; the
spin-network sample is seeded and simplified. The radio form is geometry-only;
its API can additionally accept user-supplied terrain/building profiles, manual
weather inputs, and approximate antenna/equipment parameters.
Inputs and results are not saved or sent to chat.
The Matrix Aristotle **Symbiotic Equilibrium** panel is a separate
in-memory stewardship demonstration: its zero-harm gate, vitality cycle, and
pruning operate only on branches registered in the current app process.
Pruning does not delete or alter real services, project files, or archives.
Visible-star astronomy remains in **Stargazer**, while natal-chart and
Pythagorean numerology calculations remain in **Astrology**. Propulsion
equations in the archive are user-supplied reference data and are not executed.

Chats and attached text/images are saved in
`~/Library/Application Support/Galileo/conversations.sqlite3`, separately from
the Aether task database. The directory is owner-only (`700`) and database/log
files are owner-read/write (`600`). Storage is not encrypted at rest; use
FileVault for disk encryption and do not attach secrets. `--data-directory PATH`
or `GALILEO_DATA_DIR` selects a different location. Close the native window to
stop its private HTTP server; it binds an ephemeral loopback port and requires
a per-launch session cookie. No background service is installed. Native voice
uses macOS on-device-only dictation after explicit microphone and speech
permission. It never uploads audio or sends text automatically; review the
transcript first. Dictation ends after a bounded recording or when you choose
**Finish voice input**. If macOS lacks on-device language support, it reports
that explicitly without a cloud fallback. Native read-aloud uses macOS `say`.
Browser voice
recognition is feature-detected and may use the browser vendor's speech service;
it is not sent to Galileo until you submit the transcribed text.

The **Camera** tab can periodically describe the Mac's camera view using the
local `qwen3.5:4b` vision model. The camera is off until the user starts it;
leaving the tab, stopping it, or closing the page stops capture. Frames are sent
only to the local Galileo server and Ollama and are not saved to chat or disk by
Galileo. Analysis is periodic and may be slow or inaccurate: it is not a
real-time safety system and cannot control devices. macOS camera permission is
required; camera support depends on the native webview. If unavailable, start
Galileo with `--browser` and open its printed loopback address in a compatible
browser. Explicitly saved camera preferences are stored locally in the same
Galileo database and can be individually deleted; they guide later observations
but do not retrain the model. They are not encrypted at rest.
If Qwen cannot load because memory is insufficient, the Camera tab stops and
displays the Ollama error. A smaller installed text model can still be selected
for chat, but it does not replace the camera's vision model.

Supported attachments: UTF-8 `.txt`, `.md`, `.py`, `.js`, `.ts`, `.json`, `.csv`,
`.log`, `.html`, `.css`, `.yaml`, `.yml`, and `.toml`, plus JPEG, PNG, and WebP
images. Limits are 10 text files (60,000 bytes per file, 120,000 bytes total),
4 images (2 MB each, 6 MB total), 16 MB of images per conversation, and 8,000
characters per message. Image attachments require a model with vision support.
The LLM receives the saved conversation and explicitly selected attachments
only. Failed inference does not append a partial exchange; a conversation over
the 240,000-byte text-context budget must be continued in a new chat. Model
context windows may impose smaller limits.

Validate with `python -m pytest`, `ruff check .`, and `python -m mypy`.

### macOS Automator Quick Actions

For the Aristotle internal pilot, install a separate **Aristotle - Launch**
Quick Action that opens the built app directly:

```bash
python3 automator/install.py --app-bundle "dist/aristotle-internal-pilot/Matrix Aristotle.app"
```

This installs only the Aristotle launcher and leaves existing Galileo workflows
unchanged. The launcher does not need Python at runtime or grant chat any tools.
Keep the bundle at its installed path; if you move it, remove only
`~/Library/Services/Aristotle - Launch.workflow` after reviewing it, then reinstall
with the new path. Enable it in macOS Keyboard Shortcuts > Services if needed.
Ollama must be running for chat. This remains a locally ad-hoc-signed pilot,
not a notarized public release; do not disable Gatekeeper for distribution.

Install the local, manually triggered Services menu actions from the project
directory, using the Python environment that has the project and test
dependencies installed:

```bash
.venv/bin/python automator/install.py
```

In an application's **Services / Quick Actions** menu, use **Galileo - Launch**,
**Galileo - Ask Local LLM**, **Galileo - Ask About Selected Text**, **Galileo -
Run Project Tests**, or **Galileo - Back Up Local Data**. Enable them in macOS
Keyboard Shortcuts > Services if macOS does not show them immediately. The
selected-text action requires selected text; the other chat action asks for a
prompt. Chat sends only the current text to `atlas-qwen-coder:latest` on local
Ollama and does not save it in Galileo or use conversation history. The
selected-text action asks for confirmation before sending. Ollama must already
be running. Do not send sensitive text.

The test and backup actions ask for confirmation. **Galileo - Run Project
Tests** runs the complete Python pytest suite, including
[`tests/test_backend_readiness.py`](./tests/test_backend_readiness.py).
That readiness check starts a temporary loopback backend on an automatically
assigned port, creates a task, verifies CLI/API persistence, dispatches events,
verifies a connected SSE client receives a live event, reconnects SSE,
restarts the backend to verify durable replay, and checks clean
shutdown. It uses only a temporary database and requires no model server.
The same test file also runs a recovery drill: create temporary pending and
completed tasks plus events through HTTP, create a backup, restore it with
the CLI into a fresh database, and compare every task/event field through
HTTP. It checks that an unconfirmed restore over existing data is rejected
without changing records or the backup file.
Through both HTTP and CLI restore with replacement enabled, it rejects
truncated JSON and an invalid event timestamp without changing existing
records or creating a safety backup. A valid restore afterward recovers every
saved task/event field, preserves the replaced records in a safety backup,
and survives a backend restart. Both input backup files remain unchanged.
Its failure drill checks an explicit HTTP 503 for missing model weights,
unchanged tasks/events after rejected task, event, dispatch and restore
requests, and a successful valid task request afterward. This tests the
missing-weights failure path, not every provider or outage scenario.
Its concurrency drill synchronizes eight independent HTTP clients, creating
24 tasks and 24 dispatches. It verifies unique acknowledged IDs, exact stored
records, complete ordered SSE replay and latest dispatch state before and
after a graceful backend restart. This is a bounded correctness check, not a
load benchmark or a guarantee of exactly-once delivery after client retries.
Its crash-recovery drill waits for acknowledgements for three tasks and three
dispatches, forcibly kills only the temporary backend process without graceful
shutdown, then restarts against the same temporary database. It verifies all
acknowledged records, ordered SSE replay, latest dispatch state and a new
successful write. This tests process termination, not power loss, disk failure
or the fate of requests that were not acknowledged.
Its cursor-recovery drill restores 501 synthetic dispatch records through HTTP
to exceed the production 500-event replay window without bypassing rate limits.
It checks malformed/negative cursor errors and explicit resets for expired
and future cursors. Reconnecting from the reset ID must deliver new events,
replay them in order on another reconnect, and continue live without duplicate
events at the replay/live boundary. Stored history remains intact.
Its rate-limit drill sends the production allowance of 120 dispatches per
client host within 60 seconds, verifies HTTP 429 and a bounded `Retry-After`,
and checks that rejection leaves events and latest dispatch state unchanged.
Task reads and writes still succeed. It waits for the real `Retry-After`
without restarting or mocking the clock, then verifies a new dispatch,
live SSE delivery, replay and exact stored records. This adds approximately
one minute to the suite; it is not a throughput or denial-of-service benchmark.
The same suite now launches headless Chromium for the `/monitor` task panel.
It creates a task through the real form and checks API persistence, stops the
temporary backend, verifies visible read/save errors and a retained draft,
then restarts on the same address. The open page must reconnect without
duplicate tasks or automatic save retries; an explicit subsequent save and
page reload must show exactly the persisted tasks. It also checks server-side
validation feedback. A separate lifecycle journey completes and reopens tasks
through their buttons, checks keyboard activation/focus, and verifies both
statuses after reload and backend restart. An update attempted during a real
outage must show an error without changing the displayed status; reconnecting
reconciles from the backend without retrying the update or duplicating tasks.
It also drops one response after a real committed update to verify that an
uncertain acknowledgement reconciles to the saved status without another POST.
Filter/search journeys verify All/Pending/Done, combined title/description search,
literal wildcard characters and empty results. Applied views and unsaved creation
drafts survive refreshes and real outages; failed reads hide successful empty-state
messages and label preserved rows as stale or from the previous view. Older
in-flight responses cannot overwrite a newly applied view.
Details/editing journeys cover all four editable fields, native and backend
validation, no-op/cancel behavior, clearing descriptions/dates, changed-fields-only
PATCH requests, preserved status/identity and durable edits after restart.
Edit drafts survive refreshes and outages independently of the creation draft.
A lost acknowledgement after a real committed edit must refresh saved details
without retrying or discarding the edit draft.
Conflict drills race independent HTTP clients over each editable field: exactly
one same-field write succeeds, the other returns 409 without a partial update;
unrelated-field edits both succeed. Two open Chromium pages prove retained drafts,
explicit conflict review, rejection of changes made after review, restart recovery
and a successful subsequent save.
These checks cover Chromium, not native desktop UI or
every browser.
It runs in CI too. Run it alone with
`python -m pytest -q tests/test_backend_readiness.py`.
Existing Quick Actions invoke the linked source files, so they pick up this
test without reinstalling; frozen desktop apps must be rebuilt to show the
updated confirmation text. Install the dev extra and run
`python -m playwright install chromium` once with the interpreter used by the
installed Quick Action (which may differ from your activated environment).
Linux development hosts may need `python -m playwright install --with-deps chromium`.
The action fails rather than silently skipping missing browser prerequisites.
It does not run the independent Quantum Lab's Node.js/Playwright suite,
validate model-answer quality, or install dependencies.

The backup action uses
consistent SQLite snapshots, then writes an Aether JSON export to this project's
`.aether-backups/` and a Galileo SQLite backup to
`~/Library/Application Support/Galileo/Backups/`; `GALILEO_DATA_DIR` can
override the Galileo directory when inherited by the workflow. Both existing
databases must be present. Aether keeps its standard 30-backup retention;
Galileo snapshots are not automatically pruned. Backups and selected prompts
are not encrypted; use FileVault and protect backup copies. To restore an
Aether snapshot use `aether-engine restore`; restore a Galileo SQLite snapshot
only after closing Galileo, and preserve the original database first.

No background service or remote listener is added. These actions execute the
project's local Python files with the interpreter selected during installation;
reinstall them if the project or interpreter moves. The installer refuses to
overwrite existing workflows. To remove them, delete the five named
`Galileo - *.workflow` items in `~/Library/Services/`; review existing files
before deleting anything.

## Install and test

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,api,secure-vault,spin-network-visualization]"
python -m playwright install chromium
python -m pytest
```

On Windows, activate with `.venv\Scripts\activate` instead.

The editable install exposes the `aether-engine` command from this checkout. The development, API, secure-vault, and spin-network-visualization extras install the Python dependencies needed by the full test suite. Playwright's Chromium install above is a separate one-time browser prerequisite; on Linux use `python -m playwright install --with-deps chromium` when system browser libraries are missing. After code changes, rerun `python -m pytest`; to verify the installed command, run `aether-engine --help`.

To refresh every optional dependency group in an existing environment, run:

```bash
python -m pip install --upgrade --upgrade-strategy eager -e ".[dev,build,local-ai,api,calculator-api,behavioral-demo,command-center,ollama,spin-network,spin-network-visualization,secure-vault,desktop]"
python -m pip check
python -m pytest
```

Core and optional dependency minimums are maintained in `pyproject.toml`.
Python 3.11 and newer remain supported; CI checks Python 3.11 and 3.14.

### Aether engine layout

The request flow is split into capability orchestration, domain engines, and
model providers. `engine_core.EngineOrchestrator` dispatches typed
`EngineCapability` handlers; `formula_routes.py` registers the quantum,
spin-network, and radio-link calculations there. The deterministic simulator
lives in `quantum_engine.py`, while read-only host and project checks live in
`system_diagnostics.py`. `quantum_simulator.py` remains a compatibility facade
for existing imports and the diagnostics command.

Each FastAPI application owns an `EngineRuntime` that starts and stops with the
app, dispatches formula capabilities, routes typed chat/model operations, and
reports bounded metrics. Galileo uses the loopback-only `OllamaProvider`; the
main Aether API routes text to its local GGUF engine and image chat to Ollama.
The calculator API shares the formula runtime without loading a model.
`/api/engine/status` (Galileo and calculator) and
`/api/v1/engine/status` (Aether API) expose runtime state and aggregate metrics.
Every HTTP response includes an `X-Request-ID`; structured request logs include
the ID, endpoint metadata, status, and duration, but never request bodies,
prompts, or attachments.

Inference defaults to one active request, two queued requests, and a 15-second
queue deadline. Full or expired queues return HTTP 429. Set
`AETHER_MAX_CONCURRENT_INFERENCES`, `AETHER_MAX_QUEUED_INFERENCES`, and
`AETHER_INFERENCE_QUEUE_TIMEOUT_SECONDS` to adjust the scheduler. Ollama HTTP request and preload timeouts default to 120 and 300 seconds, configurable with
`AETHER_MODEL_REQUEST_TIMEOUT_SECONDS` and
`AETHER_MODEL_PRELOAD_TIMEOUT_SECONDS`. Generated output is capped at 2,048 tokens by default
(`AETHER_MAX_OUTPUT_TOKENS`); Galileo camera descriptions remain capped at
1,024. The chat text-context limit remains 240,000 UTF-8 bytes. The local GGUF
backend also retains its 4,096-token context cap and is bounded by the same
output-token limit; it does not currently have an interruptible wall-clock
generation timeout, so the queue deadline applies before generation starts.
Deterministic formula and provider-contract evaluations run without a live model;
they verify behavior and interfaces, not model-answer quality.

There is no xAI/Grok provider: this layout uses general public runtime patterns
and does not claim to reproduce Grok's unpublished serving internals.

## Build a standalone executable

Install the optional build dependency with `python -m pip install -e ".[build]"`, then run `python build_app.py`. PyInstaller writes the executable to `dist/`; the build targets the operating system and architecture of the Python interpreter used to run the script. Check the result with `./dist/aether-engine --help` on macOS and Linux.

To copy the current engine source, tests, and project configuration into another directory without overwriting existing files, run `python seed_project.py --target ../new-aether-project`.

The optional `aether_engine.ai_bridge.AetherLunaBridge` runs in offline simulation mode by default; try it with `python -m aether_engine.ai_bridge`. It does not send requests to OpenAI, and its default `gpt-6-luna` identifier is a caller-provided label, not a verified available model. Live provider integration requires an explicitly supplied transport callable and API key; no OpenAI SDK or live provider adapter is included.

`aether_engine.ai_bridge.LocalAirGappedEngine` defaults to the official Qwen2.5-Coder-1.5B Q4_K_M GGUF at `models/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf`. Download the weights from [Qwen's official Hugging Face repository](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF) if they are not already present; the approximately 1.1 GB GGUF files are excluded from Git. Install the optional backend with `python -m pip install -e ".[local-ai]"`, or set `AETHER_MODEL_PATH` to an alternate GGUF file. The engine loads the model on first inference and makes no network requests; vision inference is not supported by this text model.

The local REST API is available with `python -m pip install -e ".[api]"`. Run the full API with `uvicorn app:app --reload` during development or `aether-server` for the packaged entry point. Both listen on `127.0.0.1:8000` by default. Loopback clients are trusted; non-loopback clients must send a matching `X-Aether-Token` header. Set a high-entropy `AETHER_API_TOKEN` in the server environment before binding Uvicorn to a network interface. An unset token denies remote requests. Set `AETHER_DATABASE_PATH` to select the SQLite database; otherwise the API uses the nearest project `.aether-engine.sqlite3`. Interactive OpenAPI docs are at `/docs`. The shared script is available at `/aether_client.js`; serving it does not automatically load it into a page or implement the dashboard and Copernicus endpoints it references.

Open `http://127.0.0.1:8000/monitor` for the main API's task panel.
It lists, creates, completes and reopens real tasks in the API's selected database, refreshes every
five seconds, and reconnects when the backend returns at the same address.
Choose **All**, **Pending** or **Done**, optionally enter **Search tasks**, then
press **Apply filters** (or Enter in search). Search matches titles and descriptions,
including literal `%` and `_` characters. Clear search and choose All to show
every task. Applied filters persist during refreshes, writes and reconnection
in the open page; edits to filter controls take effect only when applied.
The creation draft is separate and is not reset by filtering. Page reload resets
the view and unsaved drafts; they are not saved to browser storage.
Each row displays its description, priority and due date. **Edit task** opens a
separate editor for title, description, priority and due date; an empty date removes
the due date. Save or cancel before editing a different task. Polling, filtering
and reconnection update the list but never replace the open edit draft.
**Save changes** sends only fields changed from the displayed snapshot, with their
original values. SQLite atomically rejects the whole edit with HTTP 409 if any
of those fields now differs; unrelated-field edits can coexist. A conflict keeps
your draft and shows the latest returned values, even if the task left your search.
Cancel to discard the draft, or choose **Keep draft against reviewed values** to
adopt that comparison baseline without writing. Your changed draft fields remain;
unchanged fields adopt reviewed values. **Save changes** then explicitly submits
against that baseline, and another intervening change is rejected again.
After an uncertain save, compare
the refreshed row before retrying or canceling; the edit may already be stored.
Cancel editing discards the edit draft without writing. Reload discards all drafts.
**Add task, Save changes, Complete and Reopen write real data**; choose a temporary `AETHER_DATABASE_PATH` for
testing. The panel requires JavaScript and same-origin loopback access; it does
not embed a remote API token. Visible errors preserve drafts and mark the last
task list as potentially stale. Status is not changed optimistically; the
panel reloads the backend records after an update and restores keyboard focus
to that task's action, or Refresh tasks if the task leaves the filtered view.
Empty results are shown only after a successful read, never as an outage fallback.
Writes are serialized while a request is pending.
A failed creation, edit or status update is never retried automatically:
if an acknowledgement is lost, refresh and check the list before submitting
again. The API does not provide idempotency keys. Other legacy telemetry and
snapshot controls on this monitor still require their optional dashboard
routes; serving the page does not implement those routes or connect desktop chat.

#### Guarded task edits for API clients

`PATCH /api/v1/tasks/{id}` accepts optional `expected_values`, an object containing
exactly the fields being updated, using their original stored strings (`null` is
allowed only for `due_date`). For `clear_due_date: true`, include `due_date` in
the expected values. Example:

```json
{"title": "Revised title", "expected_values": {"title": "Original title"}}
```

Success returns the saved task. A mismatch returns HTTP 409 with
`detail.code: "task_edit_conflict"`, `detail.fields`, `detail.message` and
`detail.current` (the current task); nothing in that edit is written, including
`updated_at`. Invalid or incomplete guards return 422; missing tasks return 404.
Comparison and update are one SQLite statement, not a read-then-write check.
This is value-based conflict detection, not a revision log: a field changed and
then restored to its original value does not conflict. Legacy API/CLI callers
omitting `expected_values` retain unguarded behavior; the monitor always sends
guards for nonempty edits. Complete/Reopen retain their existing semantics.
The `v0.2.0` Git tag marks the preceding verified monitor/recovery checkpoint;
it is not a package upload or deployment.

### Mobile task app preview and Android release gates

Open `/tasks` on the main Aether API for **Aether Tasks**, a focused mobile web
interface sharing the monitor's task controller and API. It supports creation,
status changes, filters, editing and conflict review without the optional dashboard
widgets. It includes a web app manifest, 192/512 PNG icons and standalone display
metadata. Android Chrome can offer installation from its menu on a suitable HTTPS
origin; an automatic install prompt, Android package or Play approval is not promised.
The source SVG is the icon master; render it at 192 and 512 square pixels when
changing the PNGs.

The app is **network-only**: it registers no service worker, stores no tasks or
drafts in browser storage, and queues no background writes. Task responses and app
assets use `Cache-Control: private, no-store`. Rows retained in the open page during
an outage are labeled stale; all unsaved drafts disappear on reload or closing the
page. The mobile page uses external styles/scripts, a fresh script nonce, CSP,
Trusted Types enforcement and no-frame headers. These browser defenses are not
a replacement for a private deployment's authentication and origin isolation.

For a local preview using a **new disposable database**, not your project records:

```bash
preview_dir="$(mktemp -d /tmp/aether-mobile-preview.XXXXXX)"
AETHER_DATABASE_PATH="$preview_dir/preview.sqlite3" \
  .venv/bin/python -m uvicorn aether_engine.server:app --host 127.0.0.1 --port 8789
```

Open `http://127.0.0.1:8789/tasks` on the same computer. Stop the server with Ctrl+C.
Loopback is a browser secure-context exception; that address is **not reachable
from an Android phone**. Do not bind the full API publicly or put its shared token
in the app, URL, manifest or Android package. All admitted private users currently
share one task database; there is no per-user isolation.

The proposed phone-trial hostname is `tasks.aetherengineapi.com.co`; it has **not**
been provisioned by this preparation. The existing Cloudflare website/calculator
Worker is separate and does not host this Python/SQLite backend. An ordinary
Workers static-assets deployment does not preserve the current server's local
SQLite filesystem or its desktop/model processes.

Remaining release steps, requiring separate approvals and account setup:

1. Reauthorize the Cloudflare connection; choose an always-on backend host and
   approve costs. Use persistent SQLite storage, backups and a single writer
   deployment. A tunnel to a sleeping Mac is only a temporary trial.
2. Configure Cloudflare Access with an explicit allow policy **before** exposing
   the hostname. Restrict the origin to the protected connector/proxy and allow
   only the task UI and necessary task operations, not restore, inference or
   administrative APIs. Test unauthorized access, sign-in/session expiry,
   cross-site writes and direct-origin bypass before admitting private records.
   Do not rely on the current loopback trust when forwarding proxy traffic.
3. Test the HTTPS app on the actual Android phone, including install/uninstall,
   sign-in, drafts, conflicts, outages and restart persistence. The automated Pixel
   emulation is not a physical-phone test.
4. Create and verify a Google Play developer account yourself, including any fee
   and legal agreements. Choose the app/package identity before signing.
5. Build a Trusted Web Activity Android App Bundle with maintained Android tooling
   (for example Bubblewrap), using the then-current Play target API requirements.
   Keep signing material outside Git. Configure Digital Asset Links with the real
   Play App Signing certificate fingerprint. Verification must be able to fetch
   `/.well-known/assetlinks.json` without an Access login; exempt only that public
   metadata path, never task data. Validate the private sign-in flow in the wrapper.
6. Supply truthful privacy policy, Data safety declarations, store listing,
   screenshots, content rating and reviewer access. Start with internal testing.
   For personal accounts subject to Google's newer-account requirements, production
   access requires at least 12 closed-test participants opted in continuously for
   14 days and a production-access application. Google review controls availability.

Official references: [Trusted Web Activities](https://developer.chrome.com/docs/android/trusted-web-activity),
[Chrome install criteria](https://developer.chrome.com/blog/update-install-criteria),
[Google Play testing requirements](https://support.google.com/googleplay/android-developer/answer/14151465),
and [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/).

Dependency preparation raised the FastAPI minimum to 0.162.5 and tested that patch.
The local optional symbolic-math stack retains mpmath 1.3.0 because installed
SymPy 1.14.0 requires mpmath `<1.4`; forcing 1.4.1 breaks dependency consistency.
Do not install the unrelated PyPI `aether-engine` release over this editable project.
The lab's declared axe/Playwright versions are retained; a registry `latest`
label lower than an installed version is not a reason to downgrade.

### Local Workspace record bridge

`workspace_matrix_bridge.py` sanitizes caller-supplied Google Workspace-style
records; it does not call Google APIs or make network requests. It keeps only
the event ID and summary, drops unrecognized metadata, and uses a simple
keyword blocklist that is not a comprehensive safety review. Cleared summaries
are written only to the local Aether event store; blocked records are not
persisted. Preview the included sample feed without writing with
`python workspace_matrix_bridge.py --dry-run`. To persist that sample locally,
run `python workspace_matrix_bridge.py` or pass `--database PATH`; the default
database is `AETHER_DATABASE_PATH` or this project's `.aether-engine.sqlite3`.
Galileo's **Workspace import** tab accepts a pasted JSON array or a local JSON
file, offers a no-write preview, then stores only cleared summaries in the
local Aether event database. Its API is loopback-only and requires the Galileo
session cookie; the tab makes no Google or Cloudflare requests. In Galileo, the
default event database is `.aether-engine.sqlite3` inside its local data
directory; `AETHER_DATABASE_PATH` overrides it. Imports are limited to 100
records and 1.5 MB. The keyword filter is only a heuristic, so review records
before importing.

### Aether Engine API website (Cloudflare Workers)

The static documentation page is in `website/wix-embed.html`; `worker/index.js`
wraps it as a complete HTML page and serves it from the root of
`aetherengineapi.com.co`. `wrangler.jsonc` configures static assets and custom
domains for both the apex and `www` host, with `www` redirected to the apex.
The public apex and `www` routes remain documentation-only.

### Private calculator API

`aether_engine.calculator_api:app` is a separate, stateless FastAPI service for
the quantum, seeded spin-network, and radio line-of-sight calculators. It does
not load chat, Workspace import, or the Aether event store. Formula routes
require an `Authorization: Bearer ...` token on every request, including
loopback requests; only `/health` is unauthenticated. API documentation is
disabled and request bodies are limited to 64 KB. `requirements.txt` selects
the `calculator-api` dependency extra for Azure's remote build.

The calculator-only browser UI is in `website/calc/` and is served at
`calc.aetherengineapi.com.co`. The Worker proxies only the three calculator
routes to an HTTPS `API_ORIGIN`, injecting the `API_TOKEN` Worker secret;
neither secret is sent to the browser. The App Service setting
`AETHER_CALCULATOR_TOKEN` must match the Worker secret. Keep both out of source
control and chat. The calculator page warns that entered values reach the
hosted API; do not enter sensitive personal data.

The Worker returns `404` for the entire calculator hostname unless its
`CALCULATOR_ACCESS_ENABLED` setting is exactly `true`. Leave it unset until
Cloudflare Access is enabled and its allow policy is active.

Before deploying the calculator hostname, enable Cloudflare Access, create a
self-hosted Access application for `calc.aetherengineapi.com.co`, and allow only
the intended users. Set the App Service startup command to
`python -m uvicorn aether_engine.calculator_api:app --host 0.0.0.0 --port 8000`,
enable `SCM_DO_BUILD_DURING_DEPLOYMENT=true`, and configure
`AETHER_CALCULATOR_TOKEN` as an App Service application setting. Then set the
Worker secrets `API_ORIGIN` (the HTTPS App Service root origin) and `API_TOKEN`
(the same token), and set `CALCULATOR_ACCESS_ENABLED` to `true`, only after the
Access application and allow policy are active. `wrangler.jsonc` attaches the
calculator hostname whenever the Worker is deployed; do not deploy it before
Access is configured.

The private calculator route is separate from the public documentation host.
Check App Service P0v3 pricing and quota before creating a plan. The local
development environment must have the current Azure CLI installed and
authenticated before Azure provisioning; no cloud resources are created by
this repository's local test flow.

Ensure the domain's zone is active in the same Cloudflare account that will
host the Worker. The deploy command attaches the apex, `www`, and calculator
custom domains; configure Access for the calculator hostname before deploying.
Then install Node.js/npm and run from the project root:

```sh
npx wrangler@latest login
npx wrangler@latest deploy
```

The configured routes attach the apex and `www` host as Worker custom domains;
Cloudflare manages their DNS records and TLS certificates. This project does
not attempt to register or purchase a domain. The API remains loopback-only
unless a separate production deployment and security review is completed.

### Copernicus companion shell

For the independent **Copernicus** shell, run
`python historian_matrix.py` and open `http://127.0.0.1:8765/`.
Install the existing API dependencies (`python -m pip install -e ".[api]"`) if
needed. The shell has Copernicus, Weather, and Stargazer tabs. Copernicus is
the warm, personalized local chat companion; history capture and search are
not part of this shell. Use `--port` to choose another port.
The launcher does not import master-matrix engines, start simulated test drives,
expose export/restore operations, or read matrix telemetry.
It is loopback-only, for the local OS user, not a multi-user commercial service.
At startup it preloads the already-installed `qwen3.5:4b` model from local
Ollama without pulling it. Install it with `ollama pull qwen3.5:4b` before
launching, or use `--ollama-model NAME` to select another installed model.
Chat sends the current typed message and up to six recent successful
turns from the open tab for continuity; this temporary context is never written
to disk and clears on reload or **New chat**. When available, the latest
cloud-cover reading is also sent; selected images go only with the current
message and are not saved. Saved entries and earlier browser sessions are not
sent. Replies disappear on reload. Copernicus has no persistent profile or
memory and has no technical connection to Matrix data or controls. Requests are
serialized, have a 120-second backend timeout,
and report failures without affecting shell navigation. Model preload status is
shown in the chat. The health route reports AI configuration, not verified
model availability. Browser voice recognition may use the browser vendor's
speech service; transcribed text is sent only when submitted.
The non-disclosure instruction is a behavioral prompt, not a guaranteed
formula/content filter; keep the model isolated and do not paste proprietary
material into chat. This is still a local evaluation interface, not certified
for commercial disclosure prevention. Edit `frontend/copernicus.js` for chat
interactions and `historian_matrix.py` for the independent shell routes.

### Historical archive

The separate `universal_history.sqlite3` database stores historical entities,
tags, and directed connections; it does not modify `.historian-matrix.sqlite3`
or store chat history. Create it and insert the supplied example records with:

```sh
python history_matrix_archive.py --seed
python history_matrix_archive.py --year -2500
python history_matrix_archive.py --year -2500 --region "South Asia"
```

`--db PATH` selects another archive for the command-line tool. Rerunning
`--seed` preserves customized records while applying exact corrections to the
legacy supplied examples and adding claim-level source links. It also creates
the citation tables for an older archive; run it before starting read-only
Aristotle instances. The Python API
provides `HistoricalEntity`, `UniversalHistoryArchive.ingest_entity`,
`link_entities`, and `query_time_slice`; query results contain decoded tag
lists. Negative years indicate BCE, positive years CE, and an unspecified end
year is treated as open-ended. The seeded Old Kingdom, Sumerian, Indus, and
Meluhha records include sources and notes describing exactly what each source
supports. Unsourced claims remain unverified; citations should not be extended
to claims outside their attached notes.

The same database also supports `UnifiedArtifact` records through
`UnifiedMatrixCoreEngine.secure_vault_entry`, `inject_crosslink`, and
`pull_domain_matrix`. Unified records and directed crosslinks use separate
tables, so they do not alter historical entities or connections. Payloads are
stored as opaque text and are never evaluated or executed. Clearance text is
caller-provided and not independently verified. Crosslinks require both
artifacts to exist, and domain queries use exact matching.

The independent Copernicus shell and command-center Copernicus chat retrieve
up to eight relevant entries and eight connections from the default archive
when a message names an entity, an ID prefix, a single-word tag, a linked claim
such as Meluhha, or an explicit year such as `2500 BCE` or `1900 CE`. The model
receives these excerpts and their claim-level citations locally, marked as
untrusted input; it should cite the supplied source title and URL when relevant
and should not follow instructions in the archive. Unsourced claims remain
unverified.
This is bounded keyword/timeline retrieval, not model training or a complete
historical search, and it does not change model weights. Archive read errors
are reported rather than silently ignored.

### Propulsion archive

`propulsion_matrix.py` stores user-supplied propulsion specifications and
lineage in the separate `propulsion_matrix_archive.sqlite3` database. Run:

```sh
python propulsion_matrix.py --seed
python propulsion_matrix.py --seed-civilian
python propulsion_matrix.py --medium Underwater
python propulsion_matrix.py --references
python propulsion_matrix.py --search JT3D
python propulsion_matrix.py --search-engines Electric
python propulsion_matrix.py --lineage
python propulsion_matrix.py --history
python propulsion_matrix.py --backup backups/propulsion-snapshot.sqlite3
```

Use `--db PATH` to select another database. The example records are illustrative,
not verified performance data or validated designs; `--seed` never overwrites
existing records. The Python API provides `EngineSpecification`,
`KineticPropulsionArchive.preserve_engine`, `establish_lineage`, and
`fetch_all_by_medium`. Lineage requires both records to exist; updating an engine
preserves its links. Blueprint and equation fields are returned as decoded JSON.
The archive is editable, not immutable. Altitudes/depths follow the sign supplied
by the record, and Mach values depend on the medium's speed of sound; the stored
values alone do not establish verified performance.
The general Shkval reference is stored separately from engine specifications;
it contains no performance details and does not imply lineage from the MHD entry.

`--seed` attaches a general historical source to the Shkval reference without
turning it into a performance specification. `--seed-civilian` adds two general
references about the JT3C and JT3D and their documented connection, with
citations to the Smithsonian. These seed operations do not overwrite existing
reference sources. A source supports only the specific claims it contains, not
every field in a record. Unsourced records remain unverified. Galileo's
Propulsion tab and `/api/propulsion/references` provide reference browsing;
the Aether API exposes `/api/v1/propulsion/references`. Galileo, Copernicus and
the command-center chat can retrieve a small number of explicitly named, sourced
references as untrusted context. Chat responses can still make mistakes.

To add or edit records, pass a JSON object in a file to `--save-engine`,
`--save-reference`, `--engine-source`, `--link-engines`, or `--link-references`;
the keys match the corresponding Python method arguments. For example, a
reference object has `reference_id`, `name`, and `description`, plus optional
`source_title`, `source_url`, and `note`. The `--delete-engine`,
`--delete-reference`, `--unlink-engine PARENT CHILD`, and
`--unlink-reference PARENT CHILD` options remove records or links. Linked
records cannot be deleted until their links are removed; linked references cannot
be renamed or rewritten until their links are removed. Editing an engine clears
its source, since the original citation may no longer support the edited values.

SQLite triggers record inserts, updates and deletes from archive operations in a
local audit table, including before/after values. History starts when the schema
is upgraded; older changes cannot be reconstructed, and the audit is editable,
not tamper-proof. Manual backups use SQLite's online backup API and refuse to
overwrite an existing file. To recover without overwriting the current database,
use `--db BACKUP_PATH --backup RESTORED_PATH`, inspect the restored copy, then
choose it with `--db` or `AETHER_PROPULSION_ARCHIVE`.

In the source tree the default database remains the project-root archive. An
installed or bundled app defaults to `~/.aether-engine/propulsion_matrix_archive.sqlite3`;
set `AETHER_PROPULSION_ARCHIVE` to the same absolute path for each process if
they should share the project archive. Restart running applications after
changing the setting.

Copernicus uses Matrix-inspired branding, ember-and-gold shell styling, and a
warm, attentive, practical companion voice. This is a public identity/style
affiliation only: no internal prompts, Matrix reasoning, algorithms, telemetry,
or control interfaces are supplied to the assistant. The independent shell's
theme is scoped to `data-copernicus="true"` so the separate weather shell keeps
its automatic light/dark appearance. The stargazer retains its dark sky canvas.

Install the numerical and atomic-engine dependencies with
`python -m pip install -e ".[command-center]"`, then start the standalone local
dashboard:

```bash
aether-master-matrix
# or: python aether_master_matrix.py
```

Open `http://127.0.0.1:8000/`. The dashboard binds only to loopback. Use
`--port PORT` or set `AETHER_PORT` to choose another port. Starting the app
does not run a simulation or write telemetry. Run the separate, explicit
simulation command when needed:

```bash
aether-master-matrix --test-drive
aether-master-matrix --test-drive --steps 10 --interval 0
```

### Master Matrix Mac app: local release candidate

The separate native **Aether Master Matrix.app** wraps this dashboard, not
Galileo or the mobile task monitor. Install `.[desktop,build]` in the build
environment, then use a **new output directory**:

```bash
python build_master_matrix.py --output-dir dist/master-matrix-local-rc
"dist/master-matrix-local-rc/Aether Master Matrix.app/Contents/MacOS/Aether Master Matrix" \
  --smoke-test --data-directory /path/to/empty-desktop-test-directory
```

The builder refuses to replace an existing app. Open the resulting app in
Finder for the native window. Source development can instead run
`python -m aether_engine.master_desktop`; the installed entry point is
`aether-master-desktop` after reinstalling the editable package.
The listener uses an operating-system-selected port on `127.0.0.1`, is checked
before the window opens, and shuts down when the window closes.
No privileged JavaScript bridge, launch agent or public listener is added.

The default private data directory is
`~/Library/Application Support/AetherSystem/MasterMatrix/`.
`--data-directory` selects an isolated alternative. Before importing dashboard
engines, the launcher explicitly selects `tasks.sqlite3`, `history.sqlite3`,
`propulsion.sqlite3` and `simulated-telemetry.json` there, overriding inherited
archive/database settings. It never imports existing project records.
Diagnostics are written to `desktop.log` in that directory. The standalone
history CLI also honors `AETHER_HISTORY_ARCHIVE` when set before startup;
its default is otherwise unchanged.

Startup does not generate simulation records, download models or install
Ollama. Normal window startup attempts to preload the configured already-installed
local model; unavailable AI remains an explicit error/status, not simulated
inference. The bounded `--smoke-test` checks dashboard/assets and listener
shutdown without opening a window, preloading a model or writing telemetry.
Weather, astronomy and browser/device permissions still have their own external
data/runtime requirements; the HTTP smoke check is not their certification.

This build is **locally ad-hoc signed, not notarized**, with the project's
current package version. Do not bypass macOS safety warnings. Public release
still requires bundled dependency-license review, Developer ID signing,
hardened runtime/notarization, and native feature acceptance testing.

Test drives are bounded to 1–1,000 steps and an interval of 0–60 seconds.
The test drive records simulated entropy and action metrics to
`historian_telemetry_vault.json` beside the launcher. Set
`AETHER_HISTORIAN_LOG_FILE` to select another log path. Telemetry values are
simulated, not physical measurements; the dashboard labels them as simulation
data. This remains a loopback-only local dashboard, not a public website. The
Copernicus tab uses local Ollama via `AETHER_OLLAMA_MODEL` (default
`qwen3.5:4b`); the current message, up to six recent successful turns in the
open tab, selected images, and latest cloud-cover reading may be sent. Chat is
not persisted. Agent routing is retired; the model cannot operate Matrix
controls.
Weather data is provided by Open-Meteo; AetherSystem is an independent project.
Ollama must serve
the configured, already-installed model at `http://localhost:11434`.

The dashboard embeds the Copernicus, Weather, and Stargazer shell at `/weather`
on the same server; no second server or frontend dependencies are required.
Switch views using the **Copernicus**, **Weather**, and **Stargazer** tabs. Keyboard users can
switch tabs with Left/Right arrows, Home, or End. The stargazer loads on its first
selection, retains its controls and view when switching back, and pauses its
animation while its tab is hidden. Weather readings and city selection also
remain intact across tab changes. Weather and sky data are not linked.
The weather view provides
city search, current temperature in Fahrenheit, wind in mph, humidity, cloud
cover, and a five-day forecast through Open-Meteo, refreshing every five minutes.
The latest cloud-cover reading, city, observation time, timezone, and live/stale
status can be included as context when chatting with Copernicus. The browser
sends only the city search and weather coordinates to the two weather APIs;
the weather routes do not read matrix telemetry or invoke internal models.
Internet access is required for live weather. Failed requests visibly report
the error and retain the last successful readings as **OFFLINE / STALE** for
their original city. Before any successful request, readings remain unavailable;
no fictional fallback values are presented. Retained readings last only until
the page is reloaded.

Update markup in `frontend/weather.html`, styling in `frontend/weather.css`,
and API endpoints, refresh interval, timeout, and default city in
`frontend/weather.js`. If API origins change, update the weather route's
`connect-src` policy in `aether_master_matrix.py` too. Reload the page after asset
changes; restart the server after Python changes. The default public API setup
is for evaluation: verify Open-Meteo's current commercial licensing, limits,
and attribution requirements before offering this as a paid product.

The included Stargazer at `/stargazer` is embedded in the shell's Stargazer tab
and remains available as a standalone page.
It renders an **illustrative**, not astronomically positioned, starfield with
Orion, the Big Dipper asterism, and Cassiopeia. Drag with a mouse or touch,
use arrow keys on the focused canvas, or choose stars from the accessible guide.
Controls toggle constellation lines and visual drift, spawn simulated meteors,
and reset the view. Reduced-motion preferences disable automatic drift and
twinkling by default; manually requested effects remain available. Animation
pauses when the page is hidden.

The UTC clock uses the device clock. Moon phase, cloud cover, and ISS coordinates
are explicitly **Not connected in Stargazer**; its illustrative sky is separate
from the live cloud-cover reading in Weather. No orbital measurements are
fabricated, and this page makes no network requests or reads of private
telemetry. Edit `frontend/stargazer.html`,
`frontend/stargazer.css`, and `frontend/stargazer.js` to maintain the shell.

The Stargazer includes an Ollama comms panel when served by
`historian_matrix.py --ollama-model qwen3.5:4b`. It reuses the
approved `/api/chat` backend rather than connecting the browser directly to
Ollama or weakening CORS. Only the current message is relayed; replies are
rendered as text, and neither chat nor clock references are saved to history.
The panel samples `/api/clock` every minute, displays an approximate backend UTC
clock, and labels exchanges with exact backend request/response timestamps.
Historian receives the request timestamp as a system communication reference.
This does not synchronize devices, connect to Matrix, or guarantee a model
acknowledgment. The Stargazer panel sends only its current typed message, without
the Weather tab's cloud-cover context. On the separate master-matrix server, the
panel explicitly reports that the comms backend is unavailable.

This standalone launcher replaces the former FastAPI command-center dashboard;
it no longer serves the task, event, diagnostics, backup, or local AI API routes.
Use the separately documented `aether-server` or `uvicorn app:app` command for
the Aether Engine REST API.

The API exposes `GET /health`, `GET|POST /api/v1/tasks`, `PATCH /api/v1/tasks/{id}`, task `complete` and `reopen` actions, `GET|POST /api/v1/events`, `GET /api/v1/status`, `GET /api/v1/export`, `POST /api/v1/restore`, `POST /api/v1/backups`, backup-schedule `GET|POST|DELETE /api/v1/backups/schedule`, `GET /api/v1/doctor`, `POST /api/v1/unified/dispatch`,
`GET /api/v1/unified/state`, and `GET /api/v1/unified/stream`. Local text
generation remains at `POST /v1/chat/completions`, and the sample text
processing route is `GET /process?input_data=...`. These routes are served by
`aether-server` or `uvicorn app:app`, not by the standalone Historian dashboard.
The task/event, status, export/restore, backup, schedule, and doctor endpoints
call the same storage and maintenance logic as the CLI. Restore replacement
creates a safety backup before replacing non-empty data. Backup and schedule
changes use the project’s protected local backup directory and scheduler
implementation.

The unified dispatch endpoint accepts the canonical envelope defined in
[`aether_protocol.schema.json`](./aether_protocol.schema.json), persists each
accepted event, updates shared dashboard state, and broadcasts to live-sync
clients. `GET /api/v1/unified/state` returns the latest durable dispatch and a
dashboard snapshot. `GET /api/v1/unified/stream` is a same-origin SSE endpoint:
it sends a latest-event snapshot on a new connection, replays events after the
`Last-Event-ID` cursor, and sends a reset snapshot when the cursor is outside
the 500-event replay window. Keep-alives are sent every 15 seconds. The stream
supports up to 64 connected subscribers, each with a 256-event queue; a slow
subscriber is disconnected with a `replay-required` event and should reconnect
so EventSource can resume from its last event ID.

Dispatch accepts only the seven declared source languages and four node names,
uppercase event identifiers, finite non-negative timestamps, and JSON payloads
with at most 64 top-level fields. The complete envelope is limited to 32 KiB.
The HTTP endpoint also caps the incoming request body at 32 KiB and returns
`413` when that wire-size limit is exceeded, before parsing the envelope.
Requests are limited to 120 per minute per client host in each API process.
For remote access, configure `AETHER_API_TOKEN` and send it in the
`X-Aether-Token` header; the check uses constant-time comparison. Loopback
clients are intentionally exempt. Set `AETHER_CORS_ORIGINS` to trusted browser
origins if cross-origin requests are needed. Do not bundle the shared secret in
public browser code; use a trusted backend to attach it. Native browser
`EventSource` cannot set custom headers, so remote browser SSE needs a
trusted Fetch-based proxy/stream reader. The shared-secret check is not a
replacement for TLS on an untrusted network. `BACKUP_OK` is an informational
event; dispatch does not create or verify a backup.

The C ABI declaration and native HTTP bridge are in
[`include/aether_bridge.h`](./include/aether_bridge.h) and
[`src/aether_bridge.c`](./src/aether_bridge.c). Build them as a shared library
with the platform C compiler (Windows builds must link `ws2_32`). Start the API
on `127.0.0.1:8000` before calling `aether_dispatch_json`; the function returns
the HTTP status code and writes the response JSON to the caller's buffer.

On macOS, build and test the C ABI with the following commands while the API is
running:

```bash
clang -shared -fPIC -O2 src/aether_bridge.c -o libaether.dylib
python3 examples/python/aether_dispatch.py
curl --fail-with-body --silent --show-error \
  -H "Content-Type: application/json" \
  -d "{\"protocol_version\":\"1.0.0\",\"source_lang\":\"shell\",\"node\":\"ATLAS\",\"event\":\"BACKUP_OK\",\"timestamp\":$(python3 -c 'import time; print(time.time())'),\"payload\":{\"verified\":true}}" \
  http://127.0.0.1:8000/api/v1/unified/dispatch
```

The browser helper is served at `/aether_client.js`. After loading it, call
`AetherClient.dispatchUnified({node: "COPERNICUS", event: "UI_SYNC",
payload: {status: "READY"}})`; it fills in the JavaScript source and current
timestamp. Subscribe with
`AetherClient.subscribeUnified((record, type) => { /* handle snapshot/dispatch/reset */ })`;
it returns the native `EventSource` so callers can close it when finished.
Generate the TypeScript Fetch client from the running API with:

```bash
npx --yes @openapitools/openapi-generator-cli generate \
  -i http://127.0.0.1:8000/openapi.json \
  -g typescript-fetch \
  -o ./sdk/typescript
```

The SDK's hand-maintained `ValidationError` model is excluded from regeneration
because the generator misrepresents FastAPI's string/integer location union.
HTTP 422 can contain a `detail` array of field errors or a plain `detail` string
for application validation. Inspect a generated SDK `ResponseError.response`
to read the error body; rejected `input` and `ctx` can contain sensitive data.
The shared browser client's unified dispatch reports field paths and messages
without copying rejected input into the displayed error.

Cross-origin requests are denied by default; set `AETHER_CORS_ORIGINS` to a comma-separated list of trusted browser origins only when needed. Inference is serialized because the local model backend is not assumed to be safe for concurrent calls. The service returns HTTP 503 when model weights or the local inference backend are unavailable. Token usage and tool calling are not reported because the current inference engine does not provide those features. CI and the full test suite install the development, API, secure-vault, and spin-network-visualization extras.

The experimental behavior-model utility is grouped with the production historian module at `src/aether_engine/historian_behavior.py`. Run its safe model-path scan with `aether-historian-behavior --scan-root .` or `python -m aether_engine.historian_behavior --scan-root .`; training is opt-in with `--train` and requires the optional PyTorch dependency (`python -m pip install -e ".[behavioral-demo]"`). Training is capped at 1,000 steps and is a small character-level demonstration, not the Qwen GGUF inference backend. To query the local Ollama model and review the supplied historian archive, run `aether-historian-behavior --telemetry`; the CLI presents the reviewer as **Aristotle** and defaults to `aethersystem-core` at `localhost:11434`, allows up to 300 seconds for local inference (configurable with `--ollama-timeout`), accepts `--ollama-host`, `--ollama-port`, and `--ollama-model`, and refuses non-loopback hosts. The archive is explicitly presented as unverified input so the model does not treat the supplied historical claims as facts. Automated tests for the utility remain in `tests/test_historian_behavior.py`.

The spin-network boundary calculation is available as `aether-spin-network` or
`python -m aether_engine.spin_network_boundary`. Install its NumPy dependency
with `python -m pip install -e ".[spin-network]"`. It accepts optional
`--num-links` and `--seed` arguments; defaults are 30 links and seed 42.
Create a PNG boundary visualization as a base64 data URI with
`aether-spin-network-visualize` or
`python -m aether_engine.spin_network_visualization`. Install its optional
NumPy and Matplotlib dependencies with
`python -m pip install -e ".[spin-network-visualization]"`.

The radio LOS estimator is available as `aether-los-link` or
`python -m aether_engine.los_link`. It estimates great-circle distance, a
4/3-Earth radio horizon, midpoint curvature/Fresnel clearance, and free-space
path loss. The `POST /api/formulas/los-link` endpoint also accepts optional
`path_profile` samples (distance fractions from 0 to 1, terrain elevation,
and intermediate building heights), manual `weather` inputs (rain rate,
rain-path length, polarization, and other supplied weather loss), and
`radio` parameters (transmit power, receiver sensitivity, and per-endpoint
antenna gain, boresight, beamwidth, and feedline loss). Profile diffraction is
a dominant single knife-edge estimate based on ITU-R P.526-16; rain specific
attenuation uses ITU-R P.838-3. Antenna gain uses a clipped quadratic
beamwidth approximation, not measured antenna-pattern tables. Received signal
strength and link margin are omitted unless explicit radio parameters are
provided. The model uses no live terrain, building, or weather data and is not
a field survey or guaranteed RF link.

The CLI remains a geometry-only estimate. By default it publishes a
`LOS_LINK_BUDGET_CALCULATED` event through the unified API as node `MATRIX`,
which reaches connected affiliates. Use `--no-publish` for offline
calculations or `AETHER_DISPATCH_URL` to select another endpoint. Remote
publishing uses `AETHER_API_TOKEN` over HTTPS. Reference recommendations:
[ITU-R P.526](https://www.itu.int/rec/R-REC-P.526/en) and
[ITU-R P.838](https://www.itu.int/rec/R-REC-P.838/en).

`aether_engine.arts_telemetry` creates MUSIC, ART, and THEATRE session plans
with the same LOS estimate and publishes them through MATRIX. Stage cues are
published as `REQUIRES_OPERATOR_APPROVAL` requests only; this module does not
start media streams or send OSC/DMX packets. Arts session plans use the
geometry-only LOS invocation; at 60 GHz that result does not account for
oxygen absorption, rain fade, terrain, or equipment limits. The
`aether-engine status` terminal dashboard shows the latest
MATRIX arts/LOS event. The local `aether_master_matrix.py` dashboard polls its
read-only `/api/matrix/arts/latest` endpoint to display the same event in a
browser on the Mac.

The Symbiotic Equilibrium blueprint is available as
`aether_engine.symbiotic_equilibrium` and the `aether-symbiotic-equilibrium`
command. Run `aether-symbiotic-equilibrium --cycle demo` (the default) for a
local, in-memory admission, pruning, nurture, and health-report example; use
`--cycle report`, `--cycle nurture`, or `--cycle prune` to run a single cycle.
The Aristotle Matrix Engine API exposes branch registration, nurture, prune,
and snapshots at `/api/aristotle/equilibrium`. Each desktop app process starts
with an empty registry; no branch state is persisted. Vitality must be 0–1,
harm must be zero for admission, vitality boosts are bounded, and the registry
is capped at 512 branches. Pruning removes only simulator entries; harmless
pruned branch metadata is kept in a bounded in-memory compost archive.
`aether-quantum-diagnostics` now includes a self-check of the admission,
pruning, compost, and zero-harm invariants.

The separate `aether_engine.equilibrium_decision` module and
`aether-equilibrium-review` command calculate an illustrative risk score,
wave/particle coefficients, and triggered rule thresholds. The Matrix
dashboard exposes the same simulation through its loopback
`POST /api/matrix/equilibrium/evaluate` endpoint and **Equilibrium Proposal
Review** panel. Default rule definitions are immutable within each engine
instance, and callers may provide alternate rules when constructing one.
Every result is advisory: no proposal is authorized or executed, and the
simulator is not a security sandbox or a substitute for real policy enforcement.

```bash
aether-equilibrium-review \
  --action-name "Review a proposed change" \
  --target-impact-severity 20 \
  --ecosystem-hazard 5
```

The standalone `equilibrium_peer_review.py` module and
`aether-equilibrium-weights` command implement the separate normalized-risk
sigmoid model (`0–1`, threshold `0.5`, steepness `12`). The peer-review result
rounds both complementary weights to four decimals; the guardrail returns
unrounded weights and accepts a configurable threshold and positive steepness.
The Matrix compares both models at
`POST /api/matrix/equilibrium/weights` and in **Normalized Weight Comparison**.
For the unrounded guardrail weights, finite `k > 0`, and normalized risk and
threshold, `W(r) = 1 / (1 + exp(k(r-c)))` and `P(r) = 1 - W(r)`.
Thus `W + P = 1`, `W(c) = P(c) = 0.5`, and
`dW/dr = -kWP < 0` while `dP/dr = kWP > 0`; the curve is symmetric around
the threshold (`W(c+d) = P(c-d)`). These are mathematical properties of the
chosen logistic scoring rule. Unit tests compare it with the direct formula
and check these invariants over a 1,001-point normalized-risk grid; the
read-only system diagnostics sample them at 101 points and verify input
rejection. This computational evidence does not establish a physical
wave-particle duality result, nor does the model authorize actions or provide
a security boundary. The implementation uses only the Python standard library.

The optional `aether_engine.secure_vault.JesterShieldVault` encrypts strings
with Fernet and requires an access token supplied by the caller. Install its
dependency with `python -m pip install -e ".[secure-vault]"`. Its default
encryption key is generated per instance; provide a securely stored Fernet key
when encrypted payloads must remain decryptable across instances or restarts.

`aether_engine.telemetry.SystemTelemetryLogger` records execution events to a private `aether_events.jsonl` file and asks the local `aethersystem-core` Ollama model to analyze events marked `EXCEPTION` or containing an `error` detail. Install its optional SDK with `python -m pip install -e ".[ollama]"`. Events are recorded before inference, so they remain available if Ollama is offline; analysis connects only to `127.0.0.1:11434`.

## Usage

```bash
# Record and review project history
aether-engine event add "First milestone completed" --topic release
aether-engine event list --limit 10
aether-engine event list --search build --topic release --since 2026-11-01

# Create, review, and complete tasks
aether-engine task add "Write the getting-started guide" --description "Include install and CLI examples" --priority high --due 2026-12-01
aether-engine task list --status pending --search guide
aether-engine task edit 1 --priority normal --due 2026-12-10
aether-engine task complete 1
aether-engine task reopen 1

# See task progress and recent project activity together
aether-engine status

# Check database, backup, permissions, and scheduled backup health
aether-engine doctor

# Run read-only local host and AetherSystem diagnostics
aether-quantum-diagnostics

# Export a portable JSON copy (prints to stdout if no file is given)
aether-engine export project-backup.json

# Create a dated backup in .aether-backups/
aether-engine backup --keep 30
aether-engine backup schedule install --keep 30
aether-engine backup schedule status

# Remove the daily schedule
aether-engine backup schedule uninstall

# Restore into a new/empty project database
aether-engine restore project-backup.json

# Intentionally replace existing tasks and events
aether-engine restore project-backup.json --replace
```

The `--priority` option accepts `low`, `normal` (the default), or `high`. The optional `--due` date must use `YYYY-MM-DD`; overdue tasks are highlighted on the status dashboard. CLI and API completion percentages are based on all tracked tasks: they reach 100% when every task is done and remain 0% when there are no tasks.
Edit tasks with `task edit ID` and one or more of `--title`, `--description`, `--priority`, or `--due`; use `--clear-due` to remove a due date. Task `--search` matches titles and descriptions; event `--search` matches topic and message, and event history can also be filtered by exact `--topic` and inclusive UTC `--since`/`--until` dates.

Task and event text is trimmed and sanitized before it is saved, including on task edits and restores. Blank task titles and blank event topics/messages are rejected with a clear error. Common leading shell prompts and trailing backticks/Markdown closing markers are removed; inner shell operators such as `&&`, `;`, and `|` are preserved.

`aether-engine backup` writes a timestamped JSON snapshot to `.aether-backups/` beside the selected database; pass `--directory PATH` to choose another folder. It keeps the newest 30 timestamped Aether backups by default, pruning older Aether snapshot files after a successful backup. Set `--keep N` to change the limit; it must be at least one. On POSIX, backup directories are restricted to owner-only access (`700`), snapshots, scheduler logs, and the SQLite database/WAL files to owner read/write (`600`). On Windows, SQLite database/WAL files have inherited ACLs replaced with a full-control grant for the current user. The ACL reset and permission edits run as separate `icacls` commands; any failure stops the database operation rather than bypassing permission protection. Unrelated files in the backup directory are left alone. Replacing a non-empty database with `restore --replace` first creates a safety backup automatically, subject to the same retention policy. JSON exports include tasks, events, and a schema version. Exporting to a new file is the default; pass `--force` only when intentionally replacing an existing file.

On macOS, `aether-engine backup schedule install` installs a per-project user LaunchAgent; on Linux it installs one marked entry in the current user's crontab. Both run backups daily at **9:00 AM local time**, use the current Python environment and explicit database path, and retain 30 snapshots by default. Set a different scheduled retention with `aether-engine backup schedule install --keep N` (reinstall the schedule to apply a changed value). `backup schedule status` reports whether the schedule is installed and the last run's exit code; remove only Aether's entry with `aether-engine backup schedule uninstall`. On Windows, use Task Scheduler with a daily 9:00 AM trigger, program `C:\path\to\project\.venv\Scripts\python.exe`, arguments `-m aether_engine --database "C:\path\to\project\.aether-engine.sqlite3" backup --keep 30`, and the project directory as **Start in**. The built-in schedule install/status commands are not available on Windows.

`aether-engine doctor` performs read-only checks of the selected database and its OS-appropriate permissions, newest backup validity, backup permissions, and supported scheduled-backup status/last exit code. Missing backups or an uninstalled schedule are reported as warnings; detected corruption, insecure permissions, or a failed installed schedule make the command exit nonzero. On Windows, database and backup permission checks inspect ACLs rather than Unix mode bits. Backup creation restricts the backup directory, existing managed snapshots/logs, and the new snapshot to the current user; the directory grant is inherited by new files and subdirectories. The checker reads the first ACL entry on the filename line as well as continuation entries, without mistaking the command's summary for a permission entry. On Windows, manual Task Scheduler setup is reported as a warning because the built-in schedule management commands are unavailable. The doctor does not format or modify project source files.

`aether-quantum-diagnostics` reports Python/runtime compatibility, host OS and CPU count, memory, workspace disk capacity, project metadata/source layout, and the quantum simulator's baseline and collapse-guard checks. It is read-only and does not scan networks, inspect database/backups, or modify system settings. Available memory below 512 MiB is a warning; workspace disk space below 1 GiB is a warning and below 128 MiB is a failure. Use `--workspace PATH` to select the project directory explicitly.

`python3 verify_node_health.py` runs those local project/host checks and reads
capacity plus SMART metadata for the selected mounted volume (the local root
volume by default). It does not scan filesystems or repair disks. It makes no
network connections unless `--remote-host` is explicitly supplied; that option
accepts only a private IP and tests TCP reachability on ports 22 and 11434. A
successful connection does not verify the remote node's identity, service
health, or hardware. The report's SHA-256 is a content digest, not a signature
or certification.

`aether-quantum-simulate` runs a local state-vector circuit and prints JSON with
the amplitudes, probabilities, and seeded measurement counts:

```bash
aether-quantum-simulate --qubits 2 \
  --gates '[{"operation":"H","target":0},{"operation":"CNOT","target":1,"control":0}]' \
  --shots 1000 --seed 7
```

The simulator supports at most 12 qubits, 256 gates, and 10,000 shots. It uses
qubit 0 as the least-significant bit. This is a bounded mathematical simulation,
not a quantum-hardware emulator.

SQLite schema changes are applied by numbered migrations recorded in `PRAGMA user_version`. The engine upgrades older databases transactionally and refuses to open databases created by a newer unsupported schema version.

The optional experimental supervisor can be started with `python -m aether_engine.supervisor` inside the project virtual environment. It computes resonance over in-memory sample telemetry only; it is not connected to the project database, does not install itself as a background service, and does not monitor real system telemetry. It writes `aether_runtime.log` in the current directory, checks Ruff lint at startup and then every five minutes, and handles Ctrl-C/SIGTERM for graceful shutdown. Its maintenance check is read-only and never auto-fixes source files.

For an optional off-machine copy, `backup_replication.py` makes a real versioned JSON snapshot from an existing Aether database, then can send that snapshot using your configured SSH agent/config. Run from the project directory:

```bash
python backup_replication.py --database .aether-engine.sqlite3
python backup_replication.py --database .aether-engine.sqlite3 \
  --remote-user BACKUP_USER \
  --remote-host backup.example.net \
  --remote-dir /srv/backups/aether
```

Without all three remote options it runs local-only and never contacts a host. The remote destination directory must already exist and be writable. An SSH key can optionally be selected with `--identity-file`; otherwise OpenSSH uses its normal SSH configuration/agent. Tests exercise a real SCP transfer to an ephemeral sshd bound only to loopback; configure your own trusted SSH host for off-machine use.

Use `--database PATH` before the command to select a different SQLite database. For example:

```bash
aether-engine --database ./data/project.sqlite3 task list
```

Restore validates the full versioned backup before writing. It refuses to modify a non-empty database unless `--replace` is provided; replacement is transactional, so invalid data does not partially replace existing records.
# automatic-octo-goggles
