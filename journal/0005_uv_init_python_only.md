---
status: done
status_changed: 2026-12-01
type: plan
next: Implemented 2026-12-01 in the working tree, not committed. Owner commits and tags, MINOR (see the implementation notes of 0007 about tags).
---

# Run uv init only for Python answers

## Summary

`scripts/new-project.sh` runs `uv init` for every project. It never reads the `language` answer.
A project with `language: other` or `language: typescript` gets `pyproject.toml`, `.python-version`
and `src/<name>/__init__.py`.

The fix reads the `language` answer from `.copier-answers.yml` after Copier runs. It runs `uv init`
only when the answer contains `python`. For every other answer it skips `uv init` and runs
`git init` itself, because `uv init` is the only step that made the repository.

The change is one function and one branch in the script, eleven tests, and text changes in
`README.md`, `copier.yml` and `CHANGELOG.md`. Nothing in `template/` changes.

This is plan 1 of 7 that come from `journal/misc/npt_handoff_non_python.md` (written 2026-11-30 from
the `hostess` repo, against npt `889d1e2`). That note is the source. This plan repeats the facts it
needs. In this plan "handoff P1" means item P1 of that note. It does not mean test P1 of plan 0004.

## Motivation

Observed 2026-12-01 with `uv` 0.12.23, in scratch clones of this repo at `2b179ba`. The script ran
once per answer, with `--data language=<answer>`:

| `language` | `uv init` ran | `pyproject.toml` | `.python-version` | `src/` | `.git` |
|---|---|---|---|---|---|
| `python` | yes | yes | yes | `src/<name>/` | yes |
| `python+typescript` | yes | yes | yes | `src/<name>/` | yes |
| `typescript` | yes | yes | yes | `src/<name>/` | yes |
| `other` | yes | yes | yes | `src/<name>/` | yes |

- **Observed:** for `other`, `pyproject.toml` holds `[project.scripts] other = "other:main"` and a
  `uv_build` build system. `src/other/__init__.py` defines `main()` and prints a greeting.
- **Expected:** no Python files for `typescript` and `other`.
- **Cause:** `main` in the script tests only `[[ -e pyproject.toml ]]`. Then it runs `uv init`.
- **Ruled out:** the Copier template. `find template -iname 'pyproject*'` finds nothing, and
  `.gitignore.jinja` and `CLAUDE.md.jinja` already use `language`.

`src/<name>` is also the path where a bash command named `<name>` would go. For a bash project the
generated directory is in the way.

The tests never ran the script with a non-Python answer. N1 to N9 use the default, `python`. That
is why the defect passed.

`README.md` says the script "runs `uv init` for you", and tells JS and TS users to follow the
by-hand steps. The script accepts `typescript` and runs `uv init` anyway.

## Scope

In scope:

- `scripts/new-project.sh`: one new function, one changed branch.
- `tests/test_generate.py`: tests U1 to U4, with negative controls.
- `README.md`: the lines that say the script runs `uv init` for every project.
- `copier.yml`: the `help:` text of the `language` question.
- `.github/workflows/test.yml`: the name of the test step lists test IDs. Add `U1 to U4`.
- One `CHANGELOG.md` line.

Not in scope:

- New `language` answers (`bash`, `ansible`): plan 0007.
- The `uv init` text in `_message_after_copy`: plan 0011.
- The 6 tests that fail with a signed-tag git config: plan 0006.
- Any project-creation step for `typescript` (`npm create`). The README keeps telling people to run
  it by hand.
- Removing Python files from an existing project. A project can hold real Python code. The handoff
  has manual repair steps for the owner.
- The `pyproject.toml`-exists path. It skips `uv init` today, and it still does (Q2).
- Editing the history in 0001 and 0002. They say what was true when they were written.

## Options considered

1. **Skip `uv init` and nothing else.** Rejected. The project then has no git repository (B1).
2. **Skip `uv init` for non-Python answers, and run `git init` in its place.** Chosen.
3. **A new Copier question, "run uv init".** Rejected. `language` already holds the information. A
   second answer can contradict the first.
4. **A `_tasks` entry in `copier.yml`.** Rejected. Every user would need `--trust`, which
   0001_copier_template_repo.md rules out.
5. **Read `language` from the arguments after `--`.** Rejected. Copier asks the question itself
   when no `--data` is given. The final answer exists only in `.copier-answers.yml`, after Copier
   ends.

## Design

Six changes.

**Change 1.** In `scripts/new-project.sh`, add `answered_language`, and make `main` choose by its
result. This patch applies to `2b179ba` with no fuzz (tested in a scratch clone, 2026-12-01):

```diff
@@ -91,6 +91,11 @@ ensure_gitignore_lines() {
   done
 }
 
+# Print the language answer. Prints nothing if the template has no such question.
+answered_language() {
+  awk '$1 == "language:" { print $2; exit }' .copier-answers.yml 2>/dev/null || true
+}
+
 run_copier() {
   uvx --from "copier==$COPIER_VERSION" copier copy \
     --data "project_name=$NAME" \
@@ -168,10 +173,19 @@ main() {
 
   ensure_gitignore_lines
 
+  local lang
+  lang=$(answered_language)
   if [[ -e pyproject.toml ]]; then
     printf 'pyproject.toml exists: skipped uv init\n'
-  else
+  elif [[ -z $lang || $lang == *python* ]]; then
     uv init --no-workspace .
+  else
+    printf 'language is %s: skipped uv init\n' "$lang"
+    # uv init also runs git init. Keep that for the other languages.
+    if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
+      git init -q .
+      printf 'created git repository\n'
+    fi
   fi
 
   printf '\ndone: %s\ntemplate commit: %s\n' "$PWD" "$SHA"
```

If Q1 stands, the `uv init` branch also prints a line when the answer is empty:

```bash
  elif [[ -z $lang || $lang == *python* ]]; then
    [[ -n $lang ]] || printf 'no language answer: running uv init\n'
    uv init --no-workspace .
```

**Change 2.** In `tests/test_generate.py`, add this block at the end. The block ran in a scratch
clone, and passed with the patch. Its test IDs are `U1` to `U4`. The IDs `T`, `N` and `P` are in use.

```python
# --- plan 0005: uv init only for Python answers, tests U1 to U4 -------------------------------

PYTHON_FILES = ["pyproject.toml", ".python-version", "src"]
RUNS_UV_INIT = {"python": True, "python+typescript": True, "typescript": False, "other": False}


def assert_uv_init_result(project: Path, ran: bool):
    for name in PYTHON_FILES:
        assert (project / name).exists() == ran, f"{name}: expected exists={ran}"
    assert (project / ".git").is_dir(), "no git repository"


def run_for_language(tmp_path: Path, language: str) -> Path:
    repo, shas = npt_repo(tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    args = ["proj", shas[1], "--", "--defaults", "--data", "one_line_description=A demo",
            "--data", f"language={language}"]
    script(args, work, repo, check=True)
    return work / "proj"


@needs_uv
@pytest.mark.parametrize("language", sorted(RUNS_UV_INIT))
def test_u1_uv_init_runs_only_for_python_answers(tmp_path, language):
    assert_uv_init_result(run_for_language(tmp_path, language), RUNS_UV_INIT[language])


@needs_uv
def test_u1_negative_control_uv_init_on_a_non_python_project_is_caught(tmp_path):
    project = run_for_language(tmp_path, "other")
    uv_init(project)
    with pytest.raises(AssertionError):
        assert_uv_init_result(project, False)


def language_choices(copier_yml: Path) -> set:
    return set(yaml.safe_load(copier_yml.read_text())["language"]["choices"])


def test_u2_every_language_choice_is_classified():
    assert language_choices(REPO / "copier.yml") == set(RUNS_UV_INIT)


def test_u2_negative_control_an_unclassified_choice_is_caught(tmp_path):
    scratch = tmp_path / "copier.yml"
    scratch.write_text((REPO / "copier.yml").read_text().replace("other]", "other, bash]"))
    assert language_choices(scratch) != set(RUNS_UV_INIT)


def run_answered_language(directory: Path):
    return subprocess.run(
        ["bash", "-c", 'source "$1" && answered_language', "bash", str(SCRIPT)],
        cwd=directory, capture_output=True, text=True,
    )


@pytest.mark.parametrize("content", [None, "_commit: abc1234\nproject_name: x\n"])
def test_u3_missing_answer_prints_nothing_and_exits_0(tmp_path, content):
    if content is not None:
        (tmp_path / ".copier-answers.yml").write_text(content)
    result = run_answered_language(tmp_path)
    assert (result.returncode, result.stdout) == (0, "")


def test_u3_negative_control_the_function_reads_the_answer(tmp_path):
    (tmp_path / ".copier-answers.yml").write_text("language: other\n")
    assert run_answered_language(tmp_path).stdout == "other\n"


@needs_uv
def test_u4_inside_an_existing_work_tree_no_second_repository_is_made(tmp_path):
    outer = tmp_path / "outer"
    outer.mkdir()
    git(outer, "init", "-q", "-b", "main")
    repo, shas = npt_repo(tmp_path)
    args = ["proj", shas[1], "--", "--defaults", "--data", "one_line_description=A demo",
            "--data", "language=other"]
    script(args, outer, repo, check=True)
    assert not (outer / "proj" / ".git").exists()
    assert not (outer / "proj" / "pyproject.toml").exists()
```

**Change 3.** In `README.md`, change each line that says the script runs `uv init` for every
project. Four places:

- The opening paragraph (line 7): "applies the template and runs `uv init` for you" becomes "applies
  the template. For a Python project it also runs `uv init`."
- The "layer, not a scaffold" paragraph (lines 9 to 11): after "The script adds `pyproject.toml`
  with `uv init`", add "only when the `language` answer is `python` or `python+typescript`. For
  `typescript` and `other` it makes a git repository and nothing else. For a JS or TS project, run
  `npm create` yourself after the script."
- The two use cases (lines 48 to 53): "and runs `uv init`" becomes "and, for a Python answer, runs
  `uv init`". The existing `pyproject.toml` sentence stays.
- Step 9 of "What is in the script" (line 79): replace it with two steps. "Read the `language`
  answer from `.copier-answers.yml`." and "Run `uv init --no-workspace .` unless `pyproject.toml`
  exists or the answer has no `python` in it. If the script skips `uv init` for the answer, it runs
  `git init` unless the directory is already inside a git work tree." Renumber step 10.

**Change 4.** In `copier.yml`, the `language` help text says "drives .gitignore and the Commands
block only". After this change it is false, because the script also reads the answer. New text:
`Primary language (drives .gitignore, the Commands block, and whether npt-copier runs uv init)`.

**Change 5.** In `.github/workflows/test.yml`, the step named "Generation, script and plan tests (T1 to T10, N1 to N11, P1 to P3)" lists the test IDs. Add `U1 to U4` to the list. The step runs the same command. Added at the owner's request, 2026-12-01.

**Change 6.** One line in `CHANGELOG.md`:

`- Unreleased — scripts/new-project.sh runs uv init only for the python and python+typescript answers. Other answers get a git repository and no Python files. Plan: [journal/0005_uv_init_python_only.md](journal/0005_uv_init_python_only.md)`

## Verification

| ID | Check | Negative control |
|---|---|---|
| V1 | The full suite passes: 60 existing tests and 11 new ones (71). Run with `GIT_CONFIG_GLOBAL=/dev/null` until plan 0006 lands, because 6 existing tests fail without it. The 11 new tests pass with and without it (11 of 11 both ways, 2026-12-01). | U1 to U4 against the unpatched script: 7 of 11 fail (U1 for `typescript` and `other`, the U1 control, U3 three times, and U4). The 4 that pass are U1 for the two Python answers and the two U2 tests. Observed 2026-12-01. |
| V2 | `shellcheck` 0.10.0.1 passes (test N10). | N10 has its own control. |
| V3 | The table in Motivation, run again with the patched script: `python` and `python+typescript` give the Python files and `.git`. `typescript` and `other` give no Python files and `.git`. | The same run with the unpatched script gave the Python files for all four. |
| V4a | `grep -n "U1 to U4" .github/workflows/test.yml` finds the new IDs. | — |
| V4 | `grep -n "uv init" README.md`: every line is read by hand. None says the script runs `uv init` for all projects. | The same grep before the change lists lines 7, 10, 50, 52 and 79 that do say it. |
| V5 | After the change is on `main`, the owner runs `npt-copier` once with `language=other` over GitHub (a real `git ls-remote` and a real clone). The tests use a local repo, so this is the only run over the network. | — |

V3 for the unpatched script was run in the scratch clones. The U2 control and the U3 control hold
their own checks. This plan adds no README test: a test that matches README words would agree with
whatever the README says (V4 is a read by hand).

## Blockers

### B1 — A plain skip of uv init leaves the project with no git repository [resolved]

Resolved 2026-12-01. The script runs `git init` for a non-Python answer unless the directory is already inside a work tree. U1 and U4 pass: `typescript` and `other` projects have `.git`, and a project inside another work tree gets none.

Observed 2026-12-01 (`uv` 0.12.23, scratch clones). `uv init` is the only step in the script that
runs `git init`. Copier does not make a repository: with `language: other`, the patched script's
check `git rev-parse --is-inside-work-tree` failed before its own `git init` ran, so the directory
had none. A script that only skips `uv init` ends with no `.git`. `copier update` needs a git
repository (README, "Update a project"). The script's closing note prints "this is not a git
repository" after the `done:` lines, but a person can miss it.

Also observed: when the new project sits inside another git work tree, `uv init` makes no `.git` in
the child directory. A `git init` that ignores this would put a repository inside a repository.

**Decision (owner, 2026-12-01).** For a non-Python answer, run `git init -q .` unless
`git rev-parse --is-inside-work-tree` succeeds. This is the rule `uv init` follows. Tested
2026-12-01: `typescript` and `other` projects have `.git`, and a project inside another work tree
gets none (U1, U4).

### B2 — A language choice that no test classifies can quietly skip or run uv init [resolved]

Resolved 2026-12-01. The script keeps `*python*`. U2 holds the table `RUNS_UV_INIT` against the choices in `copier.yml`, and its control with an extra choice fails the check.

The script decides from the text of the answer. The match `*python*` fits `python` and
`python+typescript`, and no other current choice. A choice added later falls into one branch with
no check. Plan 0007 adds `bash` and `ansible`. If a Python choice lands in the skip branch, the
project has no `pyproject.toml` and no error. If a non-Python choice lands in the run branch, the
original defect returns, and nothing fails.

**Decision (owner, 2026-12-01).** Keep the match `*python*` in the script. Add test U2: the set of choices in
`copier.yml` equals the keys of the table `RUNS_UV_INIT` in the test file, and each key says
`True` or `False`. A new choice then fails U2 until someone writes its row. Negative control: a
scratch `copier.yml` with one extra choice must make the check fail. Tested 2026-12-01.

## Questions

### Q1 — No language answer in `.copier-answers.yml`

`language` is in `copier.yml` since the first commit (`a964712`), so every npt commit asks it. A
fork can drop the question. Then `answered_language` prints nothing and exits 0 (U3). The script can
run `uv init`, as it does today, or stop.

**Decision (owner, 2026-12-01).** Run `uv init`, as the script does today, and print
`no language answer: running uv init`. An old fork keeps working, and the line says that the script
chose. The `printf` line has no test. U3 covers only the function.

### Q2 — A repository when pyproject.toml already exists

If `pyproject.toml` exists, the script skips `uv init` and runs no `git init`. After this change it
is the only path that can end with no repository. The closing note prints "this is not a git
repository" when `.git` is missing. The script could run the same `git init` rule on that path, or
leave it.

**Decision (owner, 2026-12-01).** Leave it. A directory with its own `pyproject.toml` usually belongs to a
repository, and the closing note already tells the owner what to do. This plan fixes the reported
defect and changes no other path.

## Recommendations

In priority order. Each entry is a copy of the solution in its item.

#### B1 — A plain skip of uv init leaves the project with no git repository [resolved]

**Decision (owner, 2026-12-01).** For a non-Python answer, run `git init -q .` unless
`git rev-parse --is-inside-work-tree` succeeds. This is the rule `uv init` follows. Tested
2026-12-01: `typescript` and `other` projects have `.git`, and a project inside another work tree
gets none (U1, U4).

#### B2 — A language choice that no test classifies can quietly skip or run uv init [resolved]

**Decision (owner, 2026-12-01).** Keep the match `*python*` in the script. Add test U2: the set of choices in
`copier.yml` equals the keys of the table `RUNS_UV_INIT` in the test file, and each key says
`True` or `False`. A new choice then fails U2 until someone writes its row. Negative control: a
scratch `copier.yml` with one extra choice must make the check fail. Tested 2026-12-01.

#### Q1 — No language answer in `.copier-answers.yml`

**Decision (owner, 2026-12-01).** Run `uv init`, as the script does today, and print
`no language answer: running uv init`. An old fork keeps working, and the line says that the script
chose. The `printf` line has no test. U3 covers only the function.

#### Q2 — A repository when pyproject.toml already exists

**Decision (owner, 2026-12-01).** Leave it. A directory with its own `pyproject.toml` usually belongs to a
repository, and the closing note already tells the owner what to do. This plan fixes the reported
defect and changes no other path.

## Sequencing

1. This plan is first. Nothing else in the series must land before it.
2. It does not need plan 0006. The 11 new tests pass with and without the git config isolation. The
   6 existing failures stay until 0006 lands.
3. Land the script, the tests, `README.md`, the `copier.yml` help text, the CI step name and
   `CHANGELOG.md` in one commit. The README and the script state one rule. If they land apart, one of them is wrong.
4. Do not bundle plan 0007 with it. Plan 0007 adds `bash` and `ansible`. It needs no script change,
   because neither name contains `python`. It must add two rows to `RUNS_UV_INIT`, and U2 enforces
   that.
5. Plan 0006 can run in parallel. It adds `tests/conftest.py` and appends its G1 tests at the end
   of the test file, as this plan does. Both plans edit the same CI step name. Whichever lands
   second adds its IDs to the list.

## Implementation notes (2026-12-01)

- All six changes are in: the script (with the Q1 line `no language answer: running uv init`), tests
  U1 to U4, the README, the `copier.yml` help text, the CI step name and `CHANGELOG.md`.
- The README step list now has three steps where it had one: step 9 reads the answer, step 10 runs
  `uv init` or `git init`, step 11 prints the result.
- Suite at that point: 71 passed (60 plus 11), with and without the git isolation of plan 0006.
- Plan 0007 later added two rows to `RUNS_UV_INIT` and changed the control of U2 (see its notes).
