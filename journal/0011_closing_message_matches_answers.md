---
status: done
status_changed: 2026-12-01
type: plan
next: Implemented 2026-12-01 in the working tree, not committed. Owner commits and tags, MINOR (see the implementation notes of 0007 about tags).
---

# Make the closing message follow the answers

## Summary

After `copier copy`, Copier prints a fixed message. It says "nothing was run for you", it tells
every project to run `git init`, and it tells every project to run
`specify init --here --force --integration claude` (SpecKit). Three things in it are wrong for some
projects:

1. A project that writes BQRS plans, or no plans, does not use SpecKit, and the line is noise.
2. When the project is made with `npt-copier`, the script runs `git init` or `uv init` right after
   the message. The text "nothing was run for you" and "git init # if this is a new directory" then
   contradict what the script prints a moment later.
3. Nothing in the message says which line is optional.

The fix is a yes or no question, `use_speckit`, with default `false`. The SpecKit line is printed
only when the answer is `true`. The other lines lose the claims that the script contradicts: the
words "nothing was run for you" go, and `git init` reads "only if this directory is not yet a git
repository". The message is true whether a person runs Copier by hand or the script runs it.

The change is one message block and one question in `copier.yml`, nine tests, and two small text
changes outside the template. Nothing in `template/` or `scripts/` changes.

Plan 0004 (Q8) left this line alone: "If BQRS-only projects find the line confusing, handle it in
its own plan." This is that plan.

This is plan 7 of 7 that come from `journal/misc/npt_handoff_non_python.md` (written 2026-11-30
from the `hostess` repo, against npt `889d1e2`). That note is the source. This plan repeats the
facts it needs. In this plan "handoff P6" means item P6 of that note. It does not mean test P6 of
any other plan.

## Motivation

The handoff says: `_message_after_copy` always prints `specify init --here --force --integration
claude`. Print it only for projects that want SpecKit. Also drop "nothing was run for you" when
`npt-copier` runs Copier, because the script runs `uv init` after that text. It marks the item "not
tested".

I checked these points on 2026-12-01 in scratch copies of this repo at `2b179ba`, with Copier
9.19.1 and `specify` 1.1.1.

- **The current message.** It is this text, printed to every project:

  ```
  _message_after_copy: |
    Next steps (nothing was run for you):
      git init                                   # if this is a new directory
      Set up the environment                     # see .claude/docs/environment.md
      Fill out README.md and CLAUDE.md
      specify init --here --force --integration claude
  ```

- **The contradiction is real.** I ran `scripts/new-project.sh` against a local copy. The output
  has the message ("Next steps (nothing was run for you): git init ... specify init ..."), and
  below it `Initialized project demo` from `uv init`, which also made the repository. The message
  says nothing was run and that `git init` is a next step, and the script has already done both
  by the time a person reads on. Plan 0005 changes which command the script runs. For a
  `typescript` or `other` project the script runs `git init` and no `uv init`. The message is still
  wrong in both cases.
- **Where Copier prints it.** To standard error, not standard output (`copier copy` without
  `--quiet`). `--quiet` hides it, and hides the list of created files too (observed 2026-12-01). The test helper
  `generate` passes `--quiet`, so no test sees the message today. A test must read both streams.
- **Copier renders it with the answers.** A `{% if use_speckit %}` in `_message_after_copy` works
  (see Design). I ran it for the default and for `use_speckit=true`. An undefined name does not
  fail. It renders as false (B1).
- **`copier update` prints no message.** `_message_after_copy` is for copies. I updated a project
  made before the question existed: no "Next steps" text was printed, and the one changed file was
  `.copier-answers.yml` (`use_speckit: false`).
- **The SpecKit command is still valid.** `specify` 1.1.1 is on this machine. Test T10 runs
  `specify init --here --force --non-interactive ...` on a generated project, and it passes: no
  template file changes. `specify init --help` lists `--here` and `--integration claude`.
- **README says "The next steps are printed, not run."** That stays true for the lines the message
  prints. The script runs only `git init` and `uv init`, and prints them itself.
- **Nothing else reads the answer.** `use_speckit` would be read by the message and nowhere else.
  That is a reader, at copy time. After the copy the answer sits in `.copier-answers.yml` (Q1).

## Scope

In scope:

- `copier.yml`: `_message_after_copy`, and the `use_speckit` question.
- `tests/test_generate.py`: tests M1 to M3.
- `README.md` (this repo): one phrase in the list of questions.
- `.github/workflows/test.yml`: the name of the test step lists test IDs. Add `M1 to M3`.
- One `CHANGELOG.md` line.

Not in scope:

- `scripts/new-project.sh`. It prints its own closing lines, and they stay (Q3).
- Running `specify init` for the user. The message prints it. It does not run it.
- Any file the template creates for SpecKit. T10 shows that `specify init` changes no template file.
- The `.specify/` check in `plan_settings.md`. It works on the files that SpecKit makes, not on the
  answer.
- `_message_after_update`. It is not set, and nothing prints after an update.
- The follow-up plan that renames `plan_settings.md` and `plan_numbering.md`.

## Options considered

1. **Leave the message.** Rejected. It tells BQRS projects to run SpecKit and contradicts the script
   (see Motivation).
2. **A `use_speckit` question, and print the line only when it is `true`.** Chosen (Q1).
3. **Print the SpecKit line for everyone, labelled "optional".** Rejected (Q1).
4. **Derive it from `use_bqrs_plans` (plan 0008).** Rejected (Q4).
5. **Have the script hide Copier's message (`--quiet`) and print its own.** Rejected (Q3).

## Design

Three changes.

**Change 1.** In `copier.yml`, replace `_message_after_copy` and add the question at the end of the
file, so that it is asked last. This ran in a scratch copy:

```yaml
_message_after_copy: |
  Next steps:
    git init                                   # only if this directory is not yet a git repository
    Set up the environment                     # see .claude/docs/environment.md
    Fill out README.md and CLAUDE.md
  {%- if use_speckit %}
    specify init --here --force --integration claude   # SpecKit
  {%- endif %}
```

```yaml
use_speckit:
  type: bool
  help: Will this project use SpecKit? If yes, the closing message includes the specify init command
  default: false
```

Printed output, default answer:

```
Next steps:
  git init                                   # only if this directory is not yet a git repository
  Set up the environment                     # see .claude/docs/environment.md
  Fill out README.md and CLAUDE.md
```

Printed output, `use_speckit=true`:

```
Next steps:
  git init                                   # only if this directory is not yet a git repository
  Set up the environment                     # see .claude/docs/environment.md
  Fill out README.md and CLAUDE.md
  specify init --here --force --integration claude   # SpecKit
```

I also ran `npt-copier` against the prototype with `use_speckit=true`. Every line of the message is
true next to the script's own lines (`Initialized project ...`, `done: ...`).

**Change 2.** In `tests/test_generate.py`, add the tests at the end of the file. All nine ran in a
scratch copy and passed, with the full suite (69 of 69). Their test IDs are `M1` to `M3`. The IDs
`T`, `N`, `P`, `U` (plan 0005), `G` (plan 0006), `L` (plan 0007), `O` (plan 0008), `D` (plan 0009)
and `C` (plan 0010) are in use:

```python
# --- plan 0011: the closing message follows the answers, tests M1 to M3 ------------------------

SPECKIT_COMMAND = "specify init --here --force --integration claude"
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def closing_message(template: Path, dst: Path, **overrides) -> str:
    """The text Copier prints after a copy. `generate` passes --quiet, which hides it."""
    dst.mkdir(parents=True, exist_ok=True)
    result = copier("copy", "--defaults", "--overwrite", *data_args(**overrides), template, dst)
    return ANSI.sub("", result.stdout + result.stderr).split("Next steps", 1)[1]


def test_m1_the_speckit_line_follows_the_answer(tmp_path):
    assert SPECKIT_COMMAND not in closing_message(REPO, tmp_path / "a")
    assert SPECKIT_COMMAND not in closing_message(REPO, tmp_path / "b", use_speckit="false")
    assert SPECKIT_COMMAND in closing_message(REPO, tmp_path / "c", use_speckit="true")


def test_m1_negative_control_an_unconditional_line_is_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    yml = tpl / "copier.yml"
    yml.write_text(yml.read_text().replace("{%- if use_speckit %}\n", "").replace("  {%- endif %}\n", ""))
    assert SPECKIT_COMMAND in closing_message(tpl, tmp_path / "p")


def recorded_use_speckit(project: Path):
    return yaml.safe_load((project / ".copier-answers.yml").read_text()).get("use_speckit")


def test_m1_the_question_exists_and_defaults_to_false(tmp_path):
    assert recorded_use_speckit(generate(REPO, tmp_path / "p")) is False


def test_m1_negative_control_a_message_with_no_question_is_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    yml = tpl / "copier.yml"
    yml.write_text(re.sub(r"\nuse_speckit:.*\Z", "\n", yml.read_text(), flags=re.S))
    project = generate(tpl, tmp_path / "p")
    assert recorded_use_speckit(project) is not False


@pytest.mark.parametrize("use_speckit", ["false", "true"])
def test_m2_the_message_makes_no_claim_that_the_script_contradicts(tmp_path, use_speckit):
    message = closing_message(REPO, tmp_path / "p", use_speckit=use_speckit)
    assert "nothing was run" not in message
    assert "if this is a new directory" not in message
    for line in ["only if this directory is not yet a git repository", ".claude/docs/environment.md", "Fill out README.md and CLAUDE.md"]:
        assert line in message


def test_m2_negative_control_the_old_message_is_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    yml = tpl / "copier.yml"
    yml.write_text(yml.read_text().replace("Next steps:", "Next steps (nothing was run for you):"))
    assert "nothing was run" in closing_message(tpl, tmp_path / "p")


def speckit_update(tmp_path: Path, also_change_bqrs=False) -> tuple:
    """A project made before the use_speckit question, updated to the current template."""
    tpl = scratch_template(tmp_path, "gittpl")
    current = (tpl / "copier.yml").read_text()
    old = re.sub(r"_message_after_copy: \|.*?\n\n", "_message_after_copy: |\n  Next steps\n\n", current, flags=re.S)
    (tpl / "copier.yml").write_text(re.sub(r"\nuse_speckit:.*\Z", "\n", old, flags=re.S))
    git(tpl, "init", "-q", "-b", "main")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.0")
    git(tpl, "tag", "v0.1.0")
    (tpl / "copier.yml").write_text(current)
    if also_change_bqrs:
        bqrs = tpl / "template/.claude/bqrs.md"
        bqrs.write_text(bqrs.read_text() + "\nA later template change.\n")
    git(tpl, "commit", "-q", "-am", "v0.1.1")
    git(tpl, "tag", "v0.1.1")
    project = _generated_repo(tpl, tmp_path / "proj")
    result = run([sys.executable, "-m", "copier", "update", "--defaults", "--vcs-ref", "v0.1.1"], cwd=project)
    printed = ANSI.sub("", result.stdout + result.stderr)
    return project, printed


def test_m3_an_older_project_updates_with_only_its_answers_file_changed(tmp_path):
    project, printed = speckit_update(tmp_path)
    assert "Next steps" not in printed
    assert git(project, "status", "--porcelain").stdout.splitlines() == [" M .copier-answers.yml"]
    assert "use_speckit: false" in (project / ".copier-answers.yml").read_text()


def test_m3_negative_control_a_template_change_shows_in_the_status(tmp_path):
    project, _ = speckit_update(tmp_path, also_change_bqrs=True)
    assert git(project, "status", "--porcelain").stdout.splitlines() != [" M .copier-answers.yml"]
```

**Change 3.** In `README.md`, in "Use the script", add to the list of questions "and whether the
project uses SpecKit (`use_speckit`)". Add `M1 to M3` to the CI step name. One `CHANGELOG.md` line:

`- Unreleased — new `use_speckit` question (default `false`). The closing message prints `specify init` only when it is `true`, no longer says "nothing was run for you", and says `git init` is needed only if the directory is not yet a repository. `copier update` is not affected. Plan: [journal/0011_closing_message_matches_answers.md](journal/0011_closing_message_matches_answers.md)`

## Verification

| ID | Check | Negative control |
|---|---|---|
| V1 | The full suite passes. On `2b179ba` the count is 69 (60 plus 9). With plans 0005 to 0010 landed first it is 125 (116 plus 9). | Each row below. |
| V2 | **M1**: the SpecKit command is absent for the default answer and for `use_speckit=false`, and present for `true`. | A scratch template with the `if` removed: the default message holds the command, and the check must fail. Observed 2026-12-01. |
| V2a | **M1**: a copy with no `--data` records `use_speckit: false` in `.copier-answers.yml`. This is the check for B1: Copier writes an answer only for a question that exists. | A scratch template without the question: the answer is not recorded, and the check must fail. Observed 2026-12-01. |
| V3 | **M2**: for both answers, the message does not say "nothing was run" or "if this is a new directory", and it keeps the `git init` line, the environment line and the "Fill out" line. | A scratch template with the old first line: the check must fail. Observed 2026-12-01. |
| V4 | **M3**: a project made before the question, updated to the current template, prints no "Next steps", and `git status --porcelain` is exactly ` M .copier-answers.yml`. The answers file says `use_speckit: false`. | A template that also changes `bqrs.md` in the new version: the status holds more, and the check must fail. |
| V5 | The new tests run against the current `copier.yml`: 5 of the 9 fail (the two M1 checks, both M2 cases and M3). The four controls pass, as they should, because each breaks its own scratch template. Observed 2026-12-01. | — |
| V6 | T10 still passes with `specify` on the path (it did on 2026-12-01, in the full suite). The command in the message is the one T10 runs. | T10 is skipped without `specify`. |
| V7 | By hand, once: run `npt-copier` with `--data use_speckit=true` and read the order of the output. Run 2026-12-01 against a local copy of the prototype: the message, then `Initialized project`, then `done:`. | — |

V3 and V4 check the text, not the truth of the claim "true next to the script". V7 does, once.

## Blockers

### B1 — A message that names `use_speckit` prints no SpecKit line, with no error, when the question is missing [resolved]

Resolved 2026-12-01. M1 checks that a copy with no `--data` records `use_speckit: false`. Its control, a template without the question, fails the check.

Observed 2026-12-01 (Copier 9.19.1). I removed the question `use_speckit` from `copier.yml` and kept
`{% if use_speckit %}` in the message. `copier copy` exited 0 and printed the message with no
SpecKit line, and no warning. Copier renders an undefined name in the message as false. A typo in
the question name does the same.

A test that passes `--data use_speckit=true` does not see it. Copier accepts data for a name that
has no question: in the same template, `--data use_speckit=true` printed the SpecKit line, and the
answers file held no `use_speckit`. So the line check (M1) can pass with the question missing. The
same rule applies to `_exclude` in plan 0008: there `{% if not use_bqrs_plans %}` with no such
question is true, and would exclude the three files for every project. Plan 0008's test O2 reads
the answer from the answers file, so it catches that case.

**Decision (owner, 2026-12-01).** Test M1 also checks that a copy with no `--data` records `use_speckit: false`
in `.copier-answers.yml`. Copier writes an answer only for a question that exists, so a missing or
misspelled question fails the check. Its control is a scratch template without the question: the
answer is not recorded, and the check must fail. Tested 2026-12-01.

## Questions

### Q1 — How the message learns that the project wants SpecKit

Three ways to stop telling a BQRS-only project to run SpecKit. (a) A new question, `use_speckit`.
(b) Keep printing the line for everyone, labelled "optional". (c) Derive it from another answer
(Q4). Option (a) adds a prompt at every copy and one answer that is read only once, at copy time.
Option (b) adds no prompt, but a BQRS-only project still sees the line. The handoff asks that the
line print "only for projects that want SpecKit". The owner uses SpecKit in many projects.

**Decision (owner, 2026-12-01).** Add the question `use_speckit`, with `default: false`. Option (b) still shows
the line to projects that do not use SpecKit, which is the complaint. A default of `true` would
keep today's behaviour for everyone who does not think about it. A default of `false` makes the
line appear only when asked, and its absence costs a reminder. The owner who uses SpecKit answers
`true`.

### Q2 — The wording of the other lines

The first line says "(nothing was run for you)". The second says "git init # if this is a new
directory". The script contradicts both (Motivation). The handoff asks only to drop the first.

**Decision (owner, 2026-12-01).** Print "Next steps:" with no parenthesis. Change the second line to `git init`
with the comment "only if this directory is not yet a git repository". Keep the third and fourth
lines as they are. The text is then true after a copy by hand, and after `npt-copier`, which makes
the repository itself (plans 0002 and 0005). Tests M2 hold it.

### Q3 — Whether the script hides or changes the message

The script could pass `--quiet` to Copier and print its own closing lines, or pass a flag such as
`--data npt_script=true` that the message reads. Either way the message could say nothing about
`git init` in the script flow.

**Decision (owner, 2026-12-01).** Leave the script alone. The reworded message (Q2) is true in both flows, so it
needs no flag. A hidden flag is a second input to the message that the questions do not show, and
`--quiet` would also hide Copier's list of created files. The script already prints `done:` and the
template commit.

### Q4 — Tie `use_speckit` to `use_bqrs_plans`

Plan 0008 adds `use_bqrs_plans`. A project can set it to `false` because it uses SpecKit, or
because it uses no plans. A project can also set both to `true`: `plan_settings.md` already says
that BQRS numbering does not apply when `.specify/` exists.

**Decision (owner, 2026-12-01).** Keep the two answers independent. `use_bqrs_plans=false` does not mean SpecKit,
and `use_speckit=true` does not mean no BQRS plans. A default for one that depends on the other is
one more rule to read, and a wrong guess prints or hides the wrong line.

## Recommendations

In priority order. Each entry is a copy of the solution in its item.

#### B1 — A message that names `use_speckit` prints no SpecKit line, with no error, when the question is missing [resolved]

**Decision (owner, 2026-12-01).** Test M1 also checks that a copy with no `--data` records `use_speckit: false`
in `.copier-answers.yml`. Copier writes an answer only for a question that exists, so a missing or
misspelled question fails the check. Its control is a scratch template without the question: the
answer is not recorded, and the check must fail. Tested 2026-12-01.

#### Q1 — How the message learns that the project wants SpecKit

**Decision (owner, 2026-12-01).** Add the question `use_speckit`, with `default: false`. Option (b) still shows
the line to projects that do not use SpecKit, which is the complaint. A default of `true` would
keep today's behaviour for everyone who does not think about it. A default of `false` makes the
line appear only when asked, and its absence costs a reminder. The owner who uses SpecKit answers
`true`.

#### Q2 — The wording of the other lines

**Decision (owner, 2026-12-01).** Print "Next steps:" with no parenthesis. Change the second line to `git init`
with the comment "only if this directory is not yet a git repository". Keep the third and fourth
lines as they are. The text is then true after a copy by hand, and after `npt-copier`, which makes
the repository itself (plans 0002 and 0005). Tests M2 hold it.

#### Q3 — Whether the script hides or changes the message

**Decision (owner, 2026-12-01).** Leave the script alone. The reworded message (Q2) is true in both flows, so it
needs no flag. A hidden flag is a second input to the message that the questions do not show, and
`--quiet` would also hide Copier's list of created files. The script already prints `done:` and the
template commit.

#### Q4 — Tie `use_speckit` to `use_bqrs_plans`

**Decision (owner, 2026-12-01).** Keep the two answers independent. `use_bqrs_plans=false` does not mean SpecKit,
and `use_speckit=true` does not mean no BQRS plans. A default for one that depends on the other is
one more rule to read, and a wrong guess prints or hides the wrong line.

## Sequencing

1. This plan needs no other plan to land first. It edits `copier.yml` at the message block, which
   plans 0005 to 0009 do not touch, and appends one question at the end of the file, below
   `use_bqrs_plans` (plan 0008).
2. Plan 0005 is the plan that makes "the script runs `uv init` or `git init`" precise. This plan's
   words ("the script makes the repository itself") are true for the script as it is today and
   after plan 0005.
3. Land the message, the question, the tests, the README phrase, the CI step name and
   `CHANGELOG.md` in one commit. A message that names `use_speckit` with no question prints no
   SpecKit line and no error (B1).
4. Plans 0008, 0009 and this plan each add words to the same README sentence, the list of
   questions. Whichever lands later merges the earlier text. The three phrases do not contradict
   each other.
5. Plan 0006 is not required first. Test M3 makes git tags, so on a machine that signs tags it fails
   with `no tag message?` until that plan lands. Land plan 0006 first.
6. This is the last plan from the handoff. The follow-up plan, which renames "plan" to "BQRS plan"
   where BQRS is meant, comes after it.

## Implementation notes (2026-12-01)

- Suite after this plan: 127 passed, on a git-free copy. The plan said 125 for the series; the
  difference is the two rows plan 0007 added to the U1 test.
- The final README sentence about the questions reads: a one-line description, the language, the
  source directory (`src`, or `.` for `ansible`), whether to include the BQRS plan files
  (`use_bqrs_plans`), and whether the project uses SpecKit (`use_speckit`).
- Test T10 ran in this suite (`specify` 1.1.1 is on the path), with the unchanged command.
- **Series result.** All seven plans are in the working tree, uncommitted. The suite passes 127 of
  127 on a git-free copy. Shellcheck passes, and `detect-secrets` found nothing in the changed
  files. In the repository itself, 21 tests fail until a tag newer than `v0.1.0` exists (notes of
  plan 0007).
