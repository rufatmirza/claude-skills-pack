---
name: security-audit
description: Security audit of one of the user's projects against an 18-point checklist for vibe-coded apps and sites (API keys, env vars, admin routes, auth, own data only, form sanitising, XSS, rate limiting, CORS, security headers, debug mode, dependencies, leftovers, exposed files, database rules, password hashing, git secrets, full audit). Checks the code, the live sites and backend, and the git history read-only, gives one table, then fixes the top 4 after a yes and deploys only on a second yes. Use when the user says /security-audit, "security audit", "check the security of X", "is my app/site safe", "make sure it can't get hacked", or "audit all my projects". Not for reviewing a diff or PR for bugs (code-review, security-review).
---

# Security audit

One project at a time: find every surface, check it read-only against the 18 points, show one table, fix the worst four after the user says yes. Only audit projects the user owns or is allowed to test.

## Which project

- `/security-audit` with no argument: the project of the current folder.
- `/security-audit <name>`: find that project's folder. If it is not clear which one is meant, ask. Work from the project's folder and read its `CLAUDE.md` first, if it has one.
- `/security-audit all`: ask which folders to include, live projects first. Run them one after another, not all at once. Each gets its own report; at the end show one summary table (project, ❌ count, ⚠️ count, worst problem) and ask which project to fix first.

## Rules that keep the audit safe

The audit phase changes nothing. That is what lets it run without asking.

- **Read-only.** GET, HEAD and OPTIONS against live sites and APIs, a handful per URL. Never submit a form, never POST to a lead or contact endpoint (it sends real messages to real people), never send a valid-looking request to a paid AI endpoint, no load tests.
- **Never show a secret.** Not in chat, not in the report, not in a commit. Name the type and the place, at most the first 4 characters. When a command touches a token, pipe its output through a redaction such as `sed -E 's/ya29\.[A-Za-z0-9._-]+/<token>/g'`, and never name a variable `URL` in Node (it shadows the global, and the error can print the token).
- **Live config beats the repo.** Firebase rules, storage rules and function settings can differ from the files. Read the live ones (see `references/checklist.md`, point 15) before judging.
- **Memory first.** Read the project's memory notes and `CLAUDE.md` for what is live, which branch deploys, and known traps. Projects often have several worktrees; find the one the live site deploys from.

## Steps

1. **Map the surfaces.** App (iOS, web app, extension, bot), backend (Firebase, Vercel functions, Supabase, servers), live websites and every host they answer on, preview links, the git remote. Note what is live and from which branch.
2. **Audit in parallel.** Start up to three subagents in one message, with the briefs in `references/agent-briefs.md`: backend, websites, app plus git history. Skip a brief when the project has no such surface. Wait for all of them.
3. **Check what they claim.** A subagent's report is not proof. Re-check anything marked ❌ that would be embarrassing to get wrong, and never repeat a secret value from their reports.
4. **One table.** Write `reports/security-audit-YYYY-MM-DD.md` in the project (or `docs/` if there is no `reports/`; make sure it is gitignored or untracked if it names sensitive paths) with the format in `references/report-template.md`. In chat: the same table, the top problem in one line, the user's own steps if any, the link to the file. Nothing else.
5. **Ask.** With the next-step box or the option picker: "Fix the top 4?" (Yes / only the most urgent).
6. **Fix (after a yes).** Code changes only: tests for every fix, run the project's test suite and the emulator when there is one, build the app if app code changed. Think about people who use it today before tightening anything: allowed testers, old app versions in the store, subscribers. For example, a new limit on guessing codes can lock out a real user whose phone still holds an old code.
7. **Deploy (after a second yes).** Diff live against the repo first (rules especially) and deploy only the named parts (`firebase deploy --only database`, `--only functions:a,functions:b`, `--non-interactive`, long deploys with `nohup`). Then check live: a stranger is refused, the real users still get in, nothing that worked before broke. Remove test data you created.
8. **Leave notes.** Update the report with a "Fixes" section, save deploy traps to the project's memory, mention which app changes need a new store build, and offer to commit. Give the user their own steps (console switches, store settings, codes to hand out) as numbered steps with links.

## Output style

Tables, not paragraphs. ✅ fine · ⚠️ risk · ❌ fix. Short "What's wrong" cells in plain words, a "Who" column (Claude, or the user and where). No dashes as punctuation.
