# Agent Handoff Protocol

A handoff transfers responsibility between roles without losing context.

Use [HANDOFF.template.md](../templates/HANDOFF.template.md) for reusable handoff records.

## Required Fields

- Source role.
- Destination role.
- Task summary.
- Decisions already made.
- Files changed.
- Files allowed to change.
- Files not to change.
- Contracts or interfaces.
- Validation completed.
- Human approval status.
- Human approval boundaries.
- Known risks.
- Open questions.
- Acceptance criteria.
- Recommended next action.

## Rules

- State ownership clearly.
- Identify files the destination role may change.
- Identify files the destination role must not change.
- State whether explicit human approval has been granted for any gated action.
- Preserve approval boundaries even when work is passed between agents.
- Preserve contract details instead of relying on memory.
- Escalate unclear, risky, or production-impacting decisions to the human developer.
- A handoff does not itself grant approval for gated actions. See [HUMAN_APPROVAL_POLICY.md](HUMAN_APPROVAL_POLICY.md).

## Resume supervised product work

1. Run `python3 -B scripts/select_development_checkpoint.py` and read the
   [supervised development queue](FRAMEWORK_ROADMAP.md#supervised-development-queue).
   Confirm the selected project's canonical checkout, baseline and product handoff.
2. Reuse validation for unchanged inputs. Check current authority before any
   gated action. If evidence or approval is missing, record the hold in the
   roadmap and continue with independent work.
3. At closeout, update the existing product handoff and change the roadmap row
   only when evidence supports it. Keep a supervised recommendation and its
   dependencies separate from calculated sprint progress.

## Resume an autonomous checkpoint

1. Read the current roadmap entry and latest handoff. Confirm the recorded
   commit and target branch in an isolated checkout before editing. Reuse
   recorded validation for unchanged inputs.
2. Select the next eligible task. Check current-task authorization before
   Git writes, applying sprint evidence, or taking another gated action.
   Record any decision needed and continue with eligible independent work.
3. If validation fails, capture the command, failure, and affected scope.
   Correct the underlying issue and rerun the check against the intended
   clean commit. Keep unowned files intact. After the agreed retry limit,
   record the blocker and stop dependent work.
4. Save the last verified commit, validation results, next task, and session
   details in the existing sprint report. Use the
   [handoff template](../templates/HANDOFF.template.md) when a separate
   handoff is needed.

### Recovery example

The dashboard regression suite uses temporary project repositories, local
bare remotes, and fixture sprint data. From the dashboard directory, run
`python -m pytest -q tests/test_checkpoint_ps1.py -p no:cacheprovider`
with the dashboard environment. If Windows temp permissions interfere, add
`--basetemp <fresh-scratch-path>`.

In the failure and recovery test, validation exits with code 7. The fixture
keeps zero completed points and receives no pending or processed evidence.
The corrected command succeeds on the same commit and records one completion.
The duplicate test reruns successful evidence and still reports one completion.
The next session can reuse that evidence for an unchanged checkpoint script.
Applying the workflow to live sprint data requires separate authorization.
