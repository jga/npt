---
status: done
status_changed: 2026-12-01
type: plan
next: Implemented 2026-12-01 and approved by the owner (B1, B2, Q1 to Q5). Owner tags the rename as its own MAJOR release (Q5). Run the manual step on the three projects (README, B1) before each updates.
---

# Rename "plan" to "BQRS plan" where BQRS plans are meant

## Summary

The word "plan" has more than one meaning in this template. A BQRS plan is one kind. A SpecKit
plan, which is spec-driven, is another. The owner uses SpecKit in many projects, and said so on
2026-12-01 when plan 0008 first called a question `use_plans`. It became `use_bqrs_plans`. This plan
finishes that work. It renames "plan" to "BQRS plan" in every place that means the BQRS kind, and
leaves it alone where it means plans in general.

Two kinds of change:

1. **Words.** The three BQRS files (`bqrs.md`, the numbering file and the settings file), the
   always-loaded `CLAUDE.md`, and the tests say "BQRS plan" where they mean it. About 40 sentences
   change. A new test, R1, fails when a bare "plan" in the generated files means the BQRS kind.
2. **File names.** `.claude/plan_numbering.md` becomes `.claude/bqrs_plan_numbering.md`, and
   `.claude/docs/plan_settings.md` becomes `.claude/docs/bqrs_plan_settings.md`. `bqrs.md` keeps its
   name (Q2).

The second kind is a breaking change for projects that exist. A rename makes `copier update` delete
the project's settings file, write a new one with the defaults, and leave `CLAUDE.md` pointing at
files that are gone, with exit 0 (B1). The plan gives a manual step that avoids it, tested, and
puts it in `README.md` and in a MAJOR `CHANGELOG.md` line.

This is the follow-up to the seven plans that came from `journal/misc/npt_handoff_non_python.md`
(0005 to 0011). The owner asked for it once they were done. Its naming rule is the one in plan 0008:
say "BQRS plan" when BQRS is meant, and "plan" only for plans in general.

## Motivation

Observed 2026-12-01, in scratch copies of this repo at `ce384ab` (all of plans 0005 to 0011 in), with
Copier 9.19.1 and git 2.34.1.

**Where the word appears.** `grep -i plan` outside `journal/` finds 13 files:

| File | Hits | What the word means there |
|---|---|---|
| `tests/test_generate.py` | 49 | Mostly names of the BQRS files and of the `use_bqrs_plans` answer (already BQRS). A few identifiers say `plan_files`. |
| `template/.claude/bqrs.md` | 14 | BQRS, in a file about BQRS. Four headings and six sentences say "a plan" or "the plan"; the rest are in the example or are general. |
| `template/.claude/docs/plan_settings.md` | 10 | BQRS. Every use says "plan" or "plans", except the one for another plan tool. |
| `CHANGELOG.md` | 10 | History. One line per past change. |
| `template/.claude/plan_numbering.md` | 9 | BQRS. All say "plan". |
| `template/CLAUDE.md.jinja` | 7 | BQRS in three bullets, which every session reads. "Its plan or spec" is general. |
| `README.md` | 6 | The two file names, and the `use_bqrs_plans` text. |
| `copier.yml` | 6 | The two file names, in `_skip_if_exists` and `_exclude`. |
| `template/README.md.jinja` | 2 | "the BQRS plan shape" (already BQRS), and "Plan before building" (general). |
| `.github/workflows/test.yml` | 1 | "script and plan tests", the name of a step. |
| `template/.claude/conventions.md` | 1 | "which plan or spec": general, on purpose (plan 0010, Q3). |
| `template/.claude/docs/known_gaps.md` | 1 | "the plan document that tracks it": general. |
| `tests/fixtures/conventions_before_0010.md` | 1 | A byte copy of old text. Not touched. |

**Which uses are general.** After the rename, a scan of a generated project finds these uses of
"plan" that do not follow "BQRS", and all of them mean plans in general: "another plan tool such as
SpecKit" (four times), "plans come from another tool", "writes its plans with another tool", "plan
or spec" (twice), "Plan before building", "the plan document that tracks it". They stay.

**What `copier update` does to a project when a template file is renamed.** I made a git template
with two tags. `v0.1.0` has the current names. `v0.1.1` renames the two files and the paths that
name them in `copier.yml`, `CLAUDE.md.jinja` and `bqrs.md`. I made two projects from `v0.1.0`. One
edited its settings file (the digits line, "4. Write the number...") and `CLAUDE.md`. The other did
not. Then `copier update --defaults --vcs-ref v0.1.1` on each:

- Exit 0. `git status` shows `D .claude/docs/plan_settings.md` and `D .claude/plan_numbering.md`, and
  two new untracked files, `bqrs_plan_settings.md` and `bqrs_plan_numbering.md`.
- **The settings file is deleted although it is in `_skip_if_exists`.** `_skip_if_exists` protects a
  file the template writes. It does not protect a file the template stops writing. The project's
  edit is gone from the working tree. It survives in git history only.
- **The new settings file holds the defaults.** In the edited project the digits line read `3`, not
  `4`. A later BQRS plan would be numbered with three digits.
- **`CLAUDE.md` still names the old paths** (`.claude/docs/plan_settings.md` and
  `.claude/plan_numbering.md`). It belongs to the project, so Copier did not touch it. `bqrs.md` (template-owned)
  was updated and names the new paths. So `CLAUDE.md` tells Claude to read two files that do not exist.

**A manual step that works.** I repeated the update after the project ran, before the update:

```bash
git mv .claude/docs/plan_settings.md .claude/docs/bqrs_plan_settings.md
# in CLAUDE.md, change the two links to the new names
git commit -am "Rename the BQRS plan settings file"
```

The update then exited 0 with no conflict marker. The project's digits line (`4`) was intact,
every path in `CLAUDE.md` resolved, and Copier replaced the old numbering file with the new one by
itself. Renaming the template-owned numbering file by hand did not work: it made a conflict
(`UU`, one `<<<<<<<` block), because the project and the template both "added" a file with that
name and different text. So the step renames only the project-owned file.

**How many projects this touches.** I read the nine projects here that were made with the template.
Six are at commit `33615e3`, which is before plan 0004. They have no plan files and no links. They
get the files under the new names on their next update. Three are at `v0.1.0` (an Ansible project, a
bash project and a Pelican project). In each, `bqrs.md`, `plan_numbering.md`, `conventions.md` and
`plan_settings.md` are byte-identical to the template, and `CLAUDE.md` names both old paths. So all
three need the manual step, none has an edit to lose, and none of the template-owned files will
conflict.

**The tests.** 127 pass on a git-free copy (see the notes of plan 0007). The words change only a few
assertions: `test_p1` looks for the sentence "Plans live in `journal/`.". The rest names the two
paths.

## Scope

In scope:

- `template/.claude/bqrs_plan_numbering.md` and `template/.claude/docs/bqrs_plan_settings.md`: the
  two files, renamed, with new text.
- `template/.claude/bqrs.md`: four headings and six sentences.
- `template/CLAUDE.md.jinja`: two bullets.
- `copier.yml`: the two paths in `_skip_if_exists` and `_exclude`.
- `copier.yml`: the `_exclude` expression (B2).
- `tests/test_generate.py`: identifiers and paths, one assertion, the test O4, and tests R1 to R4.
- `README.md` (this repo): the two paths, one new subsection, and one line that is too long.
- `.github/workflows/test.yml`: the step name.
- One `CHANGELOG.md` line, marked MAJOR.

Not in scope:

- `journal/0001` to `journal/0011` and their plan numbers. They are history. In this repo "plan
  0004" is a BQRS plan, and it stays "plan 0004".
- Test IDs (`P1` to `P3`, `T1`, and the rest). Plans quote them.
- Older lines of `CHANGELOG.md`.
- The name `bqrs.md` (Q2).
- `use_bqrs_plans`, `BQRS_PLAN_FILES` and the other names that already say BQRS.
- The generic uses (see Motivation).
- Any `_migrations` entry. It needs `--trust`, which 0001_copier_template_repo.md rules out.
- A script that edits a project's `CLAUDE.md`. The manual step covers three projects.

## Options considered

1. **Change the words and keep the file names.** Safe for projects that exist. It leaves
   `plan_settings.md` and `plan_numbering.md` with the generic names the owner wants gone. Rejected
   as the whole answer (Q1). It is the fallback if B1 is not acceptable.
2. **Rename only the template-owned numbering file.** Avoids deleting the settings file. It still
   breaks a link in `CLAUDE.md`, and leaves one generic name. Rejected.
3. **Rename both files, with a manual step and a test.** Chosen (Q1).
4. **Rename both, and leave stub files at the old names.** Rejected. A stub at a path the template
   no longer writes is not protected: Copier deletes it as it deleted the settings file.
5. **A Copier `_migrations` entry that moves the file.** Rejected. It needs `--trust`.
6. **Rename `bqrs.md` to `bqrs_plans.md` too.** Rejected (Q2).

## Design

Six changes.

**Change 1.** Rename the two template files and the paths that name them:

- `template/.claude/plan_numbering.md` to `template/.claude/bqrs_plan_numbering.md`
- `template/.claude/docs/plan_settings.md` to `template/.claude/docs/bqrs_plan_settings.md`
- In `copier.yml`: the `_skip_if_exists` entry and the two `_exclude` entries.
- In `bqrs.md` and `CLAUDE.md.jinja`: the paths (also in Change 2 and Change 3).

**Change 2.** New text for the two renamed files and for `bqrs.md`.

`template/.claude/bqrs_plan_numbering.md`:

```markdown
# BQRS plan numbering: the rules and the checklist

How to number and place a BQRS plan. The values (location, digits, file name) are in
`.claude/docs/bqrs_plan_settings.md`, which belongs to the repository. Read that file before you
create a BQRS plan.

- If the settings file or one of its sections is missing, stop and ask the owner. Do not guess a
  default.
- If the settings file says that another plan tool is in use, it does not apply. Do not number or
  place BQRS plans with it.
- If two BQRS plans share a number after a merge, the BQRS plan merged second takes the next free
  number. Rename its file and fix every link to it in the same commit.

Before you call a numbered BQRS plan finished, check four things:

1. The file is in the location the settings name, and its name follows the file name section.
2. Its number is the highest number in the location plus one, computed as a number.
3. No other BQRS plan in the location has that number.
4. The number fits in the digits the settings name.
```

`template/.claude/docs/bqrs_plan_settings.md`:

```markdown
# BQRS plan settings

Where BQRS plans live, how they are numbered, and how their files are named. These settings are
for BQRS plans (see `bqrs.md`). Edit any section to fit this repository. This file is
project-owned: `copier update` never changes it.

## When these settings apply

They apply when BQRS plans are written and no other plan tool is in use. Another plan tool is in
use if any of these paths exists in the repository:

- `.specify/` (SpecKit)

If one exists, do not number or place BQRS plans with this file. Follow that tool's rules.

## Location

BQRS plans live in `journal/`.

## Numbering

Each new BQRS plan takes the next integer: the highest BQRS plan number in the location, plus one.
The first BQRS plan is 1. Read the numbers from the file names and compare them as numbers, not as
text. Never reuse a number. A BQRS plan that is dropped keeps its file and its number. Never
renumber a BQRS plan.

## Digits

3. Write the number with leading zeros to this width: 001, 002, 003.

If the next number has more digits than this, stop and ask the owner. Do not mix widths. Changing
the width means renaming every BQRS plan and updating every link, in one change.

## File name

`<number>_<slug>.md`. The slug is 2 to 5 lowercase words that name the subject, joined by
underscores. Example: `004_add_rate_limit.md`.
```

`template/.claude/bqrs.md`. The sections do not change. These lines do:

| Was | Becomes |
|---|---|
| `# BQRS: the plan shape and the plan review` | `# BQRS plans: the shape and the review` |
| `Read it when you write or review a plan that uses the BQRS shape. A project that writes plans with another tool does not need it.` | `Read it when you write or review a BQRS plan. A project that writes its plans with another tool does not need it.` |
| `## How to review a plan (standing preference)` | `## How to review a BQRS plan (standing preference)` |
| `until the plan carries two things:` | `until the BQRS plan carries two things:` |
| `## The shape of a plan (BQRS)` | `## The shape of a BQRS plan` |
| `A plan's decision part is four sections` | `A BQRS plan's decision part is four sections` |
| `the action the plan recommends or` | `the action the BQRS plan recommends or` |
| `Before you call a plan finished:` | `Before you call a BQRS plan finished:` |
| `## Where plans go, and how they are numbered (standing preference)` | `## Where BQRS plans go, and how they are numbered (standing preference)` |
| the last paragraph (lines 116 to 118) | `The location, the numbering, the digits and the file name of a BQRS plan are settings of the repository. Read` + the new settings path + `, and follow` + the new numbering path + `, before you create a BQRS plan. Run the checklist in that file before you call a numbered BQRS plan finished.` |

After the edits `bqrs.md` is 119 lines. The cap is 120 (0003_bqrs_one_solution_two_places.md, Q4).

**Change 3.** In `template/CLAUDE.md.jinja`, the two bullets inside the `use_bqrs_plans` block:

```diff
-- **`.claude/bqrs.md`** (not imported) — the BQRS plan shape and the plan-review rule. Read it
-  when you write or review a feature development plan that uses that shape. Skip it when plans
-  come from another tool such as SpecKit.
-- **`.claude/docs/plan_settings.md`** — where plans live, how they are numbered, how many digits,
-  how their files are named. Read it, and `.claude/plan_numbering.md`, when you create a plan. Skip
-  both when another plan tool such as SpecKit writes the plans.
+- **`.claude/bqrs.md`** (not imported) — the BQRS plan shape and the BQRS plan-review rule. Read it
+  when you write or review a BQRS plan. Skip it when plans come from another tool such as SpecKit.
+- **`.claude/docs/bqrs_plan_settings.md`** — where BQRS plans live, how they are numbered, how many
+  digits, how their files are named. Read it, and `.claude/bqrs_plan_numbering.md`, when you create a
+  BQRS plan. Skip both when another plan tool such as SpecKit writes the plans.
```

**Change 4.** Tests. In `tests/test_generate.py`:

- Replace the two paths in `REQUIRED`, `BQRS_PLAN_FILES`, `SETTINGS_PATH` and `NUMBERING_PATH` with
  the new paths.
- Rename `assert_plan_files` to `assert_bqrs_plan_files`, and `test_p1_plan_files` to
  `test_p1_bqrs_plan_files`. Rename `test_o2_default_and_explicit_true_give_the_plan_files` to
  `..._give_the_bqrs_plan_files`.
- In `assert_bqrs_plan_files`, the sentence `"Plans live in `journal/`."` becomes
  `"BQRS plans live in `journal/`."`.
- Reword two comments: "plan numbering files" (the section header of tests P1 to P3) and "no plan
  files, no skip entry" (in `run_p3`).
- Add this block at the end. Nine tests ran and passed, with the rest of the
  suite (136 of 136). Their IDs are `R1` to `R4`. The IDs `T`, `N`, `P`, `U`, `G`, `L`, `O`, `D`, `C`
  and `M` are in use:

```python
# --- plan 0012: "plan" means "BQRS plan" in the BQRS files, tests R1 to R4 ---------------------

GENERIC_PLAN_PHRASES = [
    "other plan tool",
    "plans come from another tool",
    "writes the plans",
    "writes its plans with another tool",
    "plan or spec",
    "Plan before building",
    "the plan document",
]
VOCABULARY_FILES = [
    "CLAUDE.md",
    "README.md",
    ".claude/conventions.md",
    ".claude/docs/known_gaps.md",
    ".claude/bqrs.md",
    ".claude/bqrs_plan_numbering.md",
    ".claude/docs/bqrs_plan_settings.md",
]


def bare_plan_words(project: Path) -> list:
    """Uses of "plan" that neither follow "BQRS" nor sit in a phrase about plans in general."""
    hits = []
    for rel in VOCABULARY_FILES:
        path = project / rel
        if not path.exists():
            continue
        flat = " ".join(path.read_text().split())
        allowed = [m.span() for p in GENERIC_PLAN_PHRASES for m in re.finditer(re.escape(p), flat, re.IGNORECASE)]
        for m in re.finditer(r"\bplans?\b", flat, re.IGNORECASE):
            if flat[: m.start()].endswith("BQRS "):
                continue
            if any(a <= m.start() and m.end() <= b for a, b in allowed):
                continue
            hits.append(f"{rel}: ...{flat[max(0, m.start() - 30):m.end() + 20]}...")
    return hits


@pytest.mark.parametrize("use_bqrs_plans", ["true", "false"])
def test_r1_plan_means_bqrs_plan_in_the_generated_files(tmp_path, use_bqrs_plans):
    assert bare_plan_words(generate(REPO, tmp_path / "p", use_bqrs_plans=use_bqrs_plans)) == []


def test_r1_negative_control_a_bare_plans_is_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    settings = tpl / "template" / SETTINGS_PATH
    settings.write_text(settings.read_text().replace("BQRS plans live in", "Plans live in"))
    assert bare_plan_words(generate(tpl, tmp_path / "p")) != []


RENAMES = [
    (".claude/plan_numbering.md", ".claude/bqrs_plan_numbering.md"),
    (".claude/docs/plan_settings.md", ".claude/docs/bqrs_plan_settings.md"),
]


def swap_names(tpl: Path, to_old: bool):
    """Move the two renamed files and rewrite the paths that name them."""
    for old, new in RENAMES:
        src, dst = (new, old) if to_old else (old, new)
        (tpl / "template" / src).rename(tpl / "template" / dst)
    for path in [tpl / "copier.yml", *(tpl / "template").rglob("*")]:
        if not path.is_file():
            continue
        text = path.read_text()
        for old, new in RENAMES:
            text = text.replace(new, old) if to_old else text.replace(old, new)
        path.write_text(text)


def renamed_files_update(tmp_path: Path, migrate: bool):
    """A project made with the old file names, updated to the current template."""
    tpl = scratch_template(tmp_path, "gittpl")
    swap_names(tpl, to_old=True)
    git(tpl, "init", "-q", "-b", "main")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.0")
    git(tpl, "tag", "v0.1.0")
    swap_names(tpl, to_old=False)
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.1")
    git(tpl, "tag", "v0.1.1")
    project = _generated_repo(tpl, tmp_path / "proj")
    settings = project / ".claude/docs/plan_settings.md"
    settings.write_text(settings.read_text() + "\nProject setting: four digits.\n")
    git(project, "commit", "-q", "-am", "project settings")
    if migrate:
        git(project, "mv", ".claude/docs/plan_settings.md", ".claude/docs/bqrs_plan_settings.md")
        claude = project / "CLAUDE.md"
        text = claude.read_text()
        for old, new in RENAMES:
            text = text.replace(old, new)
        claude.write_text(text)
        git(project, "commit", "-q", "-am", "Rename the BQRS plan settings file")
    _update(project, "v0.1.1")
    return project


def assert_settings_survive_rename(project: Path):
    settings = project / ".claude/docs/bqrs_plan_settings.md"
    assert "Project setting: four digits." in settings.read_text()
    assert not [p for p in project.rglob("*.md") if "<<<<<<<" in p.read_text()]
    assert_paths_resolve(project)


def test_r2_a_project_that_renames_its_settings_file_first_keeps_its_settings(tmp_path):
    assert_settings_survive_rename(renamed_files_update(tmp_path, migrate=True))


def test_r2_negative_control_without_the_rename_the_settings_are_lost(tmp_path):
    project = renamed_files_update(tmp_path, migrate=False)
    with pytest.raises(AssertionError):
        assert_settings_survive_rename(project)


MIGRATION_COMMAND = "git mv .claude/docs/plan_settings.md .claude/docs/bqrs_plan_settings.md"


def assert_migration_is_documented(readme: str, changelog: str):
    assert MIGRATION_COMMAND in readme, "README does not give the rename command"
    assert MIGRATION_COMMAND in changelog.strip().splitlines()[-1], "last CHANGELOG line does not give it"


def test_r3_the_rename_command_is_in_the_readme_and_the_changelog():
    assert_migration_is_documented((REPO / "README.md").read_text(), (REPO / "CHANGELOG.md").read_text())


def test_r3_negative_control_a_missing_command_is_caught():
    with pytest.raises(AssertionError):
        assert_migration_is_documented("no command here", "- a line")


def test_r4_an_update_from_before_the_question_merges_a_changed_bqrs_file_cleanly(tmp_path):
    tpl = template_before_the_question(tmp_path)
    tag_v011(tpl, also_change_bqrs=True)
    project = _generated_repo(tpl, tmp_path / "proj")
    _update(project, "v0.1.1")
    text = (project / ".claude/bqrs.md").read_text()
    assert "<<<<<<<" not in text
    assert text.endswith("A later template change.\n")


def test_r4_negative_control_an_exclude_without_a_default_conflicts(tmp_path):
    tpl = template_before_the_question(tmp_path)
    config = tpl / "copier.yml"
    config.write_text(config.read_text().replace("(use_bqrs_plans | default(true))", "use_bqrs_plans"))
    tag_v011(tpl, also_change_bqrs=True)
    project = _generated_repo(tpl, tmp_path / "proj")
    _update(project, "v0.1.1")
    assert "<<<<<<<" in (project / ".claude/bqrs.md").read_text()
```

**Change 5.** Documents. In `README.md` (this repo):

- "Update a project": the two paths in the sentence that lists the template-owned files and the
  project-owned settings file.
- A new subsection before "Threat model", with the manual step:

````markdown
### Moving a project to the renamed BQRS plan files

The template renamed two files: `.claude/plan_numbering.md` is now `.claude/bqrs_plan_numbering.md`,
and `.claude/docs/plan_settings.md` is now `.claude/docs/bqrs_plan_settings.md`. The second file is
yours, so do this in the project **before** `copier update`:

```bash
git mv .claude/docs/plan_settings.md .claude/docs/bqrs_plan_settings.md
# in CLAUDE.md, change the two links: plan_settings.md and plan_numbering.md to the new names
git commit -am "Rename the BQRS plan settings file"
```

Without this step, `copier update` deletes your settings file, writes a new one with the defaults,
and leaves `CLAUDE.md` naming files that no longer exist. It exits 0. Do not rename
`plan_numbering.md` yourself: Copier deletes the old file and adds the new one.
````

- The sentence of the list of questions is one line too long (a leftover of earlier edits). Wrap it
  at 100 characters.

In `.github/workflows/test.yml`, the step name "Generation, script and plan tests (...)" becomes
"Generation, script and BQRS plan file tests (...)", and the ID list gains `R1 to R4`. One
`CHANGELOG.md` line:

`- Unreleased — MAJOR: the BQRS plan files are renamed. `.claude/plan_numbering.md` is now `.claude/bqrs_plan_numbering.md`, and `.claude/docs/plan_settings.md` is now `.claude/docs/bqrs_plan_settings.md`. Before `copier update`, run `git mv .claude/docs/plan_settings.md .claude/docs/bqrs_plan_settings.md`, change the two links in `CLAUDE.md`, and commit. Without that step `copier update` deletes your settings file, writes a new one with the defaults, and leaves `CLAUDE.md` naming files that no longer exist. Plan: [journal/0012_rename_plan_to_bqrs_plan.md](journal/0012_rename_plan_to_bqrs_plan.md)`

**Change 6.** Found while running V6 (B2). In `copier.yml`, the three `_exclude` entries read
`{% if not use_bqrs_plans %}`. Change each to `{% if not (use_bqrs_plans | default(true)) %}`. Also
correct three things that said a change of `use_bqrs_plans` at `copier update` leaves the files: the
`help:` text of the question, the sentence in "Update a project" of `README.md`, and test O4. Add
one `CHANGELOG.md` line, before the MAJOR line. Tests R4 hold the first change.

## Verification

| ID | Check | Negative control |
|---|---|---|
| V1 | The full suite passes. On `ce384ab` the count is 127 on a git-free copy, and 136 with this plan. | Each row below. |
| V2 | The existing tests that name the files pass with the new paths: T1, T9, P1 to P3, O1 to O4. | The same tests against the unrenamed template: 24 of the 134 fail. Observed 2026-12-01. |
| V3 | **R1**: in a default project, and in a project with `use_bqrs_plans=false`, every "plan" in `CLAUDE.md`, `README.md`, `conventions.md`, `known_gaps.md` and the three BQRS files follows "BQRS" or sits in a general phrase of the allowed list. | A scratch template with "Plans live in" in the settings file: the check finds it. Observed 2026-12-01. |
| V4 | **R2**: a project made with the old names, whose settings file has a project line, that renames the settings file and fixes `CLAUDE.md` before `copier update`, keeps the line, has no conflict marker, and every path in `CLAUDE.md` resolves. | The same project without the manual step: the line is gone, and the check fails. Observed 2026-12-01. |
| V5 | **R3**: the rename command is in `README.md` and in the last line of `CHANGELOG.md`. | A README with no command: the check fails. |
| V6 | Run the manual step on the three real projects, then `copier update` each. For each: `git status` shows no `D` for the settings file, no `<<<<<<<` anywhere, and the paths in `CLAUDE.md` resolve. | The same update without the step: two dead links in `CLAUDE.md` per project. |
| V7 | `bqrs.md` has at most 120 lines. | It has 119. |

V1 to V5 and V7 ran in a scratch copy on 2026-12-01. V6 ran on copies of the three projects, not on the projects themselves (see Implementation notes).

## Blockers

### B1 — A file rename makes `copier update` delete the project's settings and leave dead links [resolved]

Resolved 2026-12-01. The README subsection and the MAJOR `CHANGELOG.md` line carry the step. R2 and R3 pass, and the controls fail as they should. V6 ran on copies of the three real projects (see Implementation notes): with the step, no conflict marker, no dead link, and the settings file kept.

Observed 2026-12-01 (Copier 9.19.1). A project made with the old names, updated to a template that
renames the two BQRS files:

- Exit 0, with no message.
- The project-owned settings file `.claude/docs/plan_settings.md` is deleted, although it is in
  `_skip_if_exists`. A project that edited it loses the edit from the working tree. A new
  `bqrs_plan_settings.md` holds the defaults. In the test, a digits line of `4` came back as `3`.
- `CLAUDE.md` (project-owned) still names the old paths. A model that follows it finds no file.
- The template-owned `plan_numbering.md` is deleted and `bqrs_plan_numbering.md` is added. That part
  is correct.

A project that renames its own settings file first, and fixes the two links in `CLAUDE.md`, updates
with no loss and no conflict (observed, and test R2). A project that also renames the numbering file
by hand gets a conflict block.

The exposure is small now. Three projects have the files, all unedited, and none has an edit to
lose. They do have two dead links each. Six projects have neither the files nor the links.

**Decision (owner, 2026-12-01).** Rename both files, and make the manual step the documented way to update: in
`README.md`, a subsection with the three commands (rename the settings file, change the two links
in `CLAUDE.md`, commit), and in `CHANGELOG.md`, a line marked MAJOR that says what the update does
without that step. Rename only the settings file by hand: Copier handles the numbering file. Test R2
holds the step, with a control that shows the loss without it, and test R3 holds the two places
that carry the command. Run the step on the three projects that exist before their next update.
Tested 2026-12-01.

### B2 — An update from a template without `use_bqrs_plans` leaves conflict markers in a changed BQRS file [resolved]

Resolved 2026-12-01, during implementation. This item was not in the version the owner first approved. It is a defect of plan 0008, found by V6. The owner approved it and the fix on 2026-12-01.

Observed 2026-12-01 (Copier 9.19.1). V6 ran on copies of the three real projects. With the manual step done, `copier update` exited 0 and left `UU .claude/bqrs.md`: a conflict block, although the project's `bqrs.md` was byte-identical to the template at the old tag. `copier update --conflict rej` showed the cause: the rejected hunk was `@@ -0,0 +1,118 @@`, which means Copier saw `bqrs.md` as a file the project had added, not as a file it had inherited.

The `_exclude` entries read `{% if not use_bqrs_plans %}`. When Copier renders the old version to find the project's own changes, the old answers have no `use_bqrs_plans`. The name is undefined, `not undefined` is true, and the three BQRS files are excluded from the old render. Then the 3-way merge sees a file in the project that the old template "did not have", and a changed copy of it in the new template. It conflicts.

Three variants removed the conflict: no `_exclude`, `{% if use_bqrs_plans is defined and not use_bqrs_plans %}`, and `{% if not (use_bqrs_plans | default(true)) %}`. Plan 0008's test O3 did not see it, because `bqrs.md` had the same text in both versions. This plan is the first to change that text. Any update from a pre-0008 template to a later one would conflict once any of the three files changes, with exit 0.

**Decision (owner, 2026-12-01).** Write the `_exclude` entries as `{% if not (use_bqrs_plans | default(true)) %}`. An unanswered question then means "include", which is the default. Test R4 updates a project from a template without the question to one with it, where `bqrs.md` changed. It checks that the file has no conflict marker and holds the new text. Its control uses the old expression and must show a conflict. Tested 2026-12-01.

## Questions

### Q1 — Rename the files, or change only the words

Changing only the words is safe for projects that exist. Renaming the files removes the generic
names `plan_settings.md` and `plan_numbering.md`, which is what the owner asked for, and costs the
manual step in B1.

**Decision (owner, 2026-12-01).** Rename both files and change the words. Do it now: three projects need the
step, all three are unedited, and every later project gets the new names from the start. The
longer the generic names stay, the more projects hold them. If B1's step is not acceptable, the
fallback is words only (Option 1).

### Q2 — The name `bqrs.md`

The file is already named for BQRS. It is linked from the `CLAUDE.md` of each project that has the
BQRS files, and a rename would make that link dead too.

**Decision (owner, 2026-12-01).** Keep `bqrs.md`. The name says BQRS, and the rename would add a dead link and a
second step to B1 for no gain in clarity.

### Q3 — What stays as it is

"Plan" is used for the plan documents of this repo (`journal/0001` to `journal/0011`, "plan 0004"),
for test IDs (`P1`), and in old `CHANGELOG.md` lines. These are history, and other documents quote
them. They are BQRS plans in this repo, but a rename of history would break every quote.

**Decision (owner, 2026-12-01).** Leave them. Rename only the identifiers that name the BQRS files or the BQRS
answer (Change 4), and the words in the generated files and the template.

### Q4 — A test that keeps the words from drifting

The words are what the owner asked to fix. Nothing today stops a later edit from writing "plans"
for BQRS plans again. A test cannot judge meaning, but it can check a rule: a "plan" in the
generated files follows "BQRS", or sits in a short list of general phrases.

**Decision (owner, 2026-12-01).** Add test R1 with the list of general phrases in the test file. The cost is
that a new general sentence needs one line added to the list. The control shows the check works.
The files it reads are `CLAUDE.md`, `README.md`, `conventions.md`, `known_gaps.md` and the three
BQRS files, for the default answer and for `use_bqrs_plans=false`.

### Q5 — When to release the rename

The rename needs the manual step in every project. Plans 0005 to 0011 are committed on `dev`
(`ce384ab`) and still need a tag. A project that updates to `v0.2.0` should not also meet a rename.

**Decision (owner, 2026-12-01).** Land this plan after the owner has tagged and pushed the release that holds
plans 0005 to 0011. Release it as its own tag, with the MAJOR line in `CHANGELOG.md`. The owner
chooses the version number.

## Recommendations

In priority order. Each entry is a copy of the solution in its item.

#### B1 — A file rename makes `copier update` delete the project's settings and leave dead links [resolved]

**Decision (owner, 2026-12-01).** Rename both files, and make the manual step the documented way to update: in
`README.md`, a subsection with the three commands (rename the settings file, change the two links
in `CLAUDE.md`, commit), and in `CHANGELOG.md`, a line marked MAJOR that says what the update does
without that step. Rename only the settings file by hand: Copier handles the numbering file. Test R2
holds the step, with a control that shows the loss without it, and test R3 holds the two places
that carry the command. Run the step on the three projects that exist before their next update.
Tested 2026-12-01.

#### B2 — An update from a template without `use_bqrs_plans` leaves conflict markers in a changed BQRS file [resolved]

**Decision (owner, 2026-12-01).** Write the `_exclude` entries as `{% if not (use_bqrs_plans | default(true)) %}`. An unanswered question then means "include", which is the default. Test R4 updates a project from a template without the question to one with it, where `bqrs.md` changed. It checks that the file has no conflict marker and holds the new text. Its control uses the old expression and must show a conflict. Tested 2026-12-01.

#### Q1 — Rename the files, or change only the words

**Decision (owner, 2026-12-01).** Rename both files and change the words. Do it now: three projects need the
step, all three are unedited, and every later project gets the new names from the start. The
longer the generic names stay, the more projects hold them. If B1's step is not acceptable, the
fallback is words only (Option 1).

#### Q2 — The name `bqrs.md`

**Decision (owner, 2026-12-01).** Keep `bqrs.md`. The name says BQRS, and the rename would add a dead link and a
second step to B1 for no gain in clarity.

#### Q3 — What stays as it is

**Decision (owner, 2026-12-01).** Leave them. Rename only the identifiers that name the BQRS files or the BQRS
answer (Change 4), and the words in the generated files and the template.

#### Q4 — A test that keeps the words from drifting

**Decision (owner, 2026-12-01).** Add test R1 with the list of general phrases in the test file. The cost is
that a new general sentence needs one line added to the list. The control shows the check works.
The files it reads are `CLAUDE.md`, `README.md`, `conventions.md`, `known_gaps.md` and the three
BQRS files, for the default answer and for `use_bqrs_plans=false`.

#### Q5 — When to release the rename

**Decision (owner, 2026-12-01).** Land this plan after the owner has tagged and pushed the release that holds
plans 0005 to 0011. Release it as its own tag, with the MAJOR line in `CHANGELOG.md`. The owner
chooses the version number.

## Sequencing

1. Land plans 0005 to 0011 first: commit `ce384ab`, tag, merge to `main`, push. This plan edits the
   same files.
2. Land the renames, the new text, the tests, the README subsection, the CI step name and
   `CHANGELOG.md` in one commit. A rename without the README subsection and the MAJOR line leaves
   B1 unsaid.
3. Tag it as its own release, after the commit and not with plans 0005 to 0011 (Q5).
4. Run the manual step on the three existing projects before each runs `copier update` (V6).
5. The six projects at `33615e3` can update at any time. They have no files to rename.

## Implementation notes (2026-12-01)

- The renames, the new text, the tests, the README, the CI step name and `CHANGELOG.md` are in the
  working tree, uncommitted. `git mv` kept the history of the two renamed files. Every changed file is
  byte-identical to the scratch prototype that passed.
- Suite on a git-free copy: 136 passed (127 plus 9: R1 three tests, R2 two, R3 two, R4 two). Shellcheck
  passes.
- **V6 on copies of the three projects.** I copied each project, pointed its `_src_path` at a local
  template made from the `v0.1.0` tag and this working tree, and ran the documented steps. The real
  projects were not touched. With the step: exit 0, no conflict marker, no dead link in `CLAUDE.md`,
  the settings file kept, `bqrs.md` and `conventions.md` updated. Without the step: no marker, and
  two dead links in `CLAUDE.md` for each project. The settings were not lost, because all three
  projects had the default settings file (an edit would have been).
- **B2** was found by that run, and fixed with Change 6. It also showed that plan 0008's statement
  about `true` to `false` was wrong for most projects (see the Corrections section of plan 0008).
- The first run of V6 used the unfixed `_exclude`, and showed `UU .claude/bqrs.md` in all three.
