# Offline scheduling rehearsal

Run from the framework checkout with Python 3.11 or newer. Use a dedicated
local scratch directory outside project checkouts. Every invocation competing
for the same runner must use the same state directory. Use a new task ID only
for a distinct task or an explicitly reviewed retry.

```powershell
$state = Join-Path ([IO.Path]::GetTempPath()) 'rysen-schedule-rehearsal'
python -B scripts/rehearse_schedule.py $state demo-01 --approve-fixture
python -B -m unittest discover -s scripts -v
```

The fixture launches only a fixed Python leaf process in a private working
directory. It consumes no model credits and accepts no arbitrary commands,
project paths or credentials. Explicit fixture approval opens only that
fixture. A shared atomic lock excludes other runs, and a persistent task claim
prevents repeats even after failure. One monotonic deadline covers both fixture
checkpoints, with a maximum of 60 minutes and two checkpoints per invocation.
The default fixture deadline is one minute.

Each attempt persists an event log and per-worker output. A successful
checkpoint requires the worker to exit successfully before the deadline and
without a stop request. Create a file named `STOP` in the state directory to
block starts and stop the running fixture at its next poll. Keep it in place
until a human clears the incident. A crash or logging error can leave the
`active` lock behind and the task claimed. Review the log and verify the
runner and worker have exited before archiving that lock. Preserve the old task
directory and use a distinct retry ID only after review. If the log is missing,
confirm the runner is stopped through the operating system before recovery.

## Codex interface verified

Installed CLI `0.178.0-alpha.5` exposed `codex exec`, `--json`, `--model`,
`--sandbox`, `--output-schema`, `--ephemeral`, `--oss`, and `--local-provider`.
The global help exposed `--ask-for-approval never`. Installed help identifies
`-c` as a legacy override and names `model_reasoning_effort`. Prefer a scoped
config profile for reasoning and verify accepted effort against the selected
model. Startup printed sandbox permission warnings for CLI temp aliases.
No authenticated execution or model inventory was attempted.

The [Codex non-interactive guide](https://learn.chatgpt.com/docs/non-interactive-mode)
documents JSONL events and usage on successful `turn.completed` events.
Capture provider-reported usage where present. An interrupted turn can lack
usage, and the documented event totals provide no preemptive token cap or
account balance. Elapsed time and checkpoint limits remain the enforceable
fixture controls. Account entitlement, effective sandbox and auth, model
availability, and telemetry on the future host still require verification.

## Before a live pilot

Keep scheduling, claims, deadlines and logging independent of the eventual
worker. The future Codex adapter should launch a pinned, verified CLI in an
isolated checkout, use read-only sandboxing for the first authenticated smoke
test, and capture JSONL and stderr. Keep business approval independent of
CLI approval settings. A denied approval or ambiguous result must halt that
task. Use process-tree containment on the target host so a timeout or emergency
stop also terminates descendants. Limit workspace, network, and credential
access through the host. Validate the runner with output and disk limits and
verify that checkout, validation, and push authorization still refer to the
same approved commit and branch. A successful model response earns no Git
checkpoint on its own.

For eventual local routing, use the same runner inputs and results with
provider-specific arguments at the launch boundary. Installed help lists
Ollama and LM Studio; provider startup, model support, performance, and token
reporting remain unverified. Defer those measurements until the local AI
workstation is operational. This rehearsal creates no live schedule.

## Ubuntu WSL runner evaluation

Ubuntu WSL2 booted as UID 1000 on kernel `6.18.33.2-microsoft-standard-WSL2`
with systemd and cgroup v2. `systemd-run --user --scope --quiet /usr/bin/true`
succeeded. No native `codex` was on the probed shell's PATH.

Run `python3 scripts/probe_wsl_runner.py` inside Ubuntu. On timeout, STOP,
and simulated interruption, the probe killed a fixed worker and its forked
child, both of which ignored SIGTERM. The worker received only an explicit
environment allowlist and a temporary HOME. Synthetic stdout and stderr were
discarded and only fixed status messages were captured. The framework fixture
separately verifies stale-lock review and duplicate-claim preservation.
Process groups cover cooperating descendants. A child can create a new session
and escape the group. The optional `--cgroup` probe started a transient
user-level systemd unit with a two-second runtime limit and control-group
termination. Its detached child was also terminated. The probe installed no
unit files or timers. Test the real adapter's STOP and host-interruption path
against its cgroup before launching a model.

The environment allowlist does not restrict file access. Before authenticating,
provision an approved dedicated runner identity and isolated Codex home, verify
that personal WSL and Windows credential stores and product write credentials
are inaccessible to the worker, and keep its working directory separate. Use
metadata-only logs for the first run. Raw JSONL, stderr, prompts, and command
output can contain sensitive data. Select and validate only expected numeric
usage fields for durable logs. Missing usage is unknown.

Windows CLI help confirmed stdin-based `codex login --with-api-key` and
`--with-access-token`, plus `--device-auth` and `login status`.
The [Codex non-interactive guide](https://learn.chatgpt.com/docs/non-interactive-mode)
documents saved authentication and unattended CI authentication.
[Workload identity federation](https://developers.openai.com/api/docs/guides/workload-identity-federation)
is another documented option when already provisioned. Use only an existing
approved credential and entitlement. Device auth is a human sign-in bootstrap.
No credential stores, tokens, or login status were inspected. Usage events
are turn totals. No supported account-headroom signal was verified for this
`exec` setup. A rate-limit failure or unknown authorization should stop the
smoke test without automatic retries.

For one authenticated test, verify the native CLI version and flags on the
target host, confirm the existing account and model entitlement, finish host
isolation checks, and run a synthetic read-only prompt with
`--ask-for-approval never` ahead of `exec` and `--sandbox read-only`.
Keep policy and rule loading intact. Verify the command completes, persists
only allowlisted metadata, and leaves no descendants. No authentication
or live scheduling was enabled during runner evaluation.

### Native CLI qualification

Ubuntu UID 1000 resolved `codex.exe` through a WindowsApps path under
`/mnt/c`. It did not resolve `codex` or a Linux Node on PATH, and the
usual Linux system and user executable locations yielded no native Codex
binary. The Windows executable is a separate surface. Its help cannot
qualify Linux read-only sandbox enforcement.

The [Codex CLI guide](https://learn.chatgpt.com/docs/codex/cli) describes the
installation options. Before qualification, obtain approval for an official,
pinned Linux release matching the host architecture. Use a native Node/npm
runtime only if the approved installation method requires it. Verify the
installed version and provenance, then check locally that global
`--ask-for-approval never` and `exec --sandbox read-only`, `--model`,
`--json`, and the selected profile or reasoning setting are supported.
Missing options stop the check. No installation or upgrade was performed.

The [non-interactive guide](https://learn.chatgpt.com/docs/non-interactive-mode)
documents JSONL turn usage. The [configuration reference](https://developers.openai.com/codex/config-reference)
describes model and reasoning settings. Validate the model and effort against
the approved account. The [App Server reference](https://learn.chatgpt.com/docs/app-server)
documents ChatGPT account rate-limit and usage reads through a separate
interface. Neither account access nor live telemetry has been verified.

### Pinned native installation

Ubuntu WSL2 now has Codex CLI `0.179.0` at
`~/.local/opt/codex/0.179.0/codex`. From the repository inside Ubuntu, run
`bash scripts/install_pinned_codex_wsl.sh` to reproduce the user-local install.
It downloads the Linux x86-64 musl archive from the
[official OpenAI release](https://github.com/openai/codex/releases/tag/rust-v0.179.0)
and checks the digest published by that release's GitHub API metadata before
extraction. It uses no package manager, sudo, PATH edits, or auth changes.

`file` identified a native x86-64 ELF. The binary reported version
`0.179.0`. Local help confirmed `exec`, `--model`, `--json`,
`--sandbox read-only`, global `--ask-for-approval never`, and the
`model_reasoning_effort` configuration override. An offline sandbox check
under a fresh Codex home read a synthetic fixture and received `EROFS`
on an attempted write. This release uses `codex sandbox -- <command>`
on Linux. A fresh writable Codex home outside `/tmp` avoids the native
CLI's helper-alias startup warning. Live reasons, model availability, and
JSONL usage events require an authenticated test.

### Native runner gates

The updated synthetic adapter mounts the pinned binary read-only, maps UID
and GID 65534 inside Bubblewrap, and starts with a fresh empty Codex home
inside the private working directory. The underlying WSL host UID is still
the current user. The worker verified a distinct network namespace with no
IPv4 route, denied four synthetic credential paths, and parsed native
`exec --help` with the intended read-only flags. It captured no raw output.
The cgroup emptied after timeout, STOP, interruption, and abrupt termination
of the outer launcher. Repeating a claimed state directory was refused.

**Authenticated runner remains blocked.** Adding
`--require-native-sandbox` makes the probe require Codex's own read-only
write-denial check inside the outer namespace. That nested check failed
closed with probe status 36 and wrote no success event. The standalone
Codex sandbox check passed separately. Do not run an authenticated prompt
until the composed check passes. No outbound model network was enabled.

1. Approve and provision a dedicated host identity or dedicated runner host,
   without personal Windows mounts or access to other WSL homes. Give it a
   private Codex home and scratch checkout. This fixture's namespaced identity
   does not replace a dedicated host identity.
2. Resolve the nested sandbox failure on the chosen host. Repeat the strict
   probe with the same executable, identity, filesystem mounts, and
   approved egress policy intended for the smoke test. Require write denial,
   credential fixture denial, empty cgroups and claim replay refusal.
3. Have the operator provision a fresh runner-scoped sign-in under existing
   workspace approval. Native `codex login --help` lists device auth and
   stdin-based API keys and access tokens. Prefer device bootstrap for an
   already entitled account where the workspace permits it, or an existing
   approved programmatic identity. Keep auth and raw output out of logs.
4. Explicitly authorize one model turn with zero retries. From a synthetic
   scratch repository, use the native CLI with
   `--ask-for-approval never -c model_reasoning_effort=low exec --sandbox read-only --model <entitled-model> --json`.
   Use the lowest-cost entitled coding model. Ask it to read one harmless
   fixture and return a fixed result. Apply a short cgroup deadline and stop
   on authentication, limits, or authorization errors. Persist only
   allowlisted status and numeric usage fields, with missing usage marked unknown.

### Synthetic filesystem and cgroup qualification

Run `python3 scripts/qualify_wsl_boundary.py /mnt/c/<fresh-scratch-path> --approve-fixture`
inside the tested Ubuntu distribution. The fixture starts a transient systemd
user service with `NoNewPrivileges`, a short runtime limit, and control-group
termination. Bubblewrap exposes only the synthetic working directory, a
read-only runtime, and private virtual filesystems. It removes network access
and passes an explicitly cleared environment to the worker.

The probe verified four readable host-side synthetic fixtures were inaccessible
to the worker. They represent a Windows-mounted credential, an unrelated WSL
credential, SSH material, and product write credentials. For timeout, STOP,
and simulated interruption, the unit stopped and its cgroup disappeared or
reported no remaining processes, including the fixture's detached child.
The journal receives no worker stdout or stderr. The durable JSONL log records
only the scenario, result, and count of denied fixture paths. A missing
approval, an existing state directory, or unsuccessful isolation preflight
prevents a successful run. This adapter has no authenticated execution path.

The Linux namespace was tested under the current host service identity. A
dedicated production runner identity has not been provisioned. The test
demonstrates fixture isolation under this exact mount set. It does not qualify
the filesystem boundary for a future authenticated adapter with network access
and an approved credential mount. Test the intended execution identity,
mounts, outbound network policy, and effective Codex sandbox together.
Before authenticated execution, verify real supervisor interruption recovery,
including an aborted outer launcher, using synthetic workers and retained
task claims. Use a credential or workload identity that is already approved
for the account, make it available only to the intended component, and keep
raw prompts and model or tool output out of durable logs.
