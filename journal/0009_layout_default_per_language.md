---
status: done
status_changed: 2026-12-01
type: plan
next: Implemented 2026-12-01 in the working tree, not committed. Owner commits and tags, MINOR (see the implementation notes of 0007 about tags).
---

# Make the source_dir default follow the language

## Summary

The `source_dir` question defaults to `src` for every language. An Ansible repo keeps its code in
`roles/`, `playbooks/` and `inventory/`, not in `src/`. The architecture map would then watch a
directory that does not exist.

This plan makes the default depend on `language`: `.` for `ansible`, `src` for every other answer.
It also fixes the text of the architecture map when `source_dir` ends with a slash: an answer of
`./` renders as `.//` today.

The change is one line in `copier.yml`, two small edits in
`template/.claude/architecture_map.md.jinja`, one small change to the test helper `data_args`, 16
tests, and one README sentence. A project that exists keeps its recorded answer. A project made
with any language except `ansible` generates the same files as today.

This is plan 5 of 7 that come from `journal/misc/npt_handoff_non_python.md` (written 2026-11-30
from the `hostess` repo, against npt `889d1e2`). That note is the source. This plan repeats the
facts it needs. In this plan "handoff P4" means item P4 of that note. It does not mean test P4 of
any other plan.

## Motivation

The handoff says: an Ansible repo keeps code in `roles/`, `playbooks/` and `inventory/`, so the
map rule in `conventions.md` would watch an empty directory. It proposes `.` for `ansible` and
`src` for the rest. It notes that the validator already accepts `.`, and that the map text would
read `./`, which needs a check. It marks the item "not tested". It adds that for a bash command,
`src/<name>` with no extension and mode 755 worked well, and that the template should not create
it.

I tested these points on 2026-12-01, in scratch copies of this repo at `2b179ba` plus the changes of
plans 0005 to 0007 (the `ansible` answer exists only after plan 0007).

- **Who reads `source_dir`.** Only `template/.claude/architecture_map.md.jinja`, in two places: the
  sentence "creates or deletes a file under `{{ source_dir }}/`", and the example row
  `{{ source_dir }}/main`. `copier.yml` holds the question and its validator. The file
  `template/.claude/conventions.md` is static and holds the literal text `{source_dir}` (plan 0010).
  No other file reads the answer.
- **The validator accepts `.`.** Its regex is `^[A-Za-z0-9_./-]+$`. `.`, `./`, `src` and `src/` all
  pass.
- **A templated default works.** With `default: "{% if language == 'ansible' %}.{% else %}src{% endif %}"`
  and `--defaults`, `language=ansible` recorded `source_dir: .`. The other five answers recorded
  `source_dir: src`. The default reads the `language` answer because `language` is asked first.
- **The map text with `.`.** It reads "under `./`" and the row `./main`. That is the check the
  handoff asks for.
- **The map text with a trailing slash is wrong today.** I read two projects the owner made with
  the template. One is an Ansible project that answered `source_dir: ./`. Its map reads "under
  `.//`" and the example row `.//main`. I reproduced it: the unchanged template renders `./` as
  `.//`. `{{ source_dir.rstrip('/') }}` renders `./`, and `src/` renders `src/` instead of
  `src//`.
- **The bash project answered `src`.** Its map row is `src/hostess`. The default `src` is right for
  bash.
- **An existing project keeps its answer.** I made a project from a template with the old default,
  `language=ansible`, which recorded `source_dir: src`. After `copier update` to the new template,
  the answer was still `src`, and the project's edit to `architecture_map.md` was intact. Only
  `.copier-answers.yml` changed (new `_commit`).
- **The other answers generate the same files.** `diff -r` of the generated trees, old template and
  new template, was empty for `python`, `typescript`, `python+typescript`, `other` and `bash` (with
  and without an explicit `src`).
- **Not run:** the question asked in a terminal. `--defaults` renders the default with the same
  answers, and the prompt shows that default, but I did not drive the prompt.

## Scope

In scope:

- `copier.yml`: the `default` of `source_dir`.
- `template/.claude/architecture_map.md.jinja`: `{{ source_dir.rstrip('/') }}` in two places.
- `tests/test_generate.py`: `data_args` skips a value of `None`, and tests D1 to D4.
- `README.md` (this repo): one phrase in the list of questions.
- `.github/workflows/test.yml`: the name of the test step lists test IDs. Add `D1 to D4`.
- One `CHANGELOG.md` line.

Not in scope:

- The literal `{source_dir}` in `conventions.md`, and whether the map rule should skip `journal/` and
  `.claude/` when `source_dir` is `.`: plan 0010 (Q1).
- Creating `src/<name>` or any code file (Q3).
- Changing the validator. It also accepts `..` and a leading `/`. That is the same today.
- Existing projects. They keep their recorded answer.

## Options considered

1. **Leave `src` for every answer.** Rejected. An Ansible repo gets a map that watches nothing.
2. **A default that follows `language`.** Chosen.
3. **A new question, "layout".** Rejected. `source_dir` already holds the answer, and a second
   answer can contradict it.
4. **Allow a list of directories in `source_dir`** (`roles playbooks inventory`). Rejected. The
   validator, the map text and the rule in `conventions.md` all assume one path.
5. **`roles` as the default for `ansible`.** Rejected (Q1).

## Design

Four changes.

**Change 1.** In `copier.yml`, change the default of `source_dir`. `source_dir` stays after
`language`, so `language` is already answered when the default is rendered:

```diff
 source_dir:
   type: str
   help: Directory whose files the architecture map tracks
-  default: src
+  default: "{% if language == 'ansible' %}.{% else %}src{% endif %}"
```

**Change 2.** In `template/.claude/architecture_map.md.jinja`, strip a trailing slash in both
places:

```diff
-creates or deletes a file under `{{ source_dir }}/` (see `.claude/conventions.md`).
+creates or deletes a file under `{{ source_dir.rstrip('/') }}/` (see `.claude/conventions.md`).
 ...
-| _(example)_ Entry point | `{{ source_dir }}/main` | Replace this row. |
+| _(example)_ Entry point | `{{ source_dir.rstrip('/') }}/main` | Replace this row. |
```

**Change 3.** In `tests/test_generate.py`, `data_args` must be able to leave a question
unanswered, so that a test can see the default. Today `ANSWERS` sets `source_dir` to `src`, and
every `generate` call passes it. A value of `None` now means "do not pass this answer":

```diff
     for key, value in answers.items():
+        if value is None:
+            continue
         out += ["--data", f"{key}={value}"]
```

Add the tests at the end of the file. All 16 ran in a scratch copy and passed, with the full suite
(88 of 88, which includes the 12 tests of plan 0007). They use `LANGUAGES` from plan 0007's change
to T1, and `_update` from the existing T2 helpers. Their test IDs are `D1` to `D4`. The IDs `T`,
`N`, `P`, `U` (plan 0005), `G` (plan 0006), `L` (plan 0007) and `O` (plan 0008) are in use:

```python
# --- plan 0009: the source_dir default follows the language, tests D1 to D4 ----------------------

DEFAULT_SOURCE_DIR = {
    "python": "src",
    "typescript": "src",
    "python+typescript": "src",
    "other": "src",
    "bash": "src",
    "ansible": ".",
}


def recorded(project: Path, key: str):
    return yaml.safe_load((project / ".copier-answers.yml").read_text())[key]


def map_text(project: Path) -> str:
    return (project / ".claude/architecture_map.md").read_text()


@pytest.mark.parametrize("language", sorted(DEFAULT_SOURCE_DIR))
def test_d1_the_default_source_dir_follows_the_language(tmp_path, language):
    project = generate(REPO, tmp_path / "p", language=language, source_dir=None)
    assert recorded(project, "source_dir") == DEFAULT_SOURCE_DIR[language]


def test_d1_negative_control_a_plain_src_default_is_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    yml = tpl / "copier.yml"
    yml.write_text(re.sub(r'default: "\{% if language == \'ansible\' %\}.*?\{% endif %\}"', "default: src", yml.read_text()))
    project = generate(tpl, tmp_path / "p", language="ansible", source_dir=None)
    assert recorded(project, "source_dir") != DEFAULT_SOURCE_DIR["ansible"]


def test_d1_every_language_has_a_default_row():
    assert set(DEFAULT_SOURCE_DIR) == set(LANGUAGES)


def test_d1_negative_control_an_unlisted_language_is_caught(tmp_path):
    scratch = tmp_path / "copier.yml"
    scratch.write_text((REPO / "copier.yml").read_text().replace("ansible]", "ansible, rust]"))
    choices = set(yaml.safe_load(scratch.read_text())["language"]["choices"])
    assert choices != set(DEFAULT_SOURCE_DIR)


def test_d2_an_explicit_answer_wins_over_the_default(tmp_path):
    project = generate(REPO, tmp_path / "p", language="ansible", source_dir="roles")
    assert recorded(project, "source_dir") == "roles"
    assert "under `roles/`" in map_text(project)


MAP_PATHS = {".": "./", "./": "./", "src": "src/", "src/": "src/"}


def assert_map_paths(project: Path, expected: str):
    text = map_text(project)
    assert f"under `{expected}`" in text and f"`{expected}main`" in text
    assert "//" not in text


@pytest.mark.parametrize("source_dir", sorted(MAP_PATHS))
def test_d3_the_map_text_has_one_slash(tmp_path, source_dir):
    project = generate(REPO, tmp_path / "p", source_dir=source_dir)
    assert_map_paths(project, MAP_PATHS[source_dir])


def test_d3_negative_control_without_rstrip_a_trailing_slash_doubles(tmp_path):
    tpl = scratch_template(tmp_path)
    page = tpl / "template/.claude/architecture_map.md.jinja"
    page.write_text(page.read_text().replace(".rstrip('/')", ""))
    project = generate(tpl, tmp_path / "p", source_dir="./")
    with pytest.raises(AssertionError):
        assert_map_paths(project, "./")


def test_d4_update_keeps_the_recorded_answer(tmp_path):
    tpl = scratch_template(tmp_path, "gittpl")
    current = {rel: (tpl / rel).read_text() for rel in ["copier.yml", "template/.claude/architecture_map.md.jinja"]}
    old_yml = re.sub(r'default: "\{% if language == \'ansible\' %\}.*?\{% endif %\}"', "default: src", current["copier.yml"])
    (tpl / "copier.yml").write_text(old_yml)
    page = tpl / "template/.claude/architecture_map.md.jinja"
    page.write_text(current["template/.claude/architecture_map.md.jinja"].replace(".rstrip('/')", ""))
    git(tpl, "init", "-q", "-b", "main")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.0")
    git(tpl, "tag", "v0.1.0")
    for rel, text in current.items():
        (tpl / rel).write_text(text)
    git(tpl, "commit", "-q", "-am", "v0.1.1")
    git(tpl, "tag", "v0.1.1")
    project = generate(tpl, tmp_path / "proj", vcs_ref="v0.1.0", language="ansible", source_dir=None)
    assert recorded(project, "source_dir") == "src"
    git(project, "init", "-q", "-b", "main")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "project")
    _update(project, "v0.1.1")
    assert recorded(project, "source_dir") == "src"
    assert git(project, "status", "--porcelain").stdout.splitlines() == [" M .copier-answers.yml"]
```

**Change 4.** In `README.md`, in "Use the script", change "and the source directory." to "and the
source directory (`src`, or `.` for `ansible`)." In `.github/workflows/test.yml`, add `D1 to D4` to
the test step name. One `CHANGELOG.md` line:

`- Unreleased — the `source_dir` default is `.` for the `ansible` answer and `src` for every other answer. The architecture map no longer doubles a trailing slash (`./` gave `.//`). Existing projects keep their recorded answer. Plan: [journal/0009_layout_default_per_language.md](journal/0009_layout_default_per_language.md)`

## Verification

| ID | Check | Negative control |
|---|---|---|
| V1 | The full suite passes. With plan 0007 landed the count before this plan is 72, and with this plan 88. With plans 0005, 0006 and 0008 landed first it is 110 (88, 11, 2 and 9). | Each row below. |
| V2 | **D1**: with `source_dir` not given, the recorded answer is `.` for `ansible` and `src` for each of the other five answers. | A scratch template with the plain default `src`: the `ansible` case must differ. Observed 2026-12-01. |
| V3 | **D1**: the table `DEFAULT_SOURCE_DIR` has a row for every `language` choice, and no other row. | A scratch `copier.yml` with one extra choice: the sets differ. |
| V4 | **D2**: `language=ansible` with `source_dir=roles` records `roles`, and the map reads "under `roles/`". | D1 shows the default differs, so the answer is the cause. |
| V5 | **D3**: for `.`, `./`, `src` and `src/` the map reads "under `./`" or "under `src/`", the row ends in `main`, and the text has no `//`. | A scratch template without `.rstrip('/')`: `./` renders `.//` and the check must fail. Observed 2026-12-01. |
| V6 | **D4**: a project made with the old default (`src` recorded for `ansible`), updated to the new template, still records `src`, and `git status --porcelain` is exactly ` M .copier-answers.yml`. | A project made from the new template records `.` (D1). So the recorded answer, and not the default, held the value. |
| V7 | The new tests run against the old template: `D1[ansible]`, `D3[./]` and `D3[src/]` fail, and D4 errors because the template did not change. The existing tests are not touched. | Observed 2026-12-01: 4 of the 16 fail or error, as they should. |
| V8 | By hand, once, in a terminal: run `copier copy` without `--defaults`, answer `ansible`, and read the default offered for the source directory. | — |

V8 has not been run. The other rows ran in scratch copies on 2026-12-01.

## Blockers

No blockers. A wrong answer here does not make a system quietly incorrect, for three reasons.

- **No existing project changes.** A recorded answer wins over a default. D4 and a manual
  `copier update` (2026-12-01) kept `src` for a project made with the old default. The five answers
  other than `ansible` generate files that are identical to today's.
- **A wrong default shows at once.** The answer is written to `.copier-answers.yml` and to the
  first lines of `architecture_map.md`, which the owner reads and edits on day one. The file is
  project-owned.
- **The default expression cannot run before `language` exists.** `language` is asked first, and it
  has its own default. A reordering that put `source_dir` first would make Copier fail on an
  undefined name, not guess. I did not test that failure.

## Questions

### Q1 — The default for ansible: `.` or `roles`

The handoff proposes `.`. The Ansible project that the owner made with this template answered
`./`, so `.` matches what the owner chose by hand. `roles` is the directory that holds most
Ansible code, but playbooks and inventory live beside it.

The cost of `.`: the sentence in the map says "creates or deletes a file under `./`". That is every
file in the repo, including `journal/` and `.claude/`. The rule in `conventions.md` says "when
unsure, add a row". A repo with `.` will see more rows than one with `roles`. The rule says "a new
module gets a row", so a plan or a note is not a module. This plan does not change the rule.

**Decision (owner, 2026-12-01).** Use `.` for `ansible`, as the handoff proposes and as the owner chose by hand.
`roles` would leave playbooks and inventory out of the map. Plan 0010 rewrites the rule in
`conventions.md`. It should decide there whether the rule skips `journal/` and `.claude/`.

### Q2 — Strip a trailing slash in the map text

An answer of `./` renders as `.//`, and `src/` as `src//`. The owner's Ansible project has `.//` in
its map today (observed 2026-12-01). The handoff asks only that the `.` line be checked.

**Decision (owner, 2026-12-01).** Strip it: write `{{ source_dir.rstrip('/') }}/` in both places of
`architecture_map.md.jinja`. The text then reads `./` and `src/` for either spelling. Test D3 holds
it, with a control that removes `rstrip`. A project that exists keeps its map, because the file is
project-owned, so the owner's `.//` stays until they edit it.

### Q3 — Create a file in `source_dir`

For a bash command, the handoff says `src/<name>` with no extension and mode 755 worked well. It
says the template should not create it. The example row in the map names `src/main`, or `./main`
for `ansible`, and says "Replace this row".

**Decision (owner, 2026-12-01).** Create nothing. The template makes no code for any other language, and a
script's name is the project's choice. The example row stays a placeholder.

### Q4 — Make a new language choose its default on purpose

The Jinja default gives `src` to every answer except `ansible`. A language added later gets `src`
with no check.

**Decision (owner, 2026-12-01).** Keep the table `DEFAULT_SOURCE_DIR` in the tests, with one row per `language`
choice, and fail D1 if the sets differ. Whoever adds a language then writes its row, even if the
row says `src`. The same pattern guards `RUNS_UV_INIT` (plan 0005) and `LANGUAGE_COMMANDS` (plan
0007).

## Recommendations

In priority order. Each entry is a copy of the solution in its item.

#### Q1 — The default for ansible: `.` or `roles`

**Decision (owner, 2026-12-01).** Use `.` for `ansible`, as the handoff proposes and as the owner chose by hand.
`roles` would leave playbooks and inventory out of the map. Plan 0010 rewrites the rule in
`conventions.md`. It should decide there whether the rule skips `journal/` and `.claude/`.

#### Q2 — Strip a trailing slash in the map text

**Decision (owner, 2026-12-01).** Strip it: write `{{ source_dir.rstrip('/') }}/` in both places of
`architecture_map.md.jinja`. The text then reads `./` and `src/` for either spelling. Test D3 holds
it, with a control that removes `rstrip`. A project that exists keeps its map, because the file is
project-owned, so the owner's `.//` stays until they edit it.

#### Q4 — Make a new language choose its default on purpose

**Decision (owner, 2026-12-01).** Keep the table `DEFAULT_SOURCE_DIR` in the tests, with one row per `language`
choice, and fail D1 if the sets differ. Whoever adds a language then writes its row, even if the
row says `src`. The same pattern guards `RUNS_UV_INIT` (plan 0005) and `LANGUAGE_COMMANDS` (plan
0007).

#### Q3 — Create a file in `source_dir`

**Decision (owner, 2026-12-01).** Create nothing. The template makes no code for any other language, and a
script's name is the project's choice. The example row stays a placeholder.

## Sequencing

1. Land plan 0007 first. The `ansible` answer must exist for the default to apply, and the new
   tests use `LANGUAGES` from plan 0007's change to T1.
2. Land plan 0006 first. Test D4 makes git tags, and a machine that signs tags fails them with
   `no tag message?` until the isolation is in place.
3. Land the default, the `rstrip`, the `data_args` change, the tests, the README phrase, the CI step
   name and `CHANGELOG.md` in one commit.
4. This plan edits `copier.yml` at `source_dir`. Plan 0008 appends the `use_bqrs_plans` question
   below it, and plan 0007 edits the `language` line above it. The three do not touch the same
   lines.
5. Land this plan before plan 0010. Plan 0010 rewrites the `{source_dir}` text in `conventions.md`
   and takes the `.` case into account (Q1).

## Implementation notes (2026-12-01)

- Suite after this plan: 112 passed (96 plus 16), on a git-free copy.
- `data_args` skips a value of `None`. No other helper changed.
