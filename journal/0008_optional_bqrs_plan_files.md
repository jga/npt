---
status: done
status_changed: 2026-12-01
type: plan
next: Implemented 2026-12-01 in the working tree, not committed. Owner commits and tags, MINOR (see the implementation notes of 0007 about tags).
---

# Make the BQRS plan files optional

## Summary

Every generated project gets three BQRS plan files: `.claude/bqrs.md`, `.claude/plan_numbering.md`
and `.claude/docs/plan_settings.md`. Together they are 173 lines of BQRS plan process. A repo for
one script or one playbook may not write BQRS plans. A repo that writes its plans with another tool
such as SpecKit does not need them either.

"Plan" is not one thing. BQRS plans are one kind. SpecKit writes plans in its own spec-driven
style. So the question and the text in this plan say "BQRS plans" and "BQRS plan files" wherever
they mean the BQRS kind, and say "plan" only for plans in general.

This plan adds a yes or no question, `use_bqrs_plans`, with default `true`. When the answer is `no`,
Copier does not create the three files. `CLAUDE.md` and `README.md` stop naming them. With the
default, the generated files do not change, except that `.copier-answers.yml` gains one line,
`use_bqrs_plans: true`.

The change is one question and one `_exclude` list in `copier.yml`, two wrapped blocks in
`template/CLAUDE.md.jinja` and `template/README.md.jinja`, nine tests, and two sentences in
`README.md`.

This is plan 4 of 7 that come from `journal/misc/npt_handoff_non_python.md` (written 2026-11-30
from the `hostess` repo, against npt `889d1e2`). That note is the source. This plan repeats the
facts it needs. In this plan "handoff P3" means item P3 of that note. It does not mean test P3 of
plan 0004.

## Motivation

The handoff proposes the question and the `_exclude` list below, under the name `use_plans`. This
plan renames it `use_bqrs_plans` (see Summary). The handoff marks the proposal "partly tested":
Copier 9.19.1 omitted the three files and wrote the rest, `CLAUDE.md` still named the missing
files, and `copier update` was not run.

```yaml
use_plans:
  type: bool
  help: Include the BQRS plan files (turn off for a small script or playbook repo)
  default: true

_exclude:
  - "{% if not use_plans %}.claude/bqrs.md{% endif %}"
  - "{% if not use_plans %}.claude/plan_numbering.md{% endif %}"
  - "{% if not use_plans %}.claude/docs/plan_settings.md{% endif %}"
```

I tested the rest on 2026-12-01 in scratch copies of this repo at `2b179ba`, with Copier 9.19.1.

- **The exclusion works.** With `use_bqrs_plans=false` the generated tree lacked exactly the three
  files. `.copier-answers.yml` held `use_bqrs_plans: false`.
- **The default changes nothing else.** A `diff -r` of the generated trees, before and after,
  showed one difference: the line `use_bqrs_plans: true` in `.copier-answers.yml`. An empty `_exclude`
  entry (the text renders to nothing when the answer is `true`) excludes nothing.
- **`_exclude` does not remove Copier's default excludes here.** Copier applies its defaults
  (`.DS_Store`, `__pycache__`, `*.py[co]`, `~*`, `.git`) only when the template has no
  `_subdirectory` (`copier/_template.py`, `exclude`). This template sets `_subdirectory: template`.
  I put `.DS_Store`, `__pycache__/x.pyc`, `mod.pyc` and `~backup` in `template/`. All four were
  copied with and without `_exclude`. So the new key changes nothing for them. (They are copied
  today. That is not in scope.)
- **Two files name the BQRS plan files.** `template/CLAUDE.md.jinja` names all three
  files in "How this file is organized".
  `template/README.md.jinja` names `bqrs.md` twice: in the layout table and in "Working on this
  project". No other template file outside the three names them. `conventions.md` and `known_gaps.md` say "plan" in
  general terms (a row says which plan a module belongs to). They work with any plan tool.
- **Test T9 reads only `CLAUDE.md`.** `assert_paths_resolve` checks the paths in "How this file is
  organized". It does not read `README.md`.
- **`copier update` on an older project, default answer.** A project made from a template with no
  `use_bqrs_plans` question, updated to one with it, changed one file: `.copier-answers.yml`
  (`use_bqrs_plans: true`, new `_commit`). The three BQRS plan files and the project's edit to
  `plan_settings.md` stayed.
- **`copier update` with a changed answer.** See B2.

## Scope

In scope:

- `copier.yml`: the `use_bqrs_plans` question and the `_exclude` list.
- `template/CLAUDE.md.jinja`, `template/README.md.jinja`: wrap the references.
- `tests/test_generate.py`: `assert_layout` takes `use_bqrs_plans`, and tests O1 to O4.
- `README.md` (this repo): the list of questions, and one sentence in "Update a project".
- `.github/workflows/test.yml`: the name of the test step lists test IDs. Add `O1 to O4`.
- One `CHANGELOG.md` line.

Not in scope:

- The `specify init` line in the closing message: plan 0011.
- The generic use of the word "plan" in `conventions.md` and `known_gaps.md` (Q3).
- Removing `journal/`. BQRS plans and the changelog both use it.
- A way to turn the BQRS plan files on or off for a project that exists (B2).
- Default excludes for `.DS_Store` and similar files. They are copied today.

## Options considered

1. **Leave the BQRS plan files in every project.** Rejected. A repo for one script gets 173 lines it
   does not use.
2. **A Copier question and `_exclude`.** Chosen.
3. **A second template.** Rejected. The files differ in a few lines. The handoff rules this out
   too.
4. **`_tasks` that delete the files after the copy.** Rejected. It needs `--trust`, which
   0001_copier_template_repo.md rules out.
5. **Default the answer to `false`.** Rejected (Q1).

## Design

Five changes.

**Change 1.** In `copier.yml`, add `_exclude` after `_skip_if_exists`, and the question at the end
of the file, so that it is asked last:

```yaml
_exclude:
  - "{% if not use_bqrs_plans %}.claude/bqrs.md{% endif %}"
  - "{% if not use_bqrs_plans %}.claude/plan_numbering.md{% endif %}"
  - "{% if not use_bqrs_plans %}.claude/docs/plan_settings.md{% endif %}"
```

```yaml
use_bqrs_plans:
  type: bool
  help: Include the BQRS plan files (turn off for a small script or playbook repo). Applies at the first copy only
  default: true
```

**Change 2.** Wrap the references. These two diffs ran in a scratch copy:

```diff
 # template/CLAUDE.md.jinja
   in code. Read it before touching code.
+{% if use_bqrs_plans -%}
 - **`.claude/bqrs.md`** (not imported) — the BQRS plan shape and the plan-review rule. Read it
 ...
   both when another plan tool such as SpecKit writes the plans.
+{% endif -%}
 - **`.claude/docs/environment.md`** — setup, dependency pinning, provider quirks. Read when
```

```diff
 # template/README.md.jinja
-| `.claude/` | Imported conventions, the architecture map, the BQRS plan shape, optional reference docs. |
+| `.claude/` | Imported conventions, the architecture map, {% if use_bqrs_plans %}the BQRS plan shape, {% endif %}optional reference docs. |
 ...
-Plan before building. Follow `.claude/conventions.md`. The BQRS plan shape is in
-`.claude/bqrs.md`.
+Plan before building. Follow `.claude/conventions.md`.{% if use_bqrs_plans %} The BQRS plan shape is in
+`.claude/bqrs.md`.{% endif %}
```

With `use_bqrs_plans=false`, `grep -rin "bqrs\|plan_settings\|plan_numbering"` on the generated project
finds no match (observed 2026-12-01). The generated `README.md` ends with "Plan before building.
Follow `.claude/conventions.md`." (Q3).

**Change 3.** In `tests/test_generate.py`, change `assert_layout` so that it takes `use_bqrs_plans`.
The default is `True`, so its other callers do not change:

```python
BQRS_PLAN_FILES = [".claude/bqrs.md", ".claude/plan_numbering.md", ".claude/docs/plan_settings.md"]


def assert_layout(project: Path, use_bqrs_plans=True):
    for rel in REQUIRED:
        if rel in BQRS_PLAN_FILES and not use_bqrs_plans:
            assert not (project / rel).exists(), f"must not exist: {rel}"
        else:
            assert (project / rel).exists(), f"missing {rel}"
    for rel in FORBIDDEN:
        assert not (project / rel).exists(), f"must not exist: {rel}"
```

Add the tests at the end of the file. All 9 ran in a scratch copy of this repo and passed, with the
full suite (69 of 69). Their test IDs are `O1` to `O4`. The IDs `T`, `N`, `P`, `U` (plan 0005),
`G` (plan 0006) and `L` (plan 0007) are in use:

```python
# --- plan 0008: optional BQRS plan files, tests O1 to O4 --------------------------------------------

BQRS_REFERENCES = re.compile(r"bqrs|plan_settings|plan_numbering", re.IGNORECASE)


def assert_bqrs_free_project(project: Path):
    assert_layout(project, use_bqrs_plans=False)
    assert_paths_resolve(project)
    for name in ["CLAUDE.md", "README.md"]:
        hits = BQRS_REFERENCES.findall((project / name).read_text())
        assert not hits, f"{name} names BQRS plan files: {hits}"
    assert yaml.safe_load((project / ".copier-answers.yml").read_text())["use_bqrs_plans"] is False


def remove_use_bqrs_plans_tags(rel: str, text: str) -> str:
    """The template text as it was before the use_bqrs_plans question: tags gone, content kept."""
    if rel.endswith("README.md.jinja"):
        return text.replace("{% if use_bqrs_plans %}", "").replace("{% endif %}", "")
    text = text.replace("{% if use_bqrs_plans -%}\n", "")
    return text.replace("{% endif -%}\n- **`.claude/docs/environment.md`**", "- **`.claude/docs/environment.md`**")


def test_o1_without_bqrs_plans_the_files_and_the_references_are_gone(tmp_path):
    assert_bqrs_free_project(generate(REPO, tmp_path / "p", use_bqrs_plans="false"))


def test_o1_negative_control_unwrapped_references_are_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    for rel in ["template/CLAUDE.md.jinja", "template/README.md.jinja"]:
        path = tpl / rel
        path.write_text(remove_use_bqrs_plans_tags(rel, path.read_text()))
    project = generate(tpl, tmp_path / "p", use_bqrs_plans="false")
    with pytest.raises(AssertionError):
        assert_bqrs_free_project(project)


@pytest.mark.parametrize("name", BQRS_PLAN_FILES)
def test_o1_negative_control_a_file_missing_from_exclude_is_caught(tmp_path, name):
    tpl = scratch_template(tmp_path)
    yml = tpl / "copier.yml"
    yml.write_text("\n".join(l for l in yml.read_text().splitlines() if name not in l) + "\n")
    project = generate(tpl, tmp_path / "p", use_bqrs_plans="false")
    with pytest.raises(AssertionError):
        assert_bqrs_free_project(project)


def test_o2_default_and_explicit_true_give_the_plan_files(tmp_path):
    for label, overrides in {"default": {}, "true": {"use_bqrs_plans": "true"}}.items():
        project = generate(REPO, tmp_path / label, **overrides)
        assert_layout(project)
        assert yaml.safe_load((project / ".copier-answers.yml").read_text())["use_bqrs_plans"] is True


def template_before_the_question(tmp_path: Path) -> Path:
    """A git template with no use_bqrs_plans question, tagged v0.1.0. v0.1.1 is the current template."""
    tpl = scratch_template(tmp_path, "gittpl")
    current = {rel: (tpl / rel).read_text() for rel in ["copier.yml", "template/CLAUDE.md.jinja", "template/README.md.jinja"]}
    yml = current["copier.yml"]
    yml = re.sub(r"_exclude:.*?\n\n(?=_message_after_copy)", "", yml, flags=re.S)
    yml = re.sub(r"\nuse_bqrs_plans:.*\Z", "\n", yml, flags=re.S)
    old = {"copier.yml": yml}
    for rel in ["template/CLAUDE.md.jinja", "template/README.md.jinja"]:
        old[rel] = remove_use_bqrs_plans_tags(rel, current[rel])
    for rel, text in old.items():
        (tpl / rel).write_text(text)
    git(tpl, "init", "-q", "-b", "main")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.0")
    git(tpl, "tag", "v0.1.0")
    for rel, text in current.items():
        (tpl / rel).write_text(text)
    return tpl


def tag_v011(tpl: Path, also_change_bqrs=False):
    if also_change_bqrs:
        bqrs = tpl / "template/.claude/bqrs.md"
        bqrs.write_text(bqrs.read_text() + "\nA later template change.\n")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.1")
    git(tpl, "tag", "v0.1.1")


def porcelain(project: Path) -> list:
    return git(project, "status", "--porcelain").stdout.splitlines()


def test_o3_an_older_project_updates_with_only_its_answers_file_changed(tmp_path):
    tpl = template_before_the_question(tmp_path)
    tag_v011(tpl)
    project = _generated_repo(tpl, tmp_path / "proj")
    _update(project, "v0.1.1")
    assert porcelain(project) == [" M .copier-answers.yml"]
    assert "use_bqrs_plans: true" in (project / ".copier-answers.yml").read_text()


def test_o3_negative_control_a_template_change_shows_in_the_status(tmp_path):
    tpl = template_before_the_question(tmp_path)
    tag_v011(tpl, also_change_bqrs=True)
    project = _generated_repo(tpl, tmp_path / "proj")
    _update(project, "v0.1.1")
    assert porcelain(project) != [" M .copier-answers.yml"]


def update_with(project: Path, ref: str, **data):
    args = [sys.executable, "-m", "copier", "update", "--defaults", "--quiet", "--vcs-ref", ref]
    for key, value in data.items():
        args += ["--data", f"{key}={value}"]
    run(args, cwd=project)


def test_o4_the_answer_changes_the_first_copy_only(tmp_path):
    tpl = template_before_the_question(tmp_path)
    tag_v011(tpl)
    # true -> false on update: the files stay, CLAUDE.md is untouched.
    keep = _generated_repo(tpl, tmp_path / "keep")
    claude_before = (keep / "CLAUDE.md").read_bytes()
    update_with(keep, "v0.1.1", use_bqrs_plans="false")
    assert_layout(keep)
    assert (keep / "CLAUDE.md").read_bytes() == claude_before
    # false -> true on update: the files appear, CLAUDE.md still does not name them.
    plain = generate(tpl, tmp_path / "plain", vcs_ref="v0.1.1", use_bqrs_plans="false")
    git(plain, "init", "-q", "-b", "main")
    git(plain, "add", "-A")
    git(plain, "commit", "-q", "-m", "project")
    update_with(plain, "v0.1.1", use_bqrs_plans="true")
    assert_layout(plain)
    assert "bqrs" not in (plain / "CLAUDE.md").read_text()
```

**Change 4.** In `README.md` (this repo):

- In "Use the script", the sentence "Copier asks the remaining questions: a one-line description,
  the language, and the source directory." gets a last item: "and whether to include the plan
  files (`use_bqrs_plans`)."
- In "Update a project", after the sentence that ends "including `.claude/docs/plan_settings.md`.",
  add: "`use_bqrs_plans` is read at the first copy. In `copier update`, changing it from `false` to
  `true` adds the three BQRS plan files, and changing it from `true` to `false` leaves them. Neither
  edits `CLAUDE.md` or `README.md`."

**Change 5.** The CI step name gets `O1 to O4`. One `CHANGELOG.md` line:

`- Unreleased — new `use_bqrs_plans` question (default `true`). When `false`, `.claude/bqrs.md`, `.claude/plan_numbering.md` and `.claude/docs/plan_settings.md` are not created, and `CLAUDE.md` and `README.md` do not name them. `copier update` on an existing project keeps the default. Plan: [journal/0008_optional_bqrs_plan_files.md](journal/0008_optional_bqrs_plan_files.md)`

## Verification

| ID | Check | Negative control |
|---|---|---|
| V1 | The full suite passes. On `2b179ba` the count is 69 (60 plus 9). With plans 0005, 0006 and 0007 landed first it is 94. | Each row below. |
| V2 | **O1**: with `use_bqrs_plans=false`, the three files do not exist, the other `REQUIRED` files do, T9 passes, `CLAUDE.md` and `README.md` hold none of `bqrs`, `plan_settings`, `plan_numbering` (any case), and the answers file says `use_bqrs_plans: false`. | Two controls. A scratch template with the `{% if use_bqrs_plans %}` tags removed: the check must fail. A scratch template with one `_exclude` entry deleted, once for each of the three files: the check must fail (3 cases). Observed 2026-12-01. |
| V3 | **O2**: the default answer and `use_bqrs_plans=true` both give the three files, and the answers file says `use_bqrs_plans: true`. | O1 shows that `false` removes them. |
| V4 | **O3**: a project made from a template with no question, updated to the current template with the default answer: `git status --porcelain` is exactly ` M .copier-answers.yml`. | A template that also changes `bqrs.md` in the new version: the status holds more, and the check must fail. |
| V5 | **O4**: `use_bqrs_plans=false` at `copier update` leaves the three files and `CLAUDE.md` untouched. `use_bqrs_plans=true` at `copier update` on a project made with `false` adds the three files, and `CLAUDE.md` still does not name `bqrs`. | The same answer at copy time (O1) removes the files. |
| V6 | The default render equals today's render except one line (`diff -r` of the generated trees: only `.copier-answers.yml`). | Not a test in the suite. Run once, 2026-12-01. |
| V7 | `grep -n "O1" .github/workflows/test.yml` finds the new IDs. | — |

V6 was run once by hand. The suite holds no check that compares two renders. T1 to T9 would catch
a missing file or a dead path in the default render.

## Blockers

### B1 — Generated files name BQRS plan files that no longer exist [resolved]

Resolved 2026-12-01. Both templates wrap the references in `{% if use_bqrs_plans %}`. O1 passes, and its controls (tags removed, and each of the three `_exclude` entries removed) fail.

Without the `{% if use_bqrs_plans %}` wraps, a project made with `use_bqrs_plans=false` has a `CLAUDE.md`
that tells Claude to read `.claude/bqrs.md`, `.claude/docs/plan_settings.md` and
`.claude/plan_numbering.md`, and a `README.md` that names `bqrs.md` twice. None exists. A model
that follows the link finds nothing, and no check reports it today: T9 reads only `CLAUDE.md`, and
only the paths in one section.

Observed 2026-12-01: the O1 control with the tags removed fails the BQRS-free check, and the same
check passes on the wrapped template. With the default answer the wrapped files render
byte-identical to today's (V6).

**Decision (owner, 2026-12-01).** Wrap the two bullets in `CLAUDE.md.jinja` and the two mentions in
`README.md.jinja` in `{% if use_bqrs_plans %}`. Test O1 checks both files for the three names, and T9
checks the `CLAUDE.md` paths. Its controls remove the wraps, and remove one `_exclude` entry at a
time. Tested 2026-12-01.

### B2 — The answer is read at the first copy only [resolved]

Resolved 2026-12-01. The question's help text says "Applies at the first copy only", the README says it, and O4 pins both directions.

Observed 2026-12-01 (Copier 9.19.1, local git template tagged `v0.1.0` and `v0.1.1`).

- **`true` to `false` at `copier update`:** the three BQRS plan files stay. `CLAUDE.md` is unchanged.
  `.copier-answers.yml` says `use_bqrs_plans: false`. `bqrs.md` is now excluded, so later template
  changes to it no longer reach the project.
- **`false` to `true` at `copier update`:** the three files appear. `CLAUDE.md` and `README.md`
  belong to the project (`_skip_if_exists`), so they still do not name the files. `CLAUDE.md`
  has no `bqrs` mention. Claude is never told to read the new files.

In both cases the answers file says one thing and the tree says another. Nothing reports it.

**Decision (owner, 2026-12-01).** Build no mechanism for a change after the first copy. Say it in the `help:` of
the question ("Applies at the first copy only") and in the "Update a project" section of
`README.md`. Pin both directions in test O4. A person who turns BQRS plans on later adds the two
bullets to `CLAUDE.md` by hand.

## Questions

### Q1 — Name and default of the answer

The handoff names the question `use_plans` and sets the default to `true`. SpecKit and other
tools write plans too, so `use_plans` could be read as "plans of any kind". A project that exists
has no answer, so `copier update` uses the default.

**Decision (owner, 2026-12-01).** Name the question `use_bqrs_plans`, with `default: true`. An older project then gets no change
except the answers file (O3, observed 2026-12-01: the three files and the project's edit to
`plan_settings.md` stayed). A default of `false` would exclude `bqrs.md` from later updates of
every existing project.

### Q2 — Tie the default to the language

An Ansible or bash repo is the case that motivates the question. The default could be `false` for
`bash` and `ansible`.

**Decision (owner, 2026-12-01).** No. Keep one default, `true`. A repo of one script can still use BQRS plans, and a
default that depends on another answer is one more rule to read. The person who wants no BQRS plans
answers the question.

### Q3 — The wording that is left in a project without BQRS plans

With `use_bqrs_plans=false`, the generated `README.md` says "Plan before building. Follow
`.claude/conventions.md`." The architecture-map rule in `conventions.md` says which "plan" a module
belongs to, and `known_gaps.md` says "the plan document that tracks it, if any".

**Decision (owner, 2026-12-01).** Leave them. The words describe planning in general, not the BQRS files, and a
repo that plans with another tool reads the same lines. Plan 0010 already reviews the wording of
`conventions.md`.

## Recommendations

In priority order. Each entry is a copy of the solution in its item.

#### B1 — Generated files name BQRS plan files that no longer exist [resolved]

**Decision (owner, 2026-12-01).** Wrap the two bullets in `CLAUDE.md.jinja` and the two mentions in
`README.md.jinja` in `{% if use_bqrs_plans %}`. Test O1 checks both files for the three names, and T9
checks the `CLAUDE.md` paths. Its controls remove the wraps, and remove one `_exclude` entry at a
time. Tested 2026-12-01.

#### B2 — The answer is read at the first copy only [resolved]

**Decision (owner, 2026-12-01).** Build no mechanism for a change after the first copy. Say it in the `help:` of
the question ("Applies at the first copy only") and in the "Update a project" section of
`README.md`. Pin both directions in test O4. A person who turns BQRS plans on later adds the two
bullets to `CLAUDE.md` by hand.

#### Q1 — Name and default of the answer

**Decision (owner, 2026-12-01).** Name the question `use_bqrs_plans`, with `default: true`. An older project then gets no change
except the answers file (O3, observed 2026-12-01: the three files and the project's edit to
`plan_settings.md` stayed). A default of `false` would exclude `bqrs.md` from later updates of
every existing project.

#### Q2 — Tie the default to the language

**Decision (owner, 2026-12-01).** No. Keep one default, `true`. A repo of one script can still use BQRS plans, and a
default that depends on another answer is one more rule to read. The person who wants no BQRS plans
answers the question.

#### Q3 — The wording that is left in a project without BQRS plans

**Decision (owner, 2026-12-01).** Leave them. The words describe planning in general, not the BQRS files, and a
repo that plans with another tool reads the same lines. Plan 0010 already reviews the wording of
`conventions.md`.

## Sequencing

1. This plan needs no other plan. It touches `copier.yml` at three places that plans 0005 (the
   `language` help line) and 0007 (the `language` choices line) do not touch.
2. Land plan 0006 first. Tests O3 and O4 make git repositories and tags. On a machine whose git
   config signs tags, they fail with `no tag message?` until the test isolation is in place.
3. Land the question, `_exclude`, both Jinja wraps, the tests, the two README sentences, the CI
   step name and `CHANGELOG.md` in one commit. The `_exclude` list without the wraps is B1.
4. Do not bundle with plan 0007 or plan 0009. Plan 0009 changes the `source_dir` default by
   language and edits `copier.yml` near `use_bqrs_plans`.
5. Plan 0010 (wording in `conventions.md`) and plan 0011 (the closing message) can follow in any
   order.

## Implementation notes (2026-12-01)

- Suite after this plan: 96 passed (87 plus 9), on a git-free copy (see the notes of plan 0007).
- The README sentence about the questions now reads "...the source directory, and whether to include
  the BQRS plan files (`use_bqrs_plans`)". Plan 0009 and plan 0011 extended it.

## Corrections (2026-12-01)

Found while running V6 of plan 0012 on copies of real projects. The owner approved these corrections on 2026-12-01.

- **`true` to `false` at `copier update` deletes the files.** B2 and the README said the three files
  stay. That held only for a project made before the question existed: there the answer was
  undefined while Copier rendered the old version, and the files were excluded from both renders. For
  a project that has `use_bqrs_plans: true` recorded, which is every project after the first update,
  the update deletes `bqrs.md`, the numbering file and the settings file, and an edit to the settings
  file is lost from the working tree. Observed with a project that had added a line to its settings.
  `false` to `true` still adds the files.
- **The help text and the README sentence are corrected** ("Applies at the first copy only" is gone).
  Test O4 is rewritten: it checks `true` to `false` for a project from before the question, and for a
  project with the answer recorded, and `false` to `true`.
- **The `_exclude` expression had a defect.** `{% if not use_bqrs_plans %}` made the BQRS files look
  project-added in an update from a pre-0008 template, and a changed `bqrs.md` then conflicted. It is
  now `{% if not (use_bqrs_plans | default(true)) %}` (plan 0012, B2, with test R4). The O3 test did
  not see it, because `bqrs.md` was identical in both versions of its template.
- The decision of B2 (build no mechanism, say it in the help text and the README, pin it in O4)
  stands. Only its facts changed.
