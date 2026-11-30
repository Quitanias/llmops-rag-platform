# 0004. Keeping secrets out of git

- Status: Accepted
- Date: 2026-11-28
- Deciders: Andreia Valente

## Context

`.env` is tracked. Commit `4540a13` ("Add configurable LLM provider switching",
2026-07-15) added it with a Portuguese comment, a provider choice and
`GROQ_API_KEY=xxx`, and deleted `.gitignore`/`.dockerignore` in the same change, so
nothing is ignored and `__pycache__/*.pyc` and `vector_db/` are tracked.

**What the history shows.** `git log --all --oneline -- .env` returns exactly one
commit, `4540a13`; its patch adds the file, and the only key material it adds is the
literal `xxx`. No other commit, branch or tag touches it. So a placeholder was
committed, a real key was left in the working tree of a tracked file, and the real
key never entered a commit as far as `git` can see. No leak is claimed here, and none
is provable from the object database.

The working tree holds the rest: `git status` reports ` M .env`, replacing the
placeholder with a real-looking Groq key (`gsk_` prefix, 56 characters), uncommitted.
This is a near miss, not a non-event: a tracked file is one `git add -A` away from
publishing its contents, and a working-tree file is readable by editors, backups and
`docker build`, which sends the whole context because `.dockerignore` is gone.

## Decision

1. `git rm --cached .env` — untrack the file, keep the local copy.
2. Add a `.gitignore` covering `.env`, `.env.*` (with `!.env.example`),
   `__pycache__/`, `*.py[cod]`, `.venv/`, `venv/`, `.pytest_cache/` and `vector_db/`.
3. Ship `.env.example` with the provider switch and an obvious placeholder, and
   point the README configuration section at it.
4. Treat any real key that ever appears in a commit as compromised and rotate it,
   however brief the exposure looks.
5. Rotate the current working-tree key once it is untracked: history does not force
   it — the committed value is `xxx` — but the key sat in a tracked file.

## Consequences

### Positive

- New clones get a template that cannot accidentally hold a real credential.
- `git status` stops reporting a secret-bearing file as a normal modification.
- Restoring the ignore rules stops compiled `.pyc` files from being committed.

### Negative

- Untracking does not erase history: `4540a13` still contains `.env` with the
  placeholder; purging it needs a rewrite, not worth three characters.
- Every developer needs a local `.env` or equivalent variables; forgetting produces
  `ValueError` from `config.py` at startup — correct but abrupt.
- Rotation is a manual, easily-skipped step that nothing enforces.

### Neutral

- `.env` never reached a layer: the `Dockerfile` copies files by name and
  `.dockerignore` excludes `.env` — a copy list and an ignore file, not a secret store.

## Alternatives considered

- **Keep `.env` tracked with placeholders only.** Relies on everyone remembering to
  revert before committing — exactly the failure mode observed here.
- **No `.env`; export variables in the shell.** Works, but makes local setup a
  ritual and hides the required variable names from the repository.
- **A secrets manager or CI secrets.** The right production answer for a deployed
  service, but no substitute for untracking the file.

## References

- `.env`
- `.gitignore`
- `.env.example`
- `config.py`
- `README.md`
