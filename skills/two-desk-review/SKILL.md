---
name: two-desk-review
description: Review a change at two separate desks. Two fresh subagents read the diff in parallel. The Spec desk checks it against what was asked (missing, extra, looks done but wrong). The Standards desk checks it against the project's coding standards and Fowler's code smells. The findings come back as two tables, and the user picks which to fix. Use when the user says /two-desk-review, "two-desk review", "review this branch", "review against the spec", "did it build what we agreed", or after a feature is built and before a PR. Not for hunting bugs like null paths and races (code-review) or security (security-audit).
---

# Two-desk review

An agent that wrote the code thinks it's fine, because it wrote it. So the review happens at two other desks, each a fresh subagent that never saw the build:

- **Spec desk:** is it the right thing? Checks the diff against what was asked.
- **Standards desk:** is it built right? Checks the diff against the project's standards and the smell baseline.

Each desk only does its own job. A change can follow every standard and build the wrong thing, or build exactly the right thing in a messy way. One verdict across both would let the passing desk hide the failing one, so the desks never get merged or ranked against each other.

Adapted from Matt Pocock's `code-review` skill (github.com/mattpocock/skills, MIT).

## 1. Pin the diff

Use what the user named (a commit, a branch, `main`, `HEAD~3`). If they named nothing, pick in this order and say which one you picked in the report:

1. On a feature branch: everything since it left the default branch (`git diff --merge-base main`, or `master`).
2. On the default branch with uncommitted changes: those changes (`git diff HEAD`).
3. Otherwise: the last commit (`git diff HEAD~1`).

Always add untracked files (`git ls-files --others --exclude-standard`) and list the commits (`git log <base>..HEAD --oneline`).

Check that the base resolves and the diff isn't empty before spawning anything. A bad ref should fail here, not inside two subagents. A diff over about 3,000 lines: say so and offer to review it per commit or per folder.

## 2. Find the spec

The spec is what was agreed, in the words it was agreed in. Look in this order and take the first that fits:

1. **What the user named:** a file, a GitHub issue, a ticket.
2. **Decisions from this session:** a grill-me decision table, an approved plan, a picked concept, the user's own request with the answers they gave.
3. **Files:** a plan or spec under `docs/`, `specs/`, `plans/`, `.scratch/` that matches the branch or feature.
4. **Issue references** in commit messages (`#123`, `Closes #45`): fetch them with `gh issue view`.
5. **Ask** with the AskUserQuestion picker where the spec is. If there is none, skip the Spec desk and the report says "no spec".

Hand the spec to the desk as text you quote, not a summary. A summary already decides what matters.

## 3. Find the standards

Collect every file that says how code should be written in this project: `CLAUDE.md`, `AGENTS.md`, `CODING_STANDARDS.md`, `CONTRIBUTING.md`, `.claude/rules/`, style docs under `docs/`, and the lint config (only to know what tooling already enforces, so the desk skips it).

Add the user's global rules from `~/.claude/CLAUDE.md` and `~/.claude/rules/`, if there are any that touch what the diff changes.

On top of that the desk always gets the smell baseline in `references/smells.md`. Paste it in full: the subagent can't see this skill.

## 4. Send both desks at once

Spawn both subagents in one message, in the foreground, so they run in parallel and neither sees the other. Each prompt is self-contained and ends with: **"Do not invoke any skill or spawn any agent. Do this review yourself."** (Without that line a desk can find this skill again and fan out.)

**Spec desk prompt:**
- The diff commands, the commit list and the repo path.
- The spec text, quoted.
- The brief: "Report (a) requirements the spec asks for that are missing or only partly there, (b) behaviour in the diff nobody asked for, (c) requirements that look done but are built wrong. For each finding quote the spec line and point at the file and line. Under 400 words."

**Standards desk prompt:**
- The diff commands, the commit list and the repo path.
- The list of standards files (with paths), plus the smell baseline pasted in full.
- The brief: "Report (a) every place the diff breaks a documented standard, citing the file and the rule, and (b) any baseline smell you spot, named and pointing at the file and line. Only a broken written rule can be a hard finding. Style read off the existing code, and every smell, is a judgement call, and a written standard overrides a smell. Skip what the linter enforces. Under 400 words."

## 5. Check and report

Desk output is a lead, not proof. Before showing a finding, open the line it cites. Drop findings whose quote or line doesn't exist, and say how many you dropped.

Then show two tables, one per desk, in this shape:

**Spec desk** (against: `<where the spec came from>`)

| # | Finding | Spec line | Where |
|---|---|---|---|
| S1 | Pausing today cancels the packed bag | "I still get that bag" | `billing/pause.ts:42` |

**Standards desk** (against: `<files used>`)

| # | Finding | Rule or smell | Hard or judgement | Where |
|---|---|---|---|---|

Under them, one line per desk: how many findings and the worst one in that desk. Never one winner across both.

## 6. Fix only what the user picks

Ask with the AskUserQuestion picker (multi-select, up to 4 options a question, the most serious first) which findings to fix. Fix only those, then run the project's tests or checks.

Don't rerun the review until it comes back clean. The judgement half finds something new every run and never converges. Fix the cited, picked findings and stop.

If the same kind of finding keeps coming back and a machine could catch it, suggest a check for it (a lint rule, a test, a hook).
