# Subagent briefs

Start the ones that apply in one message (`general-purpose` agents, they need Bash and curl). Fill in the angle brackets from step 1. Each brief must carry the safety rules, because the agent knows only what it is given.

## Shared rules (paste into every brief)

READ-ONLY. Do not deploy, commit, write to any database, change config, submit forms, or POST to lead, contact or message endpoints (they alert real people). Do not call paid AI endpoints with valid-looking requests; an empty or malformed request that must be refused is fine. GET, HEAD and OPTIONS only, a handful per URL, no load tests. Never print a secret or token value: name the type and location, at most the first 4 characters. Redact tokens in command output. Verify every claim and mark anything unverified as such. Use `references/checklist.md` of the security-audit skill for what each point means: <path to the skill>/references/checklist.md.

Return: a compact table `point | verdict (OK / RISK / FAIL) | evidence (file:line or URL + header) | one-line fix`, then the top 5 problems ranked, then a "Not verified" list.

## 1. Backend

Security audit of the backend of <project>: <stack, project ids, regions, function names, repo path, which branch or working tree is live>. Points 1, 2, 3, 4, 5, 6, 8, 9, 11, 12, 15, 16. Read the live rules and config, not only the repo files, and diff them. Test unauthenticated reads of sensitive paths and unauthenticated calls to each HTTPS endpoint (status codes and CORS headers only). Run `npm audit --omit=dev`. List deployed functions with runtimes and flag any not in the source.

## 2. Websites

Passive security audit of the live sites of <project>: <hosts, including custom domain, platform hosts like web.app / vercel.app, www, preview links; source folder each deploys from; hidden pages>. Points 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12 (third-party scripts and SRI), 13, 14. Check that the live files match the source. curl -sI every host for headers and the http to https redirect.

## 3. App and git history

Security audit of the <iOS app / extension / bot> of <project> and its git repo at <path> (remote <url>). Points 1, 2, 3, 4, 6, 7, 11, 12, 13, 16, 17. Find every hidden, debug or tester entry point and say whether it ships in release builds. Scan the full history of all branches for secrets and personal data, and check `.gitignore` coverage.
