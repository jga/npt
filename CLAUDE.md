# CLAUDE.md — npt orientation

This file is for whoever (human or Claude) picks this project up next. **It is deliberately
thin.** It holds what is true regardless of task, and what Claude must apply on every task.
Everything else lives one link away, and is read when the task touches it.

**Before adding a dated `## ... (YYYY-MM-DD)` section here: don't.** Write a one-line entry in
`CHANGELOG.md` (repo root) instead. See "Maintaining `CLAUDE.md`" in `.claude/conventions.md`.

## What this is

A Copier template for the Claude Code project layer (a thin `CLAUDE.md`, imported convention files
under `.claude/`, a `journal/` directory), plus the bash scripts that apply it: `npt-copier`
(`scripts/new-project.sh`) and `scripts/reinstall-npt-copier.sh`. It is for the owner's own projects,
and the repository is public. Each change has a BQRS plan in `journal/`, and the first one,
[journal/0001_copier_template_repo.md](journal/0001_copier_template_repo.md), is the design.

## How this file is organized

- **`.claude/conventions.md`** (always loaded, imported below) — standing rules: how to cite a
  section, how to maintain this file and the architecture map.
- **`.claude/architecture_map.md`** (always loaded, imported below) — where each capability lives
  in code. Read it before touching code.
- **`.claude/security_privacy.md`** (always loaded, imported by `.claude/conventions.md`) — what
  never goes in a tracked file, and the check to run before a task is finished.
- **`.claude/bqrs.md`** (not imported) — the BQRS plan shape and the BQRS plan-review rule. Read it
  when you write or review a BQRS plan. Skip it when plans come from another tool such as SpecKit.
- **`.claude/docs/bqrs_plan_settings.md`** — where BQRS plans live, how they are numbered, how many
  digits, how their files are named. Read it, and `.claude/bqrs_plan_numbering.md`, when you create a
  BQRS plan. Skip both when another plan tool such as SpecKit writes the plans.
- **`.claude/docs/environment.md`** — setup, dependency pinning, provider quirks. Read when
  touching the environment, or before running a one-off script outside the normal commands.
- **`.claude/docs/known_gaps.md`** — the living "not yet done" list. Read before building near an
  area that might already have a known gap.
- **`CHANGELOG.md`** (repo root, not `journal/CHANGELOG.md`) — one `Unreleased —` line per change,
  appended at the end, each linking to its BQRS plan. A tag does not rewrite the lines. A MAJOR line
  says what `copier update` breaks.
- **`journal/misc/`** — free-form notes. Tracked: nothing private goes here.
- **`journal/private/`** — private notes, ignored by git: hosts, key paths, anything that
  `.claude/security_privacy.md` keeps out of tracked files.

## Commands

- Run tests: `uv run --with copier==9.19.1 --with pytest pytest -q tests`. Copier reads the latest
  tag in a git checkout, so run it on a git-free copy before a release: see
  `.claude/docs/environment.md`.
- Lint (bash): `uvx --from shellcheck-py==0.10.0.1 shellcheck scripts/*.sh`

## Releases (standing preference)

**Never run `git tag`, `git merge` into `main`, or `git push` yourself.** When a release is
warranted, print the block below with the version and message filled in, and stop. A release is
warranted when `git diff --stat $(git describe --tags --abbrev=0) -- template copier.yml scripts`
is not empty. `CHANGELOG.md` cannot tell you: a tag never relabels its `Unreleased —` lines. Say it
in one line after you finish such a change, with the version you propose.

- **Version:** MAJOR if a line says MAJOR (a `copier update` breaks), MINOR for a new file,
  question or behaviour, PATCH for a fix or docs only.
- **Message:** `vX.Y.Z - ` and what changed, then `Plan NNNN in journal/.` Start a MAJOR message with
  `MAJOR:` and say what `copier update` needs first. Tags are annotated and signed.
- **Before the block:** the work is committed on `dev`, and the full suite has passed on a git-free
  copy.

```bash
git switch main && git merge --ff-only dev
git tag -s vX.Y.Z -m "vX.Y.Z - <message>"
git verify-tag vX.Y.Z && git push origin main dev vX.Y.Z
git switch dev
bash scripts/reinstall-npt-copier.sh vX.Y.Z   # only if scripts/new-project.sh changed
```

@.claude/conventions.md
@.claude/architecture_map.md
