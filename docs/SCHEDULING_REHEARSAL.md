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

The previously verified configuration has no outbound route. The connected
fixture below tests a provider path without giving the namespace a general
outbound route. Use the following gates before authentication.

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

### Provider-only egress fixture

The pinned CLI's device-code flow uses `auth.openai.com:443` for device
authorization, polling, and OAuth token exchange. ChatGPT-backed model
traffic uses `chatgpt.com:443` under `/backend-api/`, including secure
WebSocket streaming. This allowlist covers the two runner-side origins for
the intended configuration. Optional integrations and human browser sign-in
dependencies are outside the runner. The public API origin is unnecessary
for this ChatGPT-backed fixture. See the
[pinned OAuth issuer](https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/login/src/server.rs),
[pinned device flow](https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/login/src/device_code_auth.rs),
[pinned ChatGPT base URL](https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/config/defaults.toml),
and [OpenAI network recommendations](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps).

Keep Bubblewrap's isolated network namespace and systemd's cgroup. The
namespace has only loopback and no DNS route. The installed systemd socket
relay exposes a loopback HTTP CONNECT listener that forwards to one Unix
socket. The short-lived host broker admits the runner's host UID using
`SO_PEERCRED` and resolves only the two exact authorities on TCP 443.
It rejects numeric addresses, other names and ports, non-CONNECT requests,
and nonpublic upstream IPs. Curl verifies the real TLS certificate against
the Ubuntu CA bundle. The broker does not terminate TLS. The native
read-only permissions profile denies tool networking and hides the broker
socket directory. The fixture checks both paths with the proxy present.

This avoids adding a WSL route, changing a firewall, using static CDN IPs,
installing a proxy package, or paying for a gateway. A direct IP allowlist
is brittle for shared, changing provider addresses. A systemd network
namespace by itself can give reliable total denial. The Unix broker adds a
bounded path for just this fixture. CONNECT restricts the authority and
destination, while TLS termination remains with the client. It is not an
application-layer filter for encrypted URLs or a persistent proxy service.

Run from the framework checkout in Ubuntu using a fresh state path:

```bash
state="/mnt/c/<approved-scratch-parent>/rysen-egress-dedicated-$(date +%s)"
sudo -v
python3 scripts/qualify_wsl_egress.py "$state" --approve-fixture --dedicated-runner
```

Only the transient systemd launch invokes `sudo -n /usr/bin/systemd-run
--system`. Its named `rysen-egress-*.service` runs as `rysen-runner`,
sets `NoNewPrivileges=yes`, and has a 45-second runtime limit and group
termination. There are no persistent unit files, firewall changes or auth
changes to roll back. If interrupted, identify the exact fixture unit with
`systemctl list-units 'rysen-egress-*.service' --no-legend` and stop that
unit with `sudo /usr/bin/systemctl stop <exact-fixture-unit>`. The
controller removes its ephemeral socket and systemd removes the runtime
directory. Keep the claim and metadata for review.

The unprivileged and dedicated UID 999 fixtures verified anonymous HTTPS HEAD with HTTP 302 from
`auth.openai.com` and HTTP 405 from `chatgpt.com`. It denied all five
forbidden CONNECT targets, direct IPv4 and IPv6, runner-side DNS, alternate
proxy use, and native tool access to both the TCP listener and Unix socket.
The test does not send an authenticated model request or prove authenticated
WebSocket behavior. The dedicated-runner result also verified rejection of a
non-runner host UID at the broker.

### Read-only account metadata

With separate approval for authenticated account reads, use the existing device
sign-in and dedicated UID 999 capsule. Run the following from the framework
checkout in Ubuntu. The decoy run confirms the credential and network deny
rules for the current launcher hash before the metadata run mounts the real
Codex home.

```bash
set -euo pipefail
umask 077
base="$(mktemp -d "$HOME/.local/state/rysen-codex/metadata-XXXXXX")"
sudo -v
python3 scripts/qualify_wsl_egress.py "$base/decoy" \
  --approve-fixture --dedicated-runner --mode decoy
python3 scripts/qualify_wsl_egress.py "$base/account" \
  --approve-fixture --dedicated-runner --mode metadata \
  --preflight "$base/decoy/decoy.json"
```

The App Server uses stdio inside the transient cgroup with a 90-second
runtime and termination budget. After initialization, the client sends only
`account/read` (with proactive token refresh disabled), `model/list`, and
`account/rateLimits/read`. Native sandbox checks run before and after those
reads. A successful run writes only validated evidence to
`$base/account/metadata.json`. Its account fields are the Plus plan, listed
model IDs, remaining percentages and reset timestamps for the five-hour and
weekly included windows, and the credit state when reported. The pinned CLI's
[App Server protocol](https://learn.chatgpt.com/docs/app-server) does not
make this result a guarantee of how a future turn will be billed. Treat a
missing credit snapshot, a positive balance, or an unlimited flag as
unresolved for the zero-spend gate. Resolve any paid fallback before inference.
On failure, the launcher reports a fixed stage code. It discards raw CLI
errors and account replies, and a failed run produces no metadata evidence file.

The dedicated UID 999 rehearsal passed the synthetic credential check, device
sign-in, and the three authenticated metadata reads on Linux Codex 0.179.0.
The result reported the Plus plan, the approved model, both allowance windows
and their reset times, and a zero credit balance at the time of the check.
The launcher verified native sandbox denial before and after the reads and
checked for surviving cgroup processes. This checkpoint exercised metadata
only. An allowance or credit snapshot must be refreshed for a later smoke test.

### Install and qualify a versioned launcher

A host operator must approve installation separately. From a clean Ubuntu
checkout, set `revision` to the full validated commit and `expected_sha256`
to the published SHA-256 of its launcher Git blob. Use a new directory per
revision and invoke the installed script as the operator. The launcher
itself starts the dedicated UID 999 service and mounts its own file read-only.

```bash
set -euo pipefail
umask 077
cd /home/onewingedroth/projects/RYSEN-LABS
: "${revision:?Set the full validated commit SHA}"
: "${expected_sha256:?Set the published launcher SHA-256}"
test "$(git rev-parse "$revision^{commit}")" = "$revision"
artifact="$(mktemp)"
trap 'rm -f -- "$artifact"' EXIT
git show "$revision:scripts/qualify_wsl_egress.py" > "$artifact"
printf '%s  %s\n' "$expected_sha256" "$artifact" | sha256sum --check --strict
launcher_dir="/usr/local/libexec/rysen-codex/launchers/$revision"
launcher="$launcher_dir/qualify_wsl_egress.py"
sudo install -d -o root -g root -m 0755 /usr/local/libexec/rysen-codex/launchers
sudo test ! -e "$launcher_dir"
sudo install -d -o root -g root -m 0755 "$launcher_dir"
sudo install -o root -g root -m 0644 "$artifact" "$launcher"
test "$(stat -c '%u:%g:%a' "$launcher_dir")" = 0:0:755
test "$(stat -c '%u:%g:%a' "$launcher")" = 0:0:644
printf '%s  %s\n' "$expected_sha256" "$launcher" | sha256sum --check --strict

state_root="$HOME/.local/state/rysen-codex"
mkdir -p -- "$state_root"
base="$(mktemp -d -- "$state_root/qualification-XXXXXX")"
sudo -v
python3 -I "$launcher" "$base/decoy" --approve-fixture --dedicated-runner --mode decoy
printf 'Qualification state directory %s\n' "$base"
```

Keep the same `launcher` and `base` for the remaining qualification. After
separate approval for device authentication, run the device mode from the
installed version. Complete the browser step privately. Both
`decoy.json` and `device.json` must contain the deployed launcher SHA-256.
After any launcher change, rerun decoy qualification and regenerate device
evidence with a fresh device sign-in from the installed version. Older
evidence cannot authorize a smoke run, even if stored credentials still work.
Follow the [official device sign-in procedure](https://learn.chatgpt.com/docs/auth).

```bash
sudo -v
python3 -I "$launcher" "$base/device" --approve-fixture --dedicated-runner \
  --mode device --preflight "$base/decoy/decoy.json" --confirm-included-usage
sudo -v
python3 -I "$launcher" "$base/account" --approve-fixture --dedicated-runner \
  --mode metadata --preflight "$base/decoy/decoy.json"
```

### One authenticated synthetic smoke test

**AUTONOMOUS EXECUTION SUSPENDED — QUALIFICATION NO-GO.** The three Sprint 02
attempts are consumed. These commands are retained for review and require
fresh authorization before any further authenticated smoke. See the
[Sprint 02 closeout](FRAMEWORK_ROADMAP.md#sprint-02-final-disposition) for
results, evidence locations, and prerequisites for reopening qualification.

The operator must separately authorize inference and confirm current included
allowance, the approved model, and no paid fallback. Use the installed launcher
and the matching evidence from qualification. The launcher applies the
45-second model subprocess timeout, the existing cgroup deadline and cleanup,
the read-only native sandbox, and the single-attempt claim.

```bash
: "${MODEL:?Set MODEL to the approved and entitled model ID}"
sudo -v
python3 -I "$launcher" "$base/smoke" --approve-fixture --dedicated-runner \
  --mode smoke --preflight "$base/decoy/decoy.json" \
  --device-result "$base/device/device.json" --model "$MODEL" --confirm-included-usage
```

Accept one completed turn with the expected response, successful credential
isolation and cgroup cleanup, and nonnegative integer `input_tokens` and
`output_tokens` from the allowlisted usage fields. On failure, keep the claim
and stop. Anonymous HTTPS qualification alone does not prove that authenticated
inference works. See the [pinned transport notes](https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/http-client/README.md)
and [JSONL event guide](https://learn.chatgpt.com/docs/non-interactive-mode).

The Codex CLI 0.179.0 smoke runner uses `--output-last-message` in its private
tmpfs and corroborates that output with the last completed agent message
before the turn completed. Earlier commentary may precede the final answer.
After trimming edge whitespace, the final answer must still exactly match the
fixture token. Raw agent text is discarded. Durable evidence keeps only
`response_result` with a fixed code for a match, missing response, malformed
events, mismatch, or disagreement between the two outputs.

The first authenticated smoke at `c86d788` produced one completed turn and
numeric usage with credential and cgroup checks passing. Its exact response
check failed. The offline regression reproduced one way the old parser could
reject a valid answer with preceding commentary. The original evidence does
not identify whether that happened in the live run.


The capsule maps `/bin` to the existing read-only `/usr/bin` mount. It does
not add a host directory. A loopback-only synthetic Responses exchange with
Codex 0.179.0 executed the real command tool without inference. The selected
shell was `/usr/bin/bash` and the tool read the fixture from `/work` by
relative and absolute paths. Workspace writes, decoy credential reads, direct
TCP, and both TCP and Unix-socket access to the synthetic proxy were denied.
This establishes the offline command path, but does not identify why an
authenticated run returned the wrong answer.

The synthetic CLI accepted `--ignore-user-config` with a deliberately invalid
user config and retained the explicit model, reasoning and sandbox settings
used for the test. The loopback server did not observe the synthetic credential
in its requests, so compatibility with the authenticated execution path was
not established. The launcher keeps its existing configuration behavior.

Smoke evidence also records a fixed `command_result`: `no-command`,
`command-succeeded`, `command-failed`, `command-incomplete`, or
`mixed-command-outcomes`. It does not retain command IDs, text or output.
This diagnostic does not replace any existing smoke acceptance check.
