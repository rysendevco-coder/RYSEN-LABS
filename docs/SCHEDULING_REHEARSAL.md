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

### Nested sandbox resolution

**Synthetic containment passes. Authenticated unattended execution is still
NO-GO.** The original outer filesystem omitted `/tmp`. In that exact
synthetic namespace, direct nested Bubblewrap reported
`Failed to mount tmpfs: No such file or directory`, and Codex reported
`error building bubblewrap command: No such file or directory`. Adding
`--tmpfs /tmp` alone made both offline commands succeed. The temporary
filesystem lives inside the outer namespace and holds no host files.
No user namespace, AppArmor, Windows mount, or approval policy changed.

Run the strict test from the repository inside Ubuntu:

```bash
state="/mnt/c/<approved-scratch-parent>/rysen-strict-$(date +%s)"
python3 scripts/qualify_wsl_boundary.py "$state" --approve-fixture --require-native-sandbox
```

All four cgroup scenarios passed with native Codex 0.179.0. Its sandbox
read a positive-control file and rejected a write to the same workspace.
All four synthetic external credential paths remained inaccessible both
outside and inside native sandbox commands. A native profile extending
`:read-only` added an exact deny rule for a fifth synthetic credential
inside the runner's readable Codex home. The same sandbox still read the
positive control and rejected writing. The claimed directory rejected replay.
The fixture had no outbound route and persisted only fixed result metadata.

### Runner alternatives

| Option | Security evidence and limits | Complexity, cost, and portability |
| --- | --- | --- |
| Dedicated unprivileged Linux UID | Adds a distinct host principal and private state. It still needs explicit mount isolation, especially for Windows-backed files. The test UID was namespaced and mapped to the existing WSL user. | One local account and a supervisor. No new service fees. Portable to a native Linux workstation. |
| Narrow Bubblewrap mounts, private tmpfs, native Codex sandbox, systemd cgroup | Strict synthetic qualification passed. The outer filesystem hides unrelated paths, the inner sandbox denies writes and the runner-local decoy, and systemd reaps descendants. An approved egress route and dedicated host UID are still unverified. | Smallest change from the validated baseline. Uses existing binaries, with no new fees. Requires Linux user namespaces and systemd on the future host. |
| systemd filesystem containment plus native Codex sandbox | A separate transient user unit with `ProtectHome=tmpfs`, `InaccessiblePaths=/mnt/c`, `PrivateTmp=yes`, `PrivateNetwork=yes`, and `NoNewPrivileges=yes` hid synthetic files in the Linux home and host temp directory and created a separate network namespace. A pinned CLI mount and native Codex composition were not qualified in this trial. | Fewer manual mount arguments, but requires a reviewed unit policy and a new strict test. No new fees on hosts with compatible systemd. |
| Dedicated Linux VM | A separate guest and identity provide a stronger boundary from personal host mounts if shared folders and credential forwarding are disabled. No VM was provisioned or tested. | Additional guest maintenance and resource use. Portable if WSL support diverges. No paid service is needed if existing hardware can host it. |

Keep the existing WSL Bubblewrap and systemd design for the next test. Adding
private scratch resolves the incompatibility and retains the measured
boundaries. The systemd-only mount alternative and a VM are fallback choices
if the deployment host cannot reproduce them. See the
[systemd execution reference](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html)
and [WSL configuration reference](https://learn.microsoft.com/en-us/windows/wsl/wsl-config)
for the respective host controls.

### Approval required for host identity and egress

The following commands are a proposed **manual provisioning step**. They
were not run. Confirm that `rysen-runner` is unused first. Stop if the name
already exists and review its ownership and purpose. The account uses no
interactive shell or sudo access.

```bash
getent passwd rysen-runner
sudo /usr/sbin/useradd --system --user-group --no-create-home \
  --home-dir /var/lib/rysen-runner --shell /usr/sbin/nologin rysen-runner
sudo /usr/bin/install -d -m 0700 -o rysen-runner -g rysen-runner \
  /var/lib/rysen-runner /var/lib/rysen-runner/codex-home /var/lib/rysen-runner/scratch
printf '%s  %s\n' \
  edfc602904a8b44824d8741ee1c38574ba880734157e17181de72aa56deac316 \
  "$HOME/.local/opt/codex/0.179.0/codex" | sha256sum --check
# Proceed only after the checksum succeeds.
sudo /usr/bin/install -D -m 0755 -o root -g root \
  "$HOME/.local/opt/codex/0.179.0/codex" /usr/local/libexec/rysen-codex/0.179.0/codex
sudo /usr/bin/systemd-run --wait --collect --pipe \
  --property=User=rysen-runner --property=NoNewPrivileges=yes \
  --property=PrivateNetwork=yes --property=RuntimeMaxSec=5s /usr/bin/id -u
```

`useradd` changes the local account and group databases. The directory
and binary installations write persistent root-managed paths. Confirm they
do not replace existing resources. The last command checks only the UID in
a short-lived system service. The eventual operator-managed transient unit
must launch the contained worker with that UID, keep the cgroup deadline
and group termination, and mount only the pinned binary, runtime, synthetic
checkout and isolated Codex home. Grant no supervisor control or product
write credentials to the worker. Avoid adding sudoers rules or a persistent
user service.

### Verified dedicated service

The operator provisioned `rysen-runner` as UID 999 and ran the strict
fixture using systemd's system manager. From Ubuntu, an operator with sudo
can reproduce the isolated fixture without running Python as root:

```bash
sudo -v
python3 scripts/qualify_wsl_boundary.py /mnt/c/<new-scratch-path> \
  --approve-fixture --require-native-sandbox --dedicated-runner
```

The controller runs as the operator. Only transient service creation and
control require sudo. The service binds the root-owned pinned binary and a
unique runtime directory, mounts a private tmpfs, and uses a fresh synthetic
Codex home. The native tool check denied five synthetic files and a decoy
process's environment metadata. Timeout, STOP, interruption and abrupt
launcher termination produced empty cgroups. Reusing the claim failed
before launch. `--diagnose` runs only the first scenario and classifies
synthetic failure output without retaining it.

The verified configuration has no outbound route. **Authenticated execution
remains on hold** until an approved provider-only path is identified, the
CLI can reach it without credentials, and a native sandbox command still
cannot use that path. Use the following gates for the connected fixture.

Before authenticating:

1. Repeat the strict synthetic probe with the final mount set and network
   policy. Separately verify approved provider-only
   egress and tool network denial with synthetic traffic. An operator must
   supply a reviewed proxy or host rule for the actual provider; no egress
   rule is assumed. Retest STOP, timeout, launcher death, and claim replay.
2. Configure the exact native deny paths for the selected authentication
   store and restrict tool environment inheritance. Repeat the positive
   read, denied write, and synthetic credential tests. Check direct file
   reads, inherited environment and process metadata using synthetic
   sentinels. Keep raw prompts and output out of logs. The
   [Codex permissions reference](https://learn.chatgpt.com/docs/permissions)
   documents named profiles that extend `:read-only`. Apply the tested
   profile as the runner default; a standalone `--sandbox read-only` switch
   does not establish that the added deny rule is active.
3. With separate authorization, bootstrap an approved entitlement using the
   dedicated Codex home. The pinned CLI lists device auth and stdin-based
   programmatic auth. Prefer runner-scoped device authorization when
   the workspace allows it and use only a deliberately approved account.
   Authorize one synthetic read-only turn with `--ask-for-approval never`,
   `model_reasoning_effort=low`, the lowest-cost entitled model, and
   `exec --json` under the validated profile. Permit one short cgroup
   deadline and zero retries. Persist allowlisted status and numeric usage
   fields only. No credentials or model calls were used in this investigation.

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
