# Report format

File: `reports/security-audit-YYYY-MM-DD.md` in the project. Columns are the project's surfaces (drop the ones it does not have, for example a static site has only "Sites").

```markdown
# <Project> security audit, YYYY-MM-DD

Scope: <surfaces and hosts>. Read-only: nothing was deployed, written or sent. Secret values are not written here.

✅ fine · ⚠️ risk · ❌ fix

| # | Point | App | Backend | Sites | What's wrong | Fix | Who |
|---|---|---|---|---|---|---|---|
| 1 | Hide API keys | ✅ | ✅ | ✅ | ... | ... | Me / You (where) |
...
| 18 | Full security audit | | | | This file. | – | – |

## Top 5

1. <the most urgent, in plain words, with why it matters>
...

Not verified live (on purpose, to avoid writes or cost): <list>.
```

After fixes, append:

```markdown
## Fixes for the top 4 (YYYY-MM-DD, <branch>, deployed / not deployed)

| Fix | What changed | Tests |
|---|---|---|

Deploy order (each step needs the user's yes): ...
```

For `/security-audit all`, the chat summary is:

| Project | ❌ | ⚠️ | Worst problem | Report |
|---|---|---|---|---|
