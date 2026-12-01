---
status: done
status_changed: 2026-12-01
type: plan
next: Implemented 2026-12-01 in the working tree, not committed. Owner commits and tags, MINOR (see the implementation notes of 0007 about tags).
---

# Make the tests ignore the developer's git config

## Summary

6 of the 60 tests fail on a machine whose global git config has `tag.gpgsign = true`. The failure
is `fatal: no tag message?`. The tests did not set that option, and they cannot see it. The same
6 tests pass on a machine with no such setting, so a pass or a fail says something about the
developer's config, not about the template.

The fix is an autouse pytest fixture that sets `GIT_CONFIG_GLOBAL` to `os.devnull` and
`GIT_CONFIG_NOSYSTEM` to `1`. Every git process that a test starts, directly or through Copier or
the script, then ignores the user's config. The fixture goes in a new `tests/conftest.py`. Two
small tests check that the isolation is in force.

The change touches `tests/`, one sentence in `README.md`, and the name of one CI step. Nothing in
`template/`, `scripts/` or `copier.yml` changes.

This is plan 2 of 7 that come from `journal/misc/npt_handoff_non_python.md` (written 2026-11-30
from the `hostess` repo, against npt `889d1e2`). That note is the source. This plan repeats the
facts it needs. In this plan "handoff P7" means item P7 of that note. It does not mean test P1 to
P3 of plan 0004.

## Motivation

Observed 2026-12-01 on commit `2b179ba`, Copier 9.19.1, git 2.34.1. The global config of this
machine sets `tag.gpgsign = true`.

- **Observed:** 6 failed, 54 passed. The failing tests are `test_t2_update_changes_conventions_and_keeps_claude_md`,
  `test_t2_negative_control_skip_if_exists_file_changed_in_template`, `test_p2_edit_survives_update`,
  `test_p2_negative_control_without_the_skip_entry_the_check_fails`,
  `test_p3_older_project_gains_the_files` and
  `test_p3_negative_control_a_template_without_the_files_adds_nothing`.
- **Expected:** 60 passed.
- **Cause:** the helpers `_git_template` (T2) and the P2 and P3 helpers run `git tag v0.1.0`. A
  signed tag needs a message. The call gives none, so git exits 128 with `no tag message?`. The
  tests call git through the `git()` helper (line 97). That helper sets `user.name` and
  `user.email` with `-c`, and nothing else.
- **Ruled out:** the template, the script, and Copier. With `GIT_CONFIG_GLOBAL=/dev/null` the
  same commit gives 60 passed.

The handoff names two fixes: set `GIT_CONFIG_GLOBAL=/dev/null` in the test `run` helper, or use
`git tag --no-sign`. I measured both, and two more, against a hostile global config. The config
sets `tag.gpgsign`, `commit.gpgsign` (with `gpg.program = /bin/false`), `init.defaultBranch`,
`user.useConfigOnly` and `protocol.file.allow = never`. Failures out of 60:

| Candidate | Hostile config | This machine's config |
|---|---|---|
| None (commit `2b179ba`) | 31 | 6 |
| `git tag --no-sign` on the 7 `git tag` calls | 31 | 0 |
| `-c tag.gpgsign=false -c commit.gpgsign=false` in `git()` | 29 | not run |
| Autouse fixture: `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_NOSYSTEM` | 0 | 0 |

Each hostile setting alone, on the unchanged tests:

| Setting | Failures out of 60 |
|---|---|
| `tag.gpgsign = true` | 6 |
| `commit.gpgsign = true` | 18 |
| `protocol.file.allow = never` | 29 |
| `init.defaultBranch = trunk` | 0 |
| `user.useConfigOnly = true` | 0 |

With the `git()` change from the third row, and only `commit.gpgsign = true` (with
`gpg.program = /bin/false`) set, 60 of 60 pass. The T2, P2 and P3 tests run `copier update`, so
Copier's own git calls are not affected by `commit.gpgsign`.

`commit.gpgsign` and `protocol.file.allow` are rarer than `tag.gpgsign`. They show the same
dependence. The tests read the developer's config in places that the tests do not list.

## Scope

In scope:

- `tests/conftest.py` (new): the autouse fixture.
- `tests/test_generate.py`: tests G1 (two tests).
- `README.md`: one sentence in "Develop".
- `.github/workflows/test.yml`: the name of the test step, which lists test IDs.

Not in scope:

- Any change to `template/`, `scripts/` or `copier.yml`. No `CHANGELOG.md` line, because no file
  in `template/` or `scripts/` changes.
- A test that runs the script under a user's signing config. The script makes no commit and no
  tag (see Blockers).
- The new tests of plan 0005. They pass with and without the fixture.
- Pinning the git version in CI.

## Options considered

1. **`git tag --no-sign` on the 7 `git tag` calls.** Rejected. It fixes this machine only. Under
   the hostile config 31 tests still fail.
2. **`-c tag.gpgsign=false -c commit.gpgsign=false` in the `git()` helper.** Rejected. It covers
   only the calls that go through `git()`. Copier and the script start git themselves. 29 tests
   still fail under the hostile config.
3. **Set `GIT_CONFIG_GLOBAL` in the `run()` helper.** Rejected. `script()` (line 409) and
   `run_remove_empty_readmes` (line 655) call `subprocess.run` directly, so they would miss it.
4. **An autouse fixture that sets the variables in the test process.** Chosen. Every child process
   inherits them, whichever helper starts it.
5. **A temp `HOME` per test.** Rejected. `uv` and `uvx` keep their cache under `HOME`, so each test
   would download Copier again.

## Design

Four changes.

**Change 1.** New file `tests/conftest.py`. It ran in a scratch clone, and the full suite passed
(60 of 60, hostile config and this machine's config):

```python
"""Shared pytest setup for the npt tests."""
import os

import pytest


@pytest.fixture(autouse=True)
def isolated_git_config(monkeypatch):
    """Ignore the developer's global and system git config in every test and subprocess."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
```

`GIT_CONFIG_GLOBAL` makes git skip both `~/.gitconfig` and `$XDG_CONFIG_HOME/git/config`. The
tests ran on git 2.34.1. The git 2.32.0 release notes say they "introduce GIT_CONFIG_GLOBAL to
override the per-user configuration in $HOME/.gitconfig" (read 2026-12-01 at
`https://raw.githubusercontent.com/git/git/v2.32.0/Documentation/RelNotes/2.32.0.txt`). Git before
2.32 therefore has no such variable. I did not run an older git, so I did not observe that it
ignores the variable without a message (Q4 covers the case).

**Change 2.** In `tests/test_generate.py`, add this block at the end. Its test IDs are `G1`. The
IDs `T`, `N`, `P` and (plan 0005) `U` are in use:

```python
# --- plan 0006: the tests ignore the developer's git config, test G1 --------------------------

HOSTILE_GIT_CONFIG = "[tag]\n\tgpgsign = true\n[commit]\n\tgpgsign = true\n"


def effective_git_config(cwd: Path, env=None):
    """The git settings a subprocess sees, outside any repository."""
    return subprocess.run(
        ["git", "config", "--list", "--show-origin"],
        cwd=cwd, env=env, capture_output=True, text=True,
    )


def test_g1_subprocesses_see_no_global_or_system_git_config(tmp_path):
    result = effective_git_config(tmp_path)
    assert (result.returncode, result.stdout) == (0, "")


def test_g1_negative_control_a_global_config_is_seen_when_isolation_is_off(tmp_path):
    hostile = tmp_path / "hostile.gitconfig"
    hostile.write_text(HOSTILE_GIT_CONFIG)
    env = {**os.environ, "GIT_CONFIG_GLOBAL": str(hostile)}
    assert "tag.gpgsign=true" in effective_git_config(tmp_path, env).stdout
```

Both tests passed with the fixture. With the fixture file removed and the hostile config in the
outer environment, `test_g1_subprocesses_see_no_global_or_system_git_config` failed.

**Change 3.** In `README.md`, "Develop", after the paragraph about `tests/test_generate.py`, add:
"The tests ignore your global and system git config (they set `GIT_CONFIG_GLOBAL` and
`GIT_CONFIG_NOSYSTEM`). This needs a git that reads those variables (the suite ran on git 2.34.1)."

**Change 4.** In `.github/workflows/test.yml`, the step name lists test IDs. Add `G1` to it. CI has
no git config, so the step behaves as before.

## Verification

| ID | Check | Negative control |
|---|---|---|
| V1 | The full suite passes with this machine's config: 62 tests (60 plus the two G1 tests). | The same run on `2b179ba`: 6 failed. |
| V2 | The full suite passes with `GIT_CONFIG_GLOBAL` set to a config that sets `tag.gpgsign`, `commit.gpgsign`, `init.defaultBranch`, `user.useConfigOnly` and `protocol.file.allow = never`, in the outer shell. The fixture overrides the variable. | The same run on `2b179ba`: 31 failed. |
| V3 | G1 passes with this machine's config, and with the hostile config in the outer shell. | G1 with `tests/conftest.py` moved away, hostile config in the outer shell: it fails. Observed 2026-12-01. The second G1 test shows that a config is visible when the isolation is off. |
| V4 | `grep -n "G1" .github/workflows/test.yml` finds the new ID. | — |

V1 and V2 for the fixture ran 2026-12-01 in a scratch clone (60 of 60 each). G1 ran in the same
clone. The G1 tests do not show that the isolation works on a machine with an empty config. V2
does.

## Blockers

No blockers. A wrong answer here does not make a system quietly incorrect, for three reasons.

- **The isolation hides no user-facing failure.** The script makes no commit and no tag.
  `copier update` also ran under `commit.gpgsign = true`: with only the helper's own git calls
  unsigned, the T2, P2 and P3 tests passed (60 of 60, see the line after the second table in
  Motivation). Signing does not affect Copier. `protocol.file.allow = never` stops a
  clone of a local path. Users clone `https://github.com/jga/npt.git`.
- **A failed isolation is loud.** If the variable is ignored, a developer with a signing config
  sees the same `no tag message?` failure as today, and G1 fails with its own message. Nothing
  passes by mistake.
- **A fixture that sets nothing is caught.** V3 removes the fixture and G1 fails.

## Questions

### Q1 — Which mechanism

Four candidates are in Motivation. Only the autouse fixture gave 0 failures under the hostile
config. `git tag --no-sign` is a one-line change per call and fixes this machine.

**Decision (owner, 2026-12-01).** Use an autouse fixture that sets `GIT_CONFIG_GLOBAL` to `os.devnull`. It
reaches every git process that a test starts, whichever helper starts it, and 0 of 60 tests fail
under the hostile config. `git tag --no-sign` fixes only the one setting seen on this machine.

### Q2 — Where the fixture lives

The fixture can sit in `tests/conftest.py` (a new file) or in `tests/test_generate.py` next to the
helpers. All tests are in one file today.

**Decision (owner, 2026-12-01).** Put it in `tests/conftest.py`. A second test file would then get the isolation
with no extra step. A fixture placed in `test_generate.py` covers only that file, and a new file
would fail on a signing config again.

### Q3 — Also set GIT_CONFIG_NOSYSTEM

The handoff sets only the global variable. A machine-wide `/etc/gitconfig` can hold the same
settings (managed machines, CI images). This machine has no such file, so the effect of
`GIT_CONFIG_NOSYSTEM` was not observed here. The only known cost is that a system `safe.directory`
entry is lost. Every repository in the tests is created by the user who runs them.

**Decision (owner, 2026-12-01).** Set `GIT_CONFIG_NOSYSTEM=1` as well. A system-level `tag.gpgsign` would
otherwise reproduce this defect. The suite passed 60 of 60 with both variables set (no
`/etc/gitconfig` on this machine, so this shows no breakage and no benefit).

### Q4 — Add the G1 guard tests

The suite already fails loudly when the isolation is off and the developer's config signs tags.
The failure reads `no tag message?`, and does not say why. On a machine with an empty config, G1
passes with or without the fixture, so it proves nothing there.

**Decision (owner, 2026-12-01).** Add the two G1 tests. When the isolation is off, they fail with a clear
assertion that lists the settings git sees. This covers an older git that ignores
`GIT_CONFIG_GLOBAL` (not run here, see Change 1). The cost is two tests and about 15 lines. State the limit in the plan: G1
does not show anything on a machine with an empty config, and V2 is the real check.

## Recommendations

In priority order. Each entry is a copy of the solution in its item.

#### Q1 — Which mechanism

**Decision (owner, 2026-12-01).** Use an autouse fixture that sets `GIT_CONFIG_GLOBAL` to `os.devnull`. It
reaches every git process that a test starts, whichever helper starts it, and 0 of 60 tests fail
under the hostile config. `git tag --no-sign` fixes only the one setting seen on this machine.

#### Q2 — Where the fixture lives

**Decision (owner, 2026-12-01).** Put it in `tests/conftest.py`. A second test file would then get the isolation
with no extra step. A fixture placed in `test_generate.py` covers only that file, and a new file
would fail on a signing config again.

#### Q3 — Also set GIT_CONFIG_NOSYSTEM

**Decision (owner, 2026-12-01).** Set `GIT_CONFIG_NOSYSTEM=1` as well. A system-level `tag.gpgsign` would
otherwise reproduce this defect. The suite passed 60 of 60 with both variables set (no
`/etc/gitconfig` on this machine, so this shows no breakage and no benefit).

#### Q4 — Add the G1 guard tests

**Decision (owner, 2026-12-01).** Add the two G1 tests. When the isolation is off, they fail with a clear
assertion that lists the settings git sees. This covers an older git that ignores
`GIT_CONFIG_GLOBAL` (not run here, see Change 1). The cost is two tests and about 15 lines. State the limit in the plan: G1
does not show anything on a machine with an empty config, and V2 is the real check.

## Sequencing

1. This plan has no dependency on plan 0005. Either can land first. The 11 tests of plan 0005 pass
   with and without the fixture.
2. Land the fixture, G1, the README sentence and the CI step name in one commit. The README states
   what the fixture does.
3. Land this plan before plans 0007 to 0011. Each of them adds tests, and a developer with a
   signing config then sees their failures as their own, not as the 6 old ones.
4. If plan 0005 lands first, the count in V1 is 73 (60, 11 and 2). The CI step name then lists
   `U1 to U4` and `G1`. Whichever plan lands second edits the same line.

## Implementation notes (2026-12-01)

- `tests/conftest.py` holds the fixture, G1 is at the end of the test file, the README has the
  sentence, and the CI step name lists G1.
- Suite at that point: 73 passed. It passed with this machine's own git config (`tag.gpgsign = true`),
  with no environment variable set, and with a hostile outer `GIT_CONFIG_GLOBAL`.
