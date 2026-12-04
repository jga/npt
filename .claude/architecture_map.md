# Architecture map

Where each capability lives in code. Read on nearly every task. Update it in the same task that
creates or deletes a file under `./` (see `.claude/conventions.md`). One row covers a directory.

| Area | Code | Notes |
|---|---|---|
| The template | `template/` | What `copier copy` renders into a project. Files ending in `.jinja` are rendered. Plans 0001, 0004, 0008, 0012, 0014. |
| Copier config | `copier.yml` | Questions, `_skip_if_exists`, `_exclude`, the closing message. A file in `_skip_if_exists` never changes on `copier update`. |
| Bootstrap script | `scripts/new-project.sh` | Installed as `npt-copier`. Runs Copier, then `uv init` for Python answers. Plans 0002, 0005, 0014. |
| Reinstall script | `scripts/reinstall-npt-copier.sh` | Replaces the installed `npt-copier` from a signed semver tag. Plan 0013. |
| Tests | `tests/` | One file. Test IDs (T, N, P, U, G, L, O, D, C, M, R, I, E) name the plan that added them. Git config is isolated (plan 0006). |
| CI | `.github/workflows/test.yml` | Runs the suite and a secret scan. The test step name lists the test IDs: add new ones. |
| Release docs | `README.md`, `CHANGELOG.md`, `SECURITY.md` | The README gives the update steps and the threat model. |
| BQRS plans | `journal/` | One file per plan. `journal/misc/` holds handoff notes. |
