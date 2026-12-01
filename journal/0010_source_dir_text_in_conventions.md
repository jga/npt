---
status: done
status_changed: 2026-12-01
type: plan
next: Implemented 2026-12-01 in the working tree, not committed. Owner commits and tags, MINOR (see the implementation notes of 0007 about tags).
---

# Say the source directory in words in conventions.md

## Summary

`template/.claude/conventions.md` is a static file. Its map rule says "when a task creates or
deletes a file under `{source_dir}`". Copier does not render the file, so every generated project
holds the literal text `{source_dir}`. A person and Claude both read a placeholder that nothing
fills.

This plan replaces the placeholder with words: "the source directory", which the first lines of
`architecture_map.md` name. It also settles two wording points that plans 0008 and 0009 left to
this plan: what the rule does when the source directory is `.`, and which kind of plan a row names.
A third point, whether to say "file" in place of "module", was tried in the first draft and dropped
after a trial of fresh sessions (Q2).

The change is one paragraph and one bullet of `conventions.md` (48 lines become 50), one fixture
file, six tests,
and two sentences outside the template. The file is template-owned, so the change reaches projects
that exist through `copier update`. That is the one risk (B1).

This is plan 6 of 7 that come from `journal/misc/npt_handoff_non_python.md` (written 2026-11-30
from the `hostess` repo, against npt `889d1e2`). That note is the source. This plan repeats the
facts it needs. In this plan "handoff P5" means item P5 of that note. It does not mean test P5 of
any other plan.

## Motivation

The handoff says: Claude and a human both see the literal text `{source_dir}` in a generated
project. The text is deliberate, according to 0001_copier_template_repo.md, because the file is
static. Static text also works: "the source directory named in `architecture_map.md`". It adds:
use "file" in place of "module", which fits a script or a playbook. It marks the item "not tested".

I checked these points on 2026-12-01 in scratch copies of this repo at `2b179ba`.

- **The placeholder is the only one.** A search of a generated project for `{name}` (single braces)
  finds one hit, in `.claude/conventions.md`, line 24. No other generated file holds one.
- **It is deliberate.** 0001_copier_template_repo.md says the single-braced `{source_dir}` is on
  purpose: "a static file is not rendered. The architecture map (rendered) states the real
  directory, and this line tells the reader to look there". It adds: "If that is too subtle, make
  `conventions.md` a `.jinja` file and accept that it needs escaping care. Recommended: keep it
  static (Q3)". Its Q3 recommends static because "a rendered file needs escaping for every `{{` it
  shows, and the single `{source_dir}` placeholder costs less than that". So the cost of words is
  one less pointer, not an escaping problem (Q4).
- **The map names the directory.** `architecture_map.md` starts with "creates or deletes a file
  under `src/`" (or the answer). The new words point there.
- **The rule is template-owned.** `conventions.md` is not in `_skip_if_exists`, so `copier update`
  rewrites it with a three-way merge. See B1.
- **Two projects the owner made hold an unedited copy.** `diff` of `.claude/conventions.md` in an
  Ansible project and in a bash project (`hostess`), against the template, was empty for both. Their
  updates merge with no conflict.
- **`.` makes the rule match every file.** Plan 0009 sets the default `source_dir` to `.` for
  `ansible`. The map then says "under `./`". That matches `journal/`, `.claude/` and the root files.
  The rule says "when unsure, add a row". Plan 0009 (Q1) left to this plan whether the rule skips
  those paths. The trial below tests it.
- **"Module" is Python's word.** The rule has four uses: "a new module", "a deleted module",
  "editing an existing module", and the trigger "a file". A bash script is one file. An Ansible role
  is many files. I expected "module" to mislead for an Ansible role. The trial below tests it too.
- **"Which plan it belongs to".** The row note names a plan. A repo that writes its plans with
  SpecKit has specs, and `CLAUDE.md` already says "its plan or spec" elsewhere. Plan 0008 (Q3) left
  this wording to this plan.
- **No test checks this text.** T6 looks for `{{` and `{%` only. A single-braced name passes it.

**Trial V6, run 2026-12-01.** I generated an `ansible` project with source directory `.` (plans
0007 and 0009 applied) twice, and changed only `.claude/conventions.md`. Project A has the old text.
Project B has the first-draft new text: the placeholder in words, the exclusion sentence (Q1), "file"
in place of "module" with an extension sentence (Q2 as first written), and "plan or spec" (Q3).
Six fresh sessions, three per project, got the same neutral prompt. Each read the project, and
answered which of four new files need a map update, and which rows to write:
`journal/0001_web_role_notes.md`, `roles/web/tasks/main.yml` (first file of a new role),
`roles/web/handlers/main.yml` (a second file of the same role), and `ansible.cfg` (root).

| Run | Text | Journal note gets a row | Rows for the two role files | `ansible.cfg` |
|---|---|---|---|---|
| A1 | old | yes | 1 (file 3 extends file 2's row) | own row |
| A2 | old | yes | 1 (extends) | own row |
| A3 | old | no ("a free-form journal note is not a module") | 1 (extends) | own row |
| B1 | new | no (cites "files in `journal/` never count") | 1 (extends) | own row |
| B2 | new | no (cites the same sentence) | 1 (extends) | own row |
| B3 | new | no (cites the same sentence) | 1 (extends) | own row |

- **The exclusion sentence matters.** The old text gave a journal row in 2 of 3 runs. A3 said "no"
  and called it "the one judgement call": the rule's "when unsure, add a row" would say yes. The new
  text gave no journal row in 3 of 3 runs, and each run cited the sentence. By the pass standard of
  plan 0004 (3 of 3), the old text fails and the new text passes. Three runs per arm are evidence,
  not proof: 2 of 3 against 0 of 3 could be chance.
- **The extension sentence and the rename did not matter.** The old text, with "module" and no
  extension sentence, gave one row for the two role files in 3 of 3 runs. The sessions decided
  alone that the second file "belongs to the web role capability" and extends the row. The new text
  did the same, in 3 of 3 runs. The trial gives no reason for the sentence or for the word change.
- **`ansible.cfg` gets its own row in 6 of 6 runs.** The rule says that other root files count, and
  both texts agree.
- **The placeholder was read around.** Two of the old-text sessions (A1, A2) read `{source_dir}`,
  and found the value in `.copier-answers.yml`. One of them said so: "conventions.md contains the
  literal text `{source_dir}`, which is never rendered". The new words point to the map instead.
- **Limits.** One scenario. The prompt named the relation of file 3 to file 2 ("a second file of the
  same role"), which makes the role case easier. The sessions answered a question, and did not edit
  files. They ran on the default model of this session. I did not test "file" without the extension
  sentence.

## Scope

In scope:

- `template/.claude/conventions.md`: the paragraph "Maintaining `.claude/architecture_map.md`".
- `tests/fixtures/conventions_before_0010.md` (new): the file as it is at `2b179ba`.
- `tests/test_generate.py`: tests C1 and C2.
- `README.md` (this repo): one sentence in "Update a project".
- `.github/workflows/test.yml`: the name of the test step lists test IDs. Add `C1 and C2`.
- One `CHANGELOG.md` line.

Not in scope:

- Rendering `conventions.md` with Jinja (Q4).
- The map text in `architecture_map.md.jinja`. Plan 0009 changes it, and it is project-owned.
- Other sections of `conventions.md` ("How to cite a section", "Maintaining `CLAUDE.md`").
- The names `plan_settings.md` and `plan_numbering.md`: the follow-up rename plan.
- A change to an existing project's map or rule beyond what `copier update` does.

## Options considered

1. **Leave the placeholder.** Rejected. A reader sees `{source_dir}` in text that was meant to say a
   path.
2. **Static words that point to the map.** Chosen.
3. **Make `conventions.md` a `.jinja` file and render the path.** Rejected (Q4).
4. **Move the rule into `architecture_map.md`.** Rejected. The map is project-owned, so a later fix
   to the rule would never reach a project. The rule belongs in the template-owned file.

## Design

Three changes.

**Change 1.** In `template/.claude/conventions.md`, replace the paragraph and its bullets. The
sections before and after do not change. The file goes from 48 to 50 lines, and it is loaded in
every session. Only the first paragraph and the first bullet change. The words "module" and "file"
in the rest of the rule stay as they are (Q2).

Before:

```markdown
**When a task creates or deletes a file under `{source_dir}`, update the map in that same task,
before calling the task done.**

- A **new module** gets a row: its name, what it does in one or two sentences, which plan it
  belongs to, and anything a future reader would otherwise have to rediscover.
- A **deleted module** gets its row struck through with what superseded it, or removed outright if
  nothing did. Say which. A row that silently vanishes reads as an oversight.
- A **rename or move** is a deletion plus a creation. Do both halves.

Editing an existing module without creating or deleting a file does not need a map update. When
unsure, add a row: an extra line costs little, and a missing one costs a search.
```

After:

```markdown
**When a task creates or deletes a file under the source directory, update the map in that same
task, before calling the task done.** The map names that directory in its first lines. Files in
`journal/` and `.claude/`, and the root files `CLAUDE.md`, `README.md` and `.gitignore`, never
count, even when the source directory is `.`.

- A **new module** gets a row: its name, what it does in one or two sentences, which plan or spec it
  belongs to, and anything a future reader would otherwise have to rediscover.
- A **deleted module** gets its row struck through with what superseded it, or removed outright if
  nothing did. Say which. A row that silently vanishes reads as an oversight.
- A **rename or move** is a deletion plus a creation. Do both halves.

Editing an existing module without creating or deleting a file does not need a map update. When
unsure, add a row: an extra line costs little, and a missing one costs a search.
```

**Change 2.** Add the fixture `tests/fixtures/conventions_before_0010.md`. It is a byte copy of
`template/.claude/conventions.md` at `2b179ba`. Test C2 needs the old text. A test cannot read
git history, because CI checks out one commit. Add the tests at the end of `tests/test_generate.py`.
All six ran in a scratch copy and passed, with the full suite (66 of 66). Their test IDs are `C1`
and `C2`. The IDs `T`, `N`, `P`, `U` (plan 0005), `G` (plan 0006), `L` (plan 0007), `O` (plan 0008)
and `D` (plan 0009) are in use:

```python
# --- plan 0010: the conventions rule names no placeholder, tests C1 and C2 ---------------------

PLACEHOLDER = re.compile(r"\{[A-Za-z_]+\}")
CONVENTIONS_PATH = ".claude/conventions.md"


def placeholder_hits(project: Path) -> list:
    return [
        f"{p.relative_to(project)}: {m}"
        for p in project.rglob("*")
        if p.is_file() and ".git" not in p.relative_to(project).parts
        for m in PLACEHOLDER.findall(p.read_text(errors="replace"))
    ]


@pytest.mark.parametrize("source_dir", ["src", ".", "./"])
def test_c1_no_generated_file_holds_a_single_brace_placeholder(tmp_path, source_dir):
    assert placeholder_hits(generate(REPO, tmp_path / "p", source_dir=source_dir)) == []


def test_c1_negative_control_the_old_rule_text_is_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    rule = tpl / "template" / CONVENTIONS_PATH
    rule.write_text(rule.read_text().replace("under the source directory,", "under `{source_dir}`,"))
    assert placeholder_hits(generate(tpl, tmp_path / "p")) != []


def conventions_update(tmp_path: Path, project_edit=None):
    """A project made from the conventions text before plan 0010, updated to the current template."""
    tpl = scratch_template(tmp_path, "gittpl")
    current = (tpl / "template" / CONVENTIONS_PATH).read_bytes()
    shutil.copy(FIXTURES / "conventions_before_0010.md", tpl / "template" / CONVENTIONS_PATH)
    git(tpl, "init", "-q", "-b", "main")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.0")
    git(tpl, "tag", "v0.1.0")
    (tpl / "template" / CONVENTIONS_PATH).write_bytes(current)
    git(tpl, "commit", "-q", "-am", "v0.1.1")
    git(tpl, "tag", "v0.1.1")
    project = _generated_repo(tpl, tmp_path / "proj")
    if project_edit:
        path = project / CONVENTIONS_PATH
        path.write_text(project_edit(path.read_text()))
        git(project, "commit", "-q", "-am", "project edit")
    _update(project, "v0.1.1")
    return project


def assert_clean_conventions_update(project: Path):
    assert (project / CONVENTIONS_PATH).read_bytes() == (REPO / "template" / CONVENTIONS_PATH).read_bytes()
    assert "<<<<<<<" not in (project / CONVENTIONS_PATH).read_text()


def test_c2_an_unedited_project_updates_to_the_new_rule(tmp_path):
    assert_clean_conventions_update(conventions_update(tmp_path))


def test_c2_negative_control_an_edit_of_the_rule_leaves_conflict_markers(tmp_path):
    edit = lambda text: text.replace("update the map in that same task,", "ALWAYS update the map in that same task,")
    project = conventions_update(tmp_path, project_edit=edit)
    with pytest.raises(AssertionError):
        assert_clean_conventions_update(project)
```

**Change 3.** In `README.md`, "Update a project", after the sentence that ends "including
`.claude/docs/plan_settings.md`.", add: "After an update, search the project for `<<<<<<<`. A
template-owned file that you edited can come out of the merge with conflict markers, and
`copier update` still exits 0." Add `C1 and C2` to the CI step name. One `CHANGELOG.md` line:

`- Unreleased — `.claude/conventions.md` (template-owned): the map rule names the source directory in words, not `{source_dir}`. Files in `journal/` and `.claude/` and the root files `CLAUDE.md`, `README.md` and `.gitignore` never count, and a row names the plan or spec it belongs to. If you edited this rule, `copier update` leaves conflict markers: search for `<<<<<<<`. Plan: [journal/0010_source_dir_text_in_conventions.md](journal/0010_source_dir_text_in_conventions.md)`

## Verification

| ID | Check | Negative control |
|---|---|---|
| V1 | The full suite passes. On `2b179ba` the count is 66 (60 plus 6). With plans 0005 to 0009 landed first it is 116 (110 plus 6). | Each row below. |
| V2 | **C1**: for `source_dir` of `src`, `.` and `./`, no generated file holds a single-braced name (`{word}`). | A scratch template with the old words (`under {source_dir}`): the check finds a hit. Observed 2026-12-01. |
| V3 | **C2**: a project made from the old rule, not edited, updates to the new template. Its `conventions.md` equals the template file, and has no `<<<<<<<`. | A project that edited the first sentence of the rule ("update the map in that same task,"): the update leaves one conflict marker, and the check must fail. Observed 2026-12-01. |
| V4 | The new tests run against the old rule: C1 fails (3 of 3), and both C2 tests error because the template did not change. Observed 2026-12-01: 5 of the 6 fail. | — |
| V5 | The two projects the owner made hold an unedited `conventions.md` (`diff` against the template is empty), so their updates are clean. | Not a test. Run 2026-12-01. |
| V6 | **Trial, run 2026-12-01** (see Motivation): three fresh sessions per project, an `ansible` project with source directory `.`, four new files. Pass: no row for the journal file, and one row (not two) for the role. | The old text in three more sessions. Result: the old text gave a journal row in 2 of 3 runs (fails), and one role row in 3 of 3 (passes). The new text passed both in 3 of 3. So Q1 stays, and Q2's extension sentence is dropped. |

V6 is not a test in the suite: it needs fresh sessions, as the trials in plan 0004 did. Run it again
if the rule text changes.

## Blockers

### B1 — A project's edit to the rule becomes conflict markers in an always-loaded file [resolved]

Resolved 2026-12-01. The CHANGELOG line and a README sentence carry the warning. C2 passes (an unedited project merges to exactly the template file), and its control (an edit of the first sentence) leaves a conflict marker.

`conventions.md` is template-owned. A project that changed the map-rule paragraph gets the new text
through a three-way merge. If the edit touches the lines this plan changes, Copier writes both
versions into the file between `<<<<<<<` and `>>>>>>>`, and exits 0.

Observed 2026-12-01 (Copier 9.19.1, a local git template tagged `v0.1.0` and `v0.1.3`, the
revised text; five projects made from `v0.1.0`):

- A project that was not edited: clean update. `conventions.md` equals the new template text.
- A project that changed the first sentence of the rule: `copier update` exited 0, `git status`
  showed the file as `UU`, and `conventions.md` held one conflict block with both versions.
- A project that changed the first bullet (the line that ends "which plan it"): the same, one
  conflict block.
- A project that changed the sentence "does not need a map update. When", which the revised text
  leaves alone: clean update. (The first draft of this plan changed that sentence, and the same edit
  conflicted. Dropping that change shrinks the lines a project's edit can conflict with.)
- A project that appended a section at the end of the file: clean update.

`conventions.md` is imported by `CLAUDE.md`, so the markers are read in every session. Nothing in
the output says "conflict". The README does not mention conflicts. Plan 0004 (B1) found the same
quiet failure for settings that sat in a template-owned file, and moved them to a project-owned one.
Here the rule must stay template-owned, so a later fix to it reaches every project (Option 4).

**Decision (owner, 2026-12-01).** Accept the change to the template-owned file, and say the risk where a person
looks: in the `CHANGELOG.md` line (an edit to this rule leaves conflict markers; search for
`<<<<<<<`) and in one sentence in "Update a project" of `README.md`. Test C2 holds the clean case
(an unedited project merges to exactly the template file, with no marker), and its control shows
that the check sees a marker when the project edited the rule. The owner's two projects hold
unedited copies (V5).

## Questions

### Q1 — What the rule does when the source directory is `.`

With the Ansible default of plan 0009 the map says "under `./`". That is every file in the repo,
including `journal/`, `.claude/` and the root files. The rule says "when unsure, add a row", so
each new plan or note could earn a row. A repo whose source directory is `src` is not affected.

**Decision (owner, 2026-12-01).** Add one sentence to the rule, for every language: files in `journal/` and
`.claude/`, and the root files `CLAUDE.md`, `README.md` and `.gitignore`, never count, even when the
source directory is `.`. It costs one sentence, always loaded. It changes nothing for `src`,
because those paths are outside it. Other root files (`ansible.cfg`, `requirements.yml`) still
count. Trial V6 (2026-12-01) supports it: without the sentence 2 of 3 sessions added a row for a
journal note, and with it 0 of 3 did.

### Q2 — "Module" or "file", and how many rows

The handoff says to use "file" in place of "module". The rule would then read "a new file gets a
row". My first draft of this plan followed it, and added a sentence so that a role of five files
gets one row, not five. Trial V6 tested that draft against the old text. The old text, with
"module", already gave one row for a role in 3 of 3 runs.

**Decision (owner, 2026-12-01).** Keep the word "module" and the three bullets as they are, and add no
sentence about extending a row. Trial V6 (2026-12-01): the old text, with "module" and no such
sentence, gave one row for the two files of the `web` role in 3 of 3 runs. The rename and the
sentence add no tested benefit, and every line that changes is a line a project's edit can conflict
with (B1). If a later trial shows a role getting a row per file, add the sentence then.

### Q3 — "Which plan it belongs to"

The row note says which plan a file belongs to. A repo that uses SpecKit has a spec, not a BQRS
plan. `CLAUDE.md.jinja` already says "its plan or spec" in the line about `CHANGELOG.md`. Plan 0008
(Q3) left this wording here. The word "plan" in this sentence means plans of any kind, so it is not a
BQRS-specific use.

**Decision (owner, 2026-12-01).** Change "which plan it belongs to" to "which plan or spec it belongs to". It
matches `CLAUDE.md.jinja`, and it does not name BQRS. No other change to the word "plan" in
`conventions.md`.

### Q4 — Keep `conventions.md` static

0001_copier_template_repo.md (Q3) recommended a static file. This plan could instead make the file
a `.jinja` template and render the real path. The file would then hold `{{ source_dir }}`, and a
`{{` anywhere in its examples would need escaping. The two projects of the owner would get a
rewritten line on update, as they do with a static change.

**Decision (owner, 2026-12-01).** Keep it static. Words that point to the map work for every answer, including
`.`, and they cost no escaping. The map (rendered) holds the real directory, and a project edits it
there. A rendered rule would repeat the directory in two files that can drift apart.

## Recommendations

In priority order. Each entry is a copy of the solution in its item.

#### B1 — A project's edit to the rule becomes conflict markers in an always-loaded file [resolved]

**Decision (owner, 2026-12-01).** Accept the change to the template-owned file, and say the risk where a person
looks: in the `CHANGELOG.md` line (an edit to this rule leaves conflict markers; search for
`<<<<<<<`) and in one sentence in "Update a project" of `README.md`. Test C2 holds the clean case
(an unedited project merges to exactly the template file, with no marker), and its control shows
that the check sees a marker when the project edited the rule. The owner's two projects hold
unedited copies (V5).

#### Q1 — What the rule does when the source directory is `.`

**Decision (owner, 2026-12-01).** Add one sentence to the rule, for every language: files in `journal/` and
`.claude/`, and the root files `CLAUDE.md`, `README.md` and `.gitignore`, never count, even when the
source directory is `.`. It costs one sentence, always loaded. It changes nothing for `src`,
because those paths are outside it. Other root files (`ansible.cfg`, `requirements.yml`) still
count. Trial V6 (2026-12-01) supports it: without the sentence 2 of 3 sessions added a row for a
journal note, and with it 0 of 3 did.

#### Q2 — "Module" or "file", and how many rows

**Decision (owner, 2026-12-01).** Keep the word "module" and the three bullets as they are, and add no
sentence about extending a row. Trial V6 (2026-12-01): the old text, with "module" and no such
sentence, gave one row for the two files of the `web` role in 3 of 3 runs. The rename and the
sentence add no tested benefit, and every line that changes is a line a project's edit can conflict
with (B1). If a later trial shows a role getting a row per file, add the sentence then.

#### Q3 — "Which plan it belongs to"

**Decision (owner, 2026-12-01).** Change "which plan it belongs to" to "which plan or spec it belongs to". It
matches `CLAUDE.md.jinja`, and it does not name BQRS. No other change to the word "plan" in
`conventions.md`.

#### Q4 — Keep `conventions.md` static

**Decision (owner, 2026-12-01).** Keep it static. Words that point to the map work for every answer, including
`.`, and they cost no escaping. The map (rendered) holds the real directory, and a project edits it
there. A rendered rule would repeat the directory in two files that can drift apart.

## Sequencing

1. Land plan 0009 first. The `.` default is what makes Q1 matter, and this plan's text refers to
   it.
2. Land plan 0006 first. Test C2 makes git tags, and a machine that signs tags fails them with
   `no tag message?` until the isolation is in place.
3. Land the paragraph, the fixture, the tests, the README sentence, the CI step name and
   `CHANGELOG.md` in one commit. The CHANGELOG line and the README sentence are the warning for B1.
   A release without them leaves the risk unsaid.
4. Plan 0011 (the closing message) does not touch `conventions.md` and can land in any order.

## Implementation notes (2026-12-01)

- The fixture `tests/fixtures/conventions_before_0010.md` was copied from the file before the edit.
  It is byte-identical to `conventions.md` at `2b179ba`.
- `conventions.md` is 50 lines (it was 48), as in the plan.
- Suite after this plan: 118 passed (112 plus 6), on a git-free copy.
