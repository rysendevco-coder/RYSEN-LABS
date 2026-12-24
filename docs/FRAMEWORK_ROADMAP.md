# Framework Roadmap

## 0.1.0 - Foundation

- Repository structure.
- Engineering principles.
- Agent role definitions.
- Codex custom-agent configuration.
- Prompt library.
- Project templates.
- Handoff protocol.
- Human approval policy.
- Initial ADR.

## Future Milestones

- Language-specific project overlays.
- Validation scripts for framework consistency.
- Example adoption guides for selected stacks.
- Release checklist expansions.
- Lessons-learned indexing.
- Agent performance and feedback review process.

## Two-week autonomy pilot | Approved

Scope is RYSEN-LABS on develop for up to 14 calendar days from approval. Use the
framework consistency, adoption and feedback milestones above. Preserve the
stack-neutral framework and the dashboard's read-only FastAPI service boundaries.
The labels below are planning references only. No sprint points are assigned.

### Discovery baseline | 2026-12-21

- Foundation, dashboard command center, checkpoint evidence intake, Auto-Sync
  V1.2, snapshots and structured brief already exist. Reuse the role handbooks,
  prompts and handoff template. No tracked project SKILL.md was found.
- [Sprint 01](../rysen-labs-dashboard/roadmap/current_sprint.yaml) ended August 23.
  Barcode and command center tasks are done. Evaluation is in progress with
  mobile regression outstanding. Catalog pricing is in progress under a todo
  parent. Metadata, consistency regression, release checks, MotorMinder scope
  and API, and PBCT audit and content remain open in that record.
- Keep other products outside this pilot. Live validation is pending.
  [Project status](../rysen-labs-dashboard/docs/PROJECT_STATUS.md) reports
  read-only ZimaBoard storage. Server health has not been rechecked.
- No open GitHub issues returned. Local develop matched cached origin/develop
  at d80eb37. Untracked Lunch-Roulette/ and an inaccessible .pytest_cache/
  require isolation or verification before claiming a clean checkout.

### Ordered work and acceptance

| Window | Work | Depends on | Value and acceptance | Effort / risk |
| --- | --- | --- | --- | --- |
| Days 1-2 | A. Establish repeatable baseline | Approval and clean checkout | Verify upstream and run existing local checks. Record exact commands, results and pre-existing failures so regressions can be distinguished. | Small / low |
| Days 3-6 | B. Framework consistency checks | A | Catch broken local links, missing required role files and invalid agent TOML offline. Test valid and broken fixtures, useful diagnostics and failure exit codes. | Medium / medium |
| Days 7-9 | C. Checkpoint and handoff rehearsal | A | Verify existing workflow with temporary repositories and synthetic evidence. Cover pass, failed validation, dirty tree and duplicate handling. Reuse existing tests and fill only coverage gaps. Verify real state stays unchanged. | Medium / medium |
| Days 10-12 | D. Adoption walkthrough | B and C | Update existing guidance and handoff example. Demonstrate resuming from recorded evidence, stopping at approval gates and recovering from a failed check in a local rehearsal. | Small / low |
| Days 13-14 | E. Review and close | All attempted work | Rerun relevant suites, review diffs and reconcile evidence with SHAs. Record blockers, carryover, actual retries and observed usage. Recommend whether to extend autonomy. | Small / low |

Take the first eligible item. C may proceed if B stalls. Reserve closeout time
even if earlier work remains blocked. Defer overlays, release expansion and
lessons indexing. No product features, new services or live infrastructure work.

### Execution agreement

- After approval, use one writer and one task at a time. Reuse prior results
  for unchanged inputs. Allow routine implementation, targeted fixes, tests,
  narrow refactors, self-review and required docs and changelog updates.
- Stop each session at the first of 60 minutes, two validated checkpoints,
  20,000 measured tokens (advisory without telemetry) or 80% of a visible usage allowance. Reserve the last
  ten minutes for reporting. Use time and checkpoint counts if usage is hidden.
  After two unsuccessful repairs per issue, record evidence and skip dependent
  work. No paid usage expansion or credit purchases.
- Follow [Git workflow](GIT_WORKFLOW.md) and the dashboard
  [checkpoint workflow](../rysen-labs-dashboard/docs/CHECKPOINT_WORKFLOW.md).
  Confirm any additional company policy before Git writes. Verify branch and
  upstream, isolate unrelated files, review staged scope, run applicable tests,
  documentation checks and staged whitespace checks. Commit only complete,
  passing work with current-task permission. Push only approved develop to
  origin/develop, never force. Confirm clean status and remote SHA parity.
  Stop on divergence or uncertain validation. Never bypass completion checks.
- Follow [human approval policy](HUMAN_APPROVAL_POLICY.md). Stop for merges,
  releases, publishing, deployments, destructive operations, credentials,
  security or auth changes, major architecture changes, cost or scope expansion.
  New tasks require fresh gated permissions. No sprint writes, inbox submissions,
  scheduling or automatic rollover under this proposal.


### Rolling report

### Sprint 01 closeout

| Task | Acceptance evidence | Commit |
| --- | --- | --- |
| A. Repeatable baseline | Isolated develop matched its upstream. Dashboard baseline passed 80 tests and the repeatable command was recorded. | `e4bd546` |
| B. Framework consistency | Relative inline file links, required role files, and agent TOML pass the offline checker. Two fixtures verify success and actionable failure. | `c715ce9` |
| C. Checkpoint rehearsal | Fixture Git repositories verified failure, recovery, dirty checkout rejection, duplicate handling, and commit identity. Dashboard suite passed 82 tests. | `efaec72` |
| D. Adoption and handoff | The restart, approval, and recovery walkthrough passed three targeted cases. | `610ce31` |
| E. Closeout | Reproduced masked failure, added a guard and regression coverage, reran both suites, and reconciled checkpoint history. | Commit containing this report |

Sessions 1 and 2 each recorded approximately three minutes. Session 3 used
approximately two minutes, bringing recorded execution to about eight minutes.
All three sessions used GPT-6.2 Sol. Reasoning effort, token counts, and allowance telemetry
were unavailable. No additional spending, scheduling, deployment, or live
sprint updates were part of the pilot.

The pilot supports bounded development in an isolated checkout with validated
checkpoints and current-task push permission. Unattended scheduling and
cross-product adoption still need their own rehearsal. Automatic completion
rejects inline sequences that can mask failure. Scripts and external programs
remain responsible for reporting failure through their exit codes. Dashboard
validation requires Windows PowerShell and writable fixture storage and still
reports a Starlette test-client deprecation warning.

### Proposed Autonomous Sprint 02 backlog

| Priority | Work | Acceptance |
| --- | --- | --- |
| 1 | Select one roadmap-approved product and document its baseline | Record the branch, runnable tests, approval gates and one small eligible change. |
| 2 | Rehearse a scheduled dry run | Demonstrate isolated single-run execution, a session cap, duplicate prevention, durable logs and shutdown on missing approval. Configure a live schedule only after separate authorization. |
| 3 | Run one supervised product checkpoint | Rehearse failure recovery and reconcile commit and test evidence before considering unattended product changes. |
| 4 | Evaluate local-model integration offline | Compare a local model with the current workflow on public or synthetic fixtures. Record correctness, latency, hardware requirements, and recovery quality before routing any product work to it. |

Reuse the existing tools and dependencies for the next rehearsal. Sprint 02
requires approval before implementation.

## Autonomous Sprint 02 | Operational Autonomy

Approved framework baseline `5ced15e`. The first two checkpoints cover the
MotorMinder baseline and an offline scheduler fixture. Product changes require
explicit branch authorization. Live scheduling, deployment, live sprint state
writes, and additional spending remain outside the approved scope.

### Sprint 02 final disposition

**AUTONOMOUS EXECUTION SUSPENDED — QUALIFICATION NO-GO.**

All three separately authorized authenticated smoke attempts are consumed.
Resume supervised product development under the existing product approval
and validation rules. Unattended MotorMinder checkpoints and live scheduling
remain suspended. This closeout supersedes the earlier continuation proposals
in the historical notes below.

#### Completed capabilities

| Area | Verified capability and checkpoint |
| --- | --- |
| Framework and product baseline | Sprint 01 baseline `5ced15e` established checkpoint validation, recovery, and evidence handling. `208953e` recorded the MotorMinder baseline. The separately approved README adoption landed in MotorMinder at `df73928`. |
| Scheduling | `780bde3` rehearsed isolated runs, concurrency and duplicate protection, time and checkpoint limits, emergency stop, recovery, and fail-closed behavior using synthetic workers. No live schedule was enabled. |
| Runtime isolation and cleanup | `ac0af32`, `514979f`, `b2a1774`, `675ab29`, `c860988`, `378e94d`, and `6fd0f31` document the transition to official native Codex 0.179.0, the private tmpfs correction, and dedicated UID 999 qualification. Native read-only sandboxing, credential and process metadata denial, cgroup cleanup on timeout, stop, interruption and abrupt launcher termination, and retained task claims were verified. |
| Networking | `42276e2` and `1a30e2e` qualified certificate-verified HTTPS to the two approved provider origins and denied unrelated destinations, direct IP and DNS, alternate proxy use, wrong-UID proxy access, and native tool networking. |
| Authentication and account telemetry | `79751bd` qualified dedicated device sign-in and read-only account metadata. It verified Plus entitlement, `gpt-6-luna`, current allowance windows and reset times, and the reported credit state without sending inference during metadata qualification. |
| Smoke guardrails | `c86d788` set a 45-second model subprocess limit and required numeric input and output telemetry. `dd13c9a` corrected final-response parsing, and `a643272` added the shell compatibility fix and fixed command outcome diagnostics. The runbook records the versioned, root-owned deployments and checksum-bound qualification evidence. |

#### Authenticated smoke results

All three runs used `gpt-6-luna` at low reasoning, exited the model
subprocess with status 0, and completed one turn. The launcher logged
numeric telemetry after checking credential isolation, network restrictions,
and cgroup cleanup. All three failed the exact `RYSEN_SMOKE_OK` response gate.

| Attempt and launcher checkpoint | Response and command result | Input (cached) / output / reasoning tokens | Launcher elapsed time |
| --- | --- | --- | --- |
| 1 — `c86d788` | `result_match=false`; no response or command diagnostic in this version | 36,504 (33,865) / 90 / 0 | Unavailable |
| 2 — `dd13c9a` | `response-mismatch`; no command diagnostic in this version | 48,799 (46,092) / 124 / 0 | 11.997 s |
| 3 — `a643272` | `response-mismatch`; `no-command` | 36,558 (33,888) / 128 / 0 | 9.077 s |

Evidence is operator-local under
`/home/onewingedroth/.local/state/rysen-codex/`. Each directory below contains
`smoke/smoke.json` and its consumed `decoy/smoke-turn.claimed`. Preserve all
three directories and the corresponding launcher versions under
`/usr/local/libexec/rysen-codex/launchers/`.

| Attempt | Evidence directory | Launcher SHA-256 |
| --- | --- | --- |
| 1 | `qualification-Z9pyuU` | `13b9f0d57cf98ef11524bee3760ff33b8c903ca0024daa32718ee2c9e8c0fabc` |
| 2 | `qualification-dd13c9a-zzvELg` | `2f81663d289e315f64fdafbbf91e0be27ef76776b43cee214c01fca21112ebd2` |
| 3 | `qualification-a643272-K6cLyz` | `541265eecc9f2c0c6af3c78446e28484964570365033c6bee088dbb918688bce` |

#### Confirmed defects and remaining blocker

Synthetic events reproduced a false rejection when the original parser saw
commentary before an exact final answer. `dd13c9a` corroborates the native
CLI's final-message output with the final agent event and still checks the
exact fixture token after trimming edge whitespace. The second and third
runs had agreeing final outputs that differed from the fixture token. The
first run's retained evidence cannot establish whether it hit the parser
defect.

The capsule lacked conventional `/bin` shell paths. `a643272` maps `/bin`
to the existing read-only `/usr/bin` mount. A loopback-only synthetic
Responses exchange exercised the pinned CLI command tool with no inference.
It selected `/usr/bin/bash`, read the fixture by relative and absolute
paths from `/work`, and passed workspace write, credential and direct/proxy
network denial checks. The final live run recorded `no-command`, so it
provides no evidence of a shell or fixture-read failure. Why the live model
returned a different answer without a recorded command remains unresolved.
See the [qualification runbook](SCHEDULING_REHEARSAL.md#one-authenticated-synthetic-smoke-test).

#### Reopening prerequisites

1. Use offline, synthetic diagnostics to establish why the live tool path
   may differ from the qualified offline path. Distinguish tool availability
   and command execution from response compliance using only allowlisted
   evidence. Preserve exact-response validation.
2. Obtain explicit approval for any corrective deployment and new
   authenticated attempt. Requalify the installed hash, dedicated sandbox,
   egress and cleanup, and regenerate matching decoy and device evidence.
   Verify current model entitlement, included allowance and zero spendable
   credits before any turn.
3. Require a passing synthetic read-only smoke before proposing unattended
   product work. Separately approve the product branch, write scope,
   validation and stop conditions. Keep scheduling disabled until explicitly
   approved.

```yaml
sprint_update:
  project: rysen-labs-infrastructure
  activity_only: true
  task: operational-autonomy
  checkpoint: sprint-02-closeout
  result: "AUTONOMOUS EXECUTION SUSPENDED — QUALIFICATION NO-GO."
  evidence:
    final_launcher: a643272
    smoke_attempts: 3
    accepted_smoke_attempts: 0
    final_response_result: response-mismatch
    final_command_result: no-command
  recommendation:
    action: "Resume supervised product development and preserve the qualification evidence"
```

### MotorMinder baseline

- MotorMinder uses Oracle APEX and Oracle SQL. The current product direction
  lives in its `docs/PRD.md`. The older roadmap covers core records, maintenance,
  parts, PWA work, reminders and Garage Files. The README still describes
  foundation setup and omits already implemented APEX work.
- Local and remote `develop` matched `467d7db` (owner-scoped access).
  The working directory contains existing Garage Files page and documentation
  edits and untracked 009 migration and validation SQL. Preserve that checkout.
- Validation entry points include the `validation/*_verify_*.sql` scripts in an
  authorized Oracle development schema and the affected-page checks in
  `docs/APEXLANG_WORKFLOW.md`. The stable restore checkpoint is
  `apex/exports/f100_motorminder.sql`. Database and APEX tests were outside this
  read-only baseline. No hosted validation or imports were performed.
- Proposed first task after branch approval: refresh the MotorMinder README
  status and validation pointers using committed sources. Accept when it
  reflects the committed APEX checkpoint, all local links resolve, and the diff
  contains only the README. Use an isolated checkout and `git diff --check`.
  APEX edits, imports, database changes, access changes, and deployment remain
  subject to their existing approval boundaries.

```yaml
sprint_update:
  project: motorminder
  activity_only: true
  task: operational-autonomy
  checkpoint: product-baseline
  result: "Read-only baseline verified"
  evidence:
    commit: 467d7db
    validation: "Local and remote develop agreed; reviewed PRD, roadmap and validation workflow"
  recommendation:
    action: "Authorize an isolated branch for the README status and validation update"
```

### Session handoff

- Product baseline checkpoint `208953e`. The MotorMinder README proposal is
  ready for explicit product branch authorization.
- The second checkpoint validates the [offline scheduling rehearsal](SCHEDULING_REHEARSAL.md).
  Seven framework fixture tests passed, including five scheduling scenarios.
  Recovery preserves task claims, blocks replay, and requires a reviewed retry
  after interruption. The fixture uses a fixed local worker and no model calls.
- This session used GPT-6.2 Sol for approximately six minutes. Reasoning
  effort, session token usage, and account allowance telemetry were unavailable.
  The fixture incurred no model usage. Two checkpoints reach the session limit.
- Next eligible framework work is review of the real host's process-tree and
  credential isolation design. The supervised MotorMinder checkpoint remains
  gated by branch authorization. Use the lowest-cost available coding model
  at low effort for the README task once authorized.

```yaml
sprint_update:
  project: rysen-labs-infrastructure
  activity_only: true
  task: operational-autonomy
  checkpoint: scheduling-fixture
  result: "Offline scheduling controls passed"
  evidence:
    baseline: 5ced15e
    tests: "7 framework tests passed, including 5 scheduler tests"
    tooling: "Installed codex-cli 0.178.0-alpha.5 help verified against official noninteractive guide"
  recommendation:
    action: "Review process-tree containment and obtain product branch authorization"
```

### WSL runner and product adoption

The Ubuntu WSL2 probe passed worker and child cleanup on timeout, STOP and
simulated interruption. The transient systemd unit also terminated a detached
descendant. The probe verified a clean environment allowlist and suppressed
synthetic private output. No model or credentials were used. The
[runner evaluation](SCHEDULING_REHEARSAL.md#ubuntu-wsl-runner-evaluation)
records the remaining isolation, authentication and usage prerequisites.

MotorMinder README changes are authorized on develop in an isolated checkout.
Keep the original Garage Files work untouched. Reconcile the product
checkpoint against its separate Git history.

```yaml
sprint_update:
  project: rysen-labs-infrastructure
  activity_only: true
  task: operational-autonomy
  checkpoint: wsl-runner
  result: "Synthetic Linux runner probes passed"
  evidence:
    validation: "WSL2 process group timeout, STOP and interruption plus detached cgroup child cleanup"
  recommendation:
    action: "Verify dedicated host identity, native CLI and credential boundary before an authenticated smoke test"
```

### Native runner qualification

Ubuntu resolves Windows `codex.exe` through WSL interoperability, with no
native Linux CLI found in the tested locations. Official CLI behavior is
documented in the [runner evaluation](SCHEDULING_REHEARSAL.md#native-cli-qualification).
Linux CLI qualification remains blocked on an approved native binary.
No software was installed and no authenticated calls were made.

The synthetic Bubblewrap and systemd qualification denied four sample
credential paths and emptied the transient cgroup after timeout, STOP and
simulated interruption. See the
[qualification evidence and gates](SCHEDULING_REHEARSAL.md#synthetic-filesystem-and-cgroup-qualification).
Two checkpoints reach the session limit. Next is approval for a pinned native
Linux CLI and verification of a dedicated runner identity. Use the lowest-cost
entitled coding model at low effort for the eventual single smoke test.

```yaml
sprint_update:
  project: rysen-labs-infrastructure
  task: operational-autonomy
  checkpoint: native-runner-qualification
  activity_only: true
  result: "Synthetic containment passed; native Codex and authenticated execution remain gated"
  evidence:
    baseline: ac0af32
    native_cli_check: 1ac516a
    validation: "Three cgroup scenarios passed with four synthetic credential paths denied per scenario"
  recommendation:
    action: "Approve and verify native CLI installation and dedicated identity before a read-only smoke test"
```

### Pinned native install and composed runner gate

Checkpoint `b2a1774` pins official Codex 0.179.0. The native CLI and its
standalone read-only sandbox passed offline checks. The second checkpoint
tested the same binary within the synthetic WSL containment adapter.
All four containment scenarios passed. The strict composed sandbox gate
failed closed and emitted no success evidence. The
[native runner gates](SCHEDULING_REHEARSAL.md#native-runner-gates) are the
resume instructions. No authentication or model calls occurred.

```yaml
sprint_update:
  project: rysen-labs-infrastructure
  task: operational-autonomy
  checkpoint: composed-runner-gate
  activity_only: true
  result: "Native installation and offline containment verified; composed sandbox blocked"
  evidence:
    native_install: b2a1774
    validation: "Four offline containment scenarios passed; strict nested sandbox stopped before success logging"
  recommendation:
    action: "Resolve the nested sandbox failure and verify dedicated host identity before authentication"
```

### WSL isolation blocker resolved in the synthetic runner

The outer filesystem was missing `/tmp`. A private tmpfs fixed the nested
mount failure without changing host settings. The strict fixture verified
read-only workspace access, denial of writes and five synthetic credential
paths, and cgroup cleanup on timeout, STOP, interruption, and abrupt launcher
death. The original claim refused replay. See the
[runner decision and proposed host commands](SCHEDULING_REHEARSAL.md#runner-alternatives).

GO for offline runner qualification. NO-GO for authenticated unattended
execution pending approval of the dedicated host identity, qualification of
the final egress policy, and a separately approved single read-only smoke test.

```yaml
sprint_update:
  project: rysen-labs-infrastructure
  task: operational-autonomy
  checkpoint: nested-sandbox-resolution
  activity_only: true
  result: "Composed offline sandbox passed; authenticated runner still gated"
  evidence:
    baseline: 675ab29
    validation: "Before/after private tmpfs diagnosis; four strict lifecycle scenarios passed, five synthetic credential paths denied per scenario, original claim refused replay"
  recommendation:
    action: "Approve dedicated unprivileged host identity and validate provider-only egress before the one-turn smoke test"
```

### Dedicated runner provisioning handoff

Provisioning was approved. Ubuntu requires interactive sudo authentication
and rejected the reviewed noninteractive `useradd` before any changes.
Read-only verification confirmed that the account, group, private state,
and root-owned executable destination are absent. The pinned binary hash
matched before the attempt. Resume using the
[reviewed commands](SCHEDULING_REHEARSAL.md#approval-required-for-host-identity-and-egress)
in an Ubuntu terminal. After the interactive sudo step, qualify the actual
systemd service under the dedicated UID. The prior namespaced-UID evidence
does not establish provider-only egress or credential isolation for that
service. No authenticated smoke test has been authorized or attempted.

ChatGPT sign-in can use an existing included Codex entitlement without a
separate API key or additional service. Actual entitlement, remaining
allowance, and any usage-based billing must be verified by the account owner
or workspace admin before a model turn. Use device sign-in only if already
permitted for the runner's account.
[Authentication](https://learn.chatgpt.com/docs/auth) and
[Codex plan usage](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan)
document those options.

```yaml
sprint_update:
  project: rysen-labs-infrastructure
  task: operational-autonomy
  checkpoint: dedicated-runner-provisioning
  activity_only: true
  result: "Blocked by interactive Ubuntu sudo"
  evidence:
    baseline: c860988
    validation: "Pinned binary checksum matched; recheck confirmed no runner account, group, or provisioning destinations"
  recommendation:
    action: "Complete approved provisioning at the local sudo prompt, then qualify the dedicated service without model calls"
```

### Dedicated runner offline qualification

The operator provisioned the non-login `rysen-runner` account and verified
that a transient system service ran as UID 999. The pinned root-owned CLI and
mode-0700 runner directories passed provisioning checks. The first service
attempt exposed a probe bug. The runtime directory name was overwritten by a
fixture name. The corrected probe uses the unique unit name consistently.

The strict probe passed all four scenarios under the dedicated UID and the
native read-only sandbox. It denied five synthetic credential paths and
synthetic process metadata. The validated JSONL contained only allowlisted
metadata, and replay was refused on the original claim. No provider route
was enabled in the offline namespace. Provider-only connectivity and tool
network denial with that route present still need qualification.

```yaml
sprint_update:
  project: rysen-labs-infrastructure
  task: operational-autonomy
  checkpoint: dedicated-runner-offline-qualification
  activity_only: true
  result: "Dedicated UID and offline containment qualified"
  evidence:
    baseline: 378e94d
    uid: 999
    validation: "Validated four dedicated lifecycle outcomes, five denied credential paths per scenario, synthetic process metadata denial, allowlisted logging, and replay refusal"
  recommendation:
    action: "Qualify an approved provider-only route and repeat tool network denial before authentication"
```

### Provider-only egress qualification

The [provider-only fixture](SCHEDULING_REHEARSAL.md#provider-only-egress-fixture)
routes anonymous requests through a host-UID-gated CONNECT broker and keeps
the native tool sandbox offline. The unprivileged rehearsal established
certificate-verified HTTPS to both approved origins. It denied unrelated
CONNECT requests, direct IP and DNS, alternate proxy use, and native tool
access to both broker entry points. The existing containment regression
passed all four scenarios. The operator ran the connected fixture under
UID 999. The saved metadata confirms both provider HTTPS statuses and
rejection of a non-runner host UID. The network gate now permits a
separately authorized, synthetic read-only authenticated smoke test. This
does not qualify unattended operation or live scheduling.

```yaml
sprint_update:
  project: rysen-labs-infrastructure
  task: operational-autonomy
  checkpoint: provider-egress-rehearsal
  activity_only: true
  result: "Provider-only anonymous egress qualified under the dedicated UID"
  evidence:
    baseline: 6fd0f31
    validation: "UID 999 anonymous TLS HEAD returned 302 and 405; five CONNECT denials, direct IP and DNS denial, wrong-UID proxy denial, and native tool network denial; four containment scenarios passed"
  recommendation:
    action: "Obtain separate approval for one contained, synthetic read-only smoke test"
```

### Network checkpoint reconciled

Checkpoint `42276e2` matches the saved UID 999 evidence. Both provider
TLS checks and all recorded denial tests passed. Close the offline network
qualification. One authenticated synthetic read-only turn is authorized
conditionally, with a five-minute maximum and zero retries. It has not
started. The dedicated account's included allowance and entitled model
are unconfirmed. The existing egress fixture runs unauthenticated HEAD
requests only. The actual sign-in and model payloads still need a reviewed
operator launch under the same containment, with the final credential
mount checked using synthetic data before sign-in.

NO-GO for an unattended MotorMinder checkpoint until the authenticated
smoke test passes and the product branch, write scope, validation, and
stop conditions are explicitly approved.

Session 1 used GPT-6.2 Sol for approximately three minutes. Reasoning effort
and usage telemetry were unavailable. Two checkpoints reached the session cap.

Session 2 used GPT-6.2 Sol for approximately three minutes. Reasoning effort
and usage telemetry were unavailable. Task C commit `efaec72` verified recovery,
duplicate handling, and dirty checkout rejection with fixture data. It also
closed gaps in commit identity and post-validation workspace checks. A
multi-step validation command still needs to return a failure when any step fails.
Task D records the restart and recovery walkthrough in the
[handoff protocol](AGENT_HANDOFF_PROTOCOL.md). Two checkpoints reach the
session cap. Resume at Task E with the lowest-cost available coding model
at low effort.

Task A complete. A clean isolated checkout and remote develop agreed at
d80eb37. The original checkout contains unrelated untracked work. Resume from
the isolated develop checkout. Tasks A through E are complete.

From the isolated dashboard directory, run the existing environment's Python
with `-m pytest -q -p no:cacheprovider --basetemp <fresh-scratch-path> --tb=line`.
Baseline on Python 3.12.14 was 80 passed with one Starlette deprecation warning.
The first runs exposed a dashboard-relative config path and a Windows temp
permission issue. The corrected command also requires process access for Git
and PowerShell test fixtures. No baseline source repairs were needed.

```yaml
sprint_update:
  project: rysen-labs-infrastructure
  activity_only: true
  task: autonomy-pilot
  checkpoint: E
  result: "Autonomy pilot acceptance checks passed"
  evidence:
    baseline: d80eb37
    baseline_commit: e4bd546
    framework: "Checker passed and 2 fixture tests passed"
    tests: "83 passed, 1 warning in the dashboard suite"
    checkpoint_commit: efaec72
    walkthrough: "Targeted failure, recovery, dirty checkout and duplicate cases passed"
  recommendation:
    action: "Review the proposed Sprint 02 backlog"
```

## Supervised development queue

Use this queue with the [handoff protocol](AGENT_HANDOFF_PROTOCOL.md#resume-supervised-product-work).
This planning record leaves dashboard sprint state and project roadmaps in place.
Priorities favor release dependencies and customer value, then validation effort
and risk. Lower numbers rank first. A task is eligible when every dependency is
done and the hold column is empty. A hold records the remaining approval or
external evidence. Update the row after review and obtain current-task approval
for any gated action before operating on a product.

### Project baselines

- **MotorMinder** — Feature branch codex/mm-007b1-ownership-regression is
  published through `66d26e8`. Its docs/PROJECT_STATUS.md is the product handoff
  and docs/AUTHORIZATION_REGRESSION.md defines the release dependency. The
  read-only Parts report and exports are validated. Independent supervised
  runtime assessment of O2–O10 remains open. Private beta and Parts writes stay
  blocked. Preserve the original checkout and disposable QA.
- **Rip or Vault** — The collector-command-center repository on main shows
  `b745cdc` (portfolio internal build). The legacy sprint record still lists
  `rov-002-f`, `rov-003` and `rov-004`. Compare those entries with current
  decision, portfolio and release evidence before deciding what to execute.
- **PBCT** — Use committed `562b7da` and its docs/PROJECT_STATUS.md and About
  build notes for the Home and About audit. The local branch is ahead and has
  an unrelated modified recovery ZIP. Keep that working copy out of the audit.
- **Lunch Roulette** — Use the clean CodexWorkspaces/LunchRoulette main at
  `1719c70` and docs/restaurant-discovery-architecture.md. Its local
  recommendation and attribution work is in place. Live Places evidence
  requires separate permission. Leave other checkout copies alone.
- **Organize Me** — Use AndroidStudioProjects/OrganizeMe main at `692f170`.
  Filtering, tags, Room migration and photo lifecycle work are present.
  InventoryFilterTest.kt is the starting point for offline regression.
  Android migration and photo smoke evidence are required before distribution.

### Selection and approvals

<!-- supervised-queue:start -->
| ID | Project | State | Priority | Depends on | Hold | Checkpoint and business value |
| --- | --- | --- | --- | --- | --- | --- |
| mm-parts-report | motorminder | done | 10 | - | - | Publish validated read-only Parts visibility through 66d26e8. |
| mm-ownership-runtime | motorminder | open | 10 | - | Separately approved independent supervised assessment and runtime evidence | Resolve O2–O10 before opening sensitive workflows or beta. |
| mm-parts-writes | motorminder | open | 20 | mm-parts-report, mm-ownership-runtime | Separate scope and security approval | Enable lifecycle edits using the existing owner-scoped foundation. |
| mm-private-beta | motorminder | open | 22 | mm-ownership-runtime | Beta readiness review and release approval | Protect owner data before onboarding private beta users. |
| rov-regression-scope | rip-or-vault | open | 30 | - | - | Reconcile current main against rov-002-f and verify which decision and portfolio regression evidence can be reused. Produce one supervised validation checkpoint. |
| rov-mobile-validation | rip-or-vault | open | 31 | rov-regression-scope | Confirm test toolchain and approve any device or shared-service use | Close mobile release gaps before external distribution. |
| rov-catalog-review | rip-or-vault | open | 33 | rov-regression-scope | - | Reconcile rov-003 catalog metadata, pricing evidence and consistency gaps offline. |
| rov-release-review | rip-or-vault | open | 35 | rov-mobile-validation, rov-catalog-review | Confirm release criteria and separately approve publication | Check release candidate readiness under rov-004. |
| pbct-readiness-audit | pbct | open | 40 | - | - | Audit committed Home and About content and navigation against pbct-001 without application imports. |
| pbct-launch-content | pbct | open | 41 | pbct-readiness-audit | - | Prepare pbct-002 launch content from audit findings for operator review. |
| pbct-publish | pbct | open | 42 | pbct-launch-content | Approve launch content, target and publication | Publish the public-facing brand site. |
| lunch-recommendation-regression | lunch-roulette | open | 50 | - | - | Check existing fake-provider cases for permission, no matches, error recovery and attribution. |
| lunch-live-places | lunch-roulette | open | 51 | lunch-recommendation-regression | Operator approval for credentials, provider and billing | Validate real recommendation and attribution behavior. |
| organize-inventory-regression | organize-me | open | 60 | - | - | Exercise offline inventory filtering and tags with existing JVM tests. |
| organize-migration-photo-smoke | organize-me | open | 61 | organize-inventory-regression | Confirm approved isolated Android environment and resource use | Check preservation of inventory and app-owned photos after upgrades. |
| organize-distribution | organize-me | open | 62 | organize-migration-photo-smoke | Separate signing and publication approval | Deliver a release after data integrity validation. |
<!-- supervised-queue:end -->

Run `python3 -B scripts/select_development_checkpoint.py` from the framework
checkout for the next recommendation and an explanation of open holds. It
validates dependency references and cycles, ranks eligible tasks by priority then
ID, and reports when nothing is eligible. It makes no state changes or calls.
The first recommended checkpoint is **Rip or Vault regression scoping**. Read
its current repository guidance and compare the existing internal-build evidence
against `rov-002-f` before proposing changes, device use or publication.
