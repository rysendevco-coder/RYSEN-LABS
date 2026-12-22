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
