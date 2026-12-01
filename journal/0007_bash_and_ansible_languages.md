---
status: done
status_changed: 2026-12-01
type: plan
next: Implemented 2026-12-01 in the working tree, not committed. Owner commits and tags, MINOR (see the implementation notes of 0007 about tags).
---

# Add bash and ansible to the language answers

## Summary

The `language` question has four answers: `python`, `typescript`, `python+typescript` and `other`.
A bash script repo or an Ansible repo must pick `other`. Then `CLAUDE.md` says
`Run tests: _(fill in)_`, and `.gitignore` has no line for Ansible secrets.

This plan adds two answers, `bash` and `ansible`. Each gets its own lines in the Commands block of
`CLAUDE.md`. `ansible` also gets lines in `.gitignore`. `bash` adds nothing to `.gitignore`.
`other` stays as it is. The default stays `python`.

The change is one line in `copier.yml`, two blocks in `template/CLAUDE.md.jinja`, one block in
`template/.gitignore.jinja`, a changed T1 test (two more cases), and ten new tests.

This is plan 3 of 7 that come from `journal/misc/npt_handoff_non_python.md` (written 2026-11-30
from the `hostess` repo, against npt `889d1e2`). That note is the source. This plan repeats the
facts it needs. In this plan "handoff P2" means item P2 of that note. It does not mean test P2 of
plan 0004.

## Motivation

The handoff says `other` "gives an empty Commands block and no ignore lines". Observed 2026-12-01
on `2b179ba`: the block is not empty. `other` prints `- Run tests: _(fill in)_`. It adds no
`.gitignore` lines. A person still has to write every command, and an Ansible repo has no
protection for vault password files.

The handoff proposes this table. It marks it "not tested":

| Answer | Commands block | `.gitignore` additions |
|---|---|---|
| `bash` | `bash -n <file>`, `shellcheck <file>` | None |
| `ansible` | `ansible-playbook --syntax-check <playbook>`, `ansible-lint` | `*.retry`, `.vault_pass*`, `*vault_password*`, `collections/` |

I tested the table 2026-12-01 in scratch clones.

- **Commands:** `uvx --from ansible-core ansible-playbook --syntax-check site.yml` printed
  `playbook: site.yml`. `uvx ansible-lint` passed on the same playbook. Both commands exist as
  written. `shellcheck` is in use in this repo (N10 runs it), and `bash -n scripts/new-project.sh` exited 0.
- **`collections/` hides a source file.** With the line `collections/` in `.gitignore`,
  `git check-ignore -v collections/requirements.yml` reports the file as ignored. That path is the
  usual place for the requirements file of an Ansible repo. `git add -A` skips it with no message.
  With `collections/ansible_collections/` in its place, `collections/requirements.yml` stays
  tracked and `collections/ansible_collections/a/b/x.yml` stays ignored.
- **`.ansible/`:** running the two Ansible commands in a clean directory created
  `.ansible/collections`, `.ansible/modules` and `.ansible/roles`. All three were empty. The
  handoff does not list this directory.
- **`*vault_password*` is broad.** It also ignores `group_vars/vault_password_policy.yml`. The
  line `.vault_pass*` ignores `.vault_pass` and `.vault_pass.txt`. A file `vault.yml` is not
  ignored, which is correct, because an encrypted vault file is meant to be committed.
- **A choice with no Jinja branch gives an empty block.** With `bash` added to `choices` and no
  branch in `CLAUDE.md.jinja`, `copier copy` exited 0 and `## Commands` held no line. Nothing
  reports it.
- **Removing the default breaks `--defaults`.** With `default: python` removed, `copier copy
  --defaults` without `--data language=...` exited 1: `Question "language" is required`. The
  README example and tests N1 to N9 use `--defaults`.
- **The test T1 expects `Run tests`.** It asserts `"Run tests" in commands` for every answer. The
  new answers have no test command, so T1 must change.

## Scope

In scope:

- `copier.yml`: two names in `choices` of `language`.
- `template/CLAUDE.md.jinja`: a Commands block for each new answer.
- `template/.gitignore.jinja`: one block for `ansible`.
- `tests/test_generate.py`: T1 changed, tests L1 to L3 added.
- `.github/workflows/test.yml`: the name of the test step lists test IDs. Add `L1 to L3`.
- One `CHANGELOG.md` line.

Not in scope:

- The default layout for an Ansible repo (`source_dir`): plan 0009.
- Wording in `conventions.md` that fits a script or a playbook: plan 0010.
- The BQRS plan file questions: plan 0008.
- Existing projects. `CLAUDE.md` and `.gitignore` are in `_skip_if_exists`, so `copier update`
  never adds these blocks to a project that exists. A project that wants them copies the lines by
  hand. This comes from reading `copier.yml`. I did not run an update.
- Any file the template creates for `bash` or `ansible`: no script, no playbook, no `ansible.cfg`.
- `README.md` of this repo. Its one mention (line 55) says "the language" and lists no answers.

## Options considered

1. **Leave `other` as it is.** Rejected. Every bash or Ansible repo writes the same two lines by
   hand, and the Ansible `.gitignore` lines are easy to forget.
2. **Add `bash` and `ansible` as answers.** Chosen.
3. **One new answer, `shell+ansible`.** Rejected. A repo that has one does not need the other's
   lines.
4. **Remove the default so that a person must choose.** Rejected (Q1).
5. **A template per language.** Rejected. The files differ in a few lines. The handoff rules this
   out too.

## Design

Four changes.

**Change 1.** In `copier.yml`, add the two names. The question keeps `default: python`:

```yaml
  choices: [python, typescript, python+typescript, other, bash, ansible]
```

**Change 2.** In `template/CLAUDE.md.jinja`, change `{% endif %}` of the `other` block to
`{% endif -%}`, and add two blocks after it. The existing four answers generate byte-identical
files (checked 2026-12-01 with a diff of the whole generated tree, per answer):

```diff
 {% if language == 'other' -%}
 - Run tests: _(fill in)_
-{% endif %}
+{% endif -%}
+{% if language == 'bash' -%}
+- Check syntax (bash): `bash -n <file>`
+- Lint (bash): `shellcheck <file>`
+{% endif -%}
+{% if language == 'ansible' -%}
+- Check syntax (Ansible): `ansible-playbook --syntax-check <playbook>`
+- Lint (Ansible): `ansible-lint`
+{% endif %}
 @.claude/conventions.md
```

Generated output for `bash`:

```
## Commands

- Check syntax (bash): `bash -n <file>`
- Lint (bash): `shellcheck <file>`

@.claude/conventions.md
```

**Change 3.** In `template/.gitignore.jinja`, add this block at the end. The generated file ends
with one blank line, as it does for the other answers:

```jinja
{%- if language == 'ansible' %}
# Ansible
*.retry
.vault_pass*
*vault_password*
collections/ansible_collections/
.ansible/
{% endif %}
```

`bash` gets no block. Its `.gitignore` is identical to the one for `other` (checked 2026-12-01).

**Change 4.** Tests and `CHANGELOG.md` (see Verification). T1 now reads its list of answers from
`copier.yml`, not from a list in the test. A new answer is then tested the day it is added. This
block replaces T1 and adds L1 to L3. It ran in a scratch clone, and passed (72 of 72):

```python
LANGUAGES = yaml.safe_load((REPO / "copier.yml").read_text())["language"]["choices"]


def commands_block(project: Path) -> str:
    return (project / "CLAUDE.md").read_text().split("## Commands", 1)[1].split("\n@", 1)[0]


def assert_has_a_command(commands: str):
    assert any(line.startswith("- ") for line in commands.splitlines()), "empty Commands block"


@pytest.mark.parametrize("language", LANGUAGES)
def test_t1_every_language_generates(tmp_path, language):
    project = generate(REPO, tmp_path / "p", language=language)
    assert_layout(project)
    commands = commands_block(project)
    assert_has_a_command(commands)
    assert ("(Python)" in commands) == ("python" in language)
    assert ("(TypeScript)" in commands) == ("typescript" in language)
```

```python
# --- plan 0007: bash and ansible answers, tests L1 to L3 ---------------------------------------

LANGUAGE_COMMANDS = {
    "bash": ["bash -n <file>", "shellcheck <file>"],
    "ansible": ["ansible-playbook --syntax-check <playbook>", "ansible-lint"],
}
ANSIBLE_IGNORED = ["site.retry", ".vault_pass.txt", "collections/ansible_collections/a/b/x.yml", ".ansible/x"]
ANSIBLE_TRACKED = ["collections/requirements.yml", "group_vars/all/vault.yml", "site.yml"]


@pytest.mark.parametrize("language", sorted(LANGUAGE_COMMANDS))
def test_l1_commands_block_names_the_tools(tmp_path, language):
    commands = commands_block(generate(REPO, tmp_path / "p", language=language))
    for command in LANGUAGE_COMMANDS[language]:
        assert f"`{command}`" in commands


def test_l1_negative_control_a_choice_with_no_branch_has_an_empty_block(tmp_path):
    tpl = scratch_template(tmp_path)
    claude = tpl / "template/CLAUDE.md.jinja"
    claude.write_text(re.sub(r"\{% if language == 'bash' -%\}.*?\{% endif -%\}\n", "", claude.read_text(), flags=re.S))
    project = generate(tpl, tmp_path / "p", language="bash")
    with pytest.raises(AssertionError):
        assert_has_a_command(commands_block(project))


def assert_ansible_ignore_rules(project: Path):
    git(project, "init", "-q", "-b", "main")
    for rel in ANSIBLE_IGNORED + ANSIBLE_TRACKED:
        (project / rel).parent.mkdir(parents=True, exist_ok=True)
        (project / rel).write_text("x")
    for rel in ANSIBLE_IGNORED:
        assert run(["git", "check-ignore", "-q", rel], cwd=project, check=False).returncode == 0, rel
    for rel in ANSIBLE_TRACKED:
        assert run(["git", "check-ignore", "-q", rel], cwd=project, check=False).returncode == 1, rel


def test_l2_ansible_ignores_secrets_and_caches_not_sources(tmp_path):
    assert_ansible_ignore_rules(generate(REPO, tmp_path / "p", language="ansible"))


def test_l2_negative_control_ignoring_all_of_collections_hides_the_requirements_file(tmp_path):
    project = generate(REPO, tmp_path / "p", language="ansible")
    ignore = project / ".gitignore"
    ignore.write_text(ignore.read_text().replace("collections/ansible_collections/", "collections/"))
    with pytest.raises(AssertionError):
        assert_ansible_ignore_rules(project)


@pytest.mark.parametrize("language", [l for l in LANGUAGES if l != "ansible"])
def test_l3_other_answers_get_no_ansible_lines(tmp_path, language):
    project = generate(REPO, tmp_path / "p", language=language)
    text = (project / ".gitignore").read_text()
    assert "Ansible" not in text and ".vault_pass" not in text
```

The `CHANGELOG.md` line:

`- Unreleased — new `language` answers `bash` and `ansible`: a Commands block for each, and Ansible lines in `.gitignore` (retry files, vault password files, installed collections, `.ansible/`). Plan: [journal/0007_bash_and_ansible_languages.md](journal/0007_bash_and_ansible_languages.md)`

In the same commit, plan 0005 needs two rows in `RUNS_UV_INIT`: `"bash": False` and
`"ansible": False`. Its test U2 fails until they exist.

## Verification

| ID | Check | Negative control |
|---|---|---|
| V1 | The full suite passes. On `2b179ba` the count is 72 (60, plus 2 for the two new T1 answers, 3 for L1, 2 for L2, 5 for L3). With plans 0005 and 0006 landed first it is 85. | See each row below. |
| V2 | **T1** for `bash` and `ansible`: the layout holds, and `## Commands` holds a line that starts with `- `. | L1 negative control: remove the `bash` branch from a scratch template. The empty block must fail the check. Observed 2026-12-01. |
| V3 | **L1**: each command in `LANGUAGE_COMMANDS` is in the block. | An `ansible` project checked against the `bash` row, or a missing command, fails the `in` test. |
| V4 | **L2**: in an `ansible` project, `git check-ignore` ignores `site.retry`, `.vault_pass.txt`, `collections/ansible_collections/a/b/x.yml` and `.ansible/x`. It does not ignore `collections/requirements.yml`, `group_vars/all/vault.yml` or `site.yml`. | L2 negative control: put `collections/` in place of `collections/ansible_collections/`. `collections/requirements.yml` is then ignored, and the check must fail. Observed 2026-12-01. |
| V5 | **L3**: the five other answers have no Ansible line. | L2 shows the lines appear for `ansible`. |
| V6 | The four existing answers generate files byte-identical to the files from `2b179ba` (a `diff -r` of the generated trees). | A change to the `other` block that adds a blank line makes the diff non-empty. Not run. |
| V7 | `grep -n "L1" .github/workflows/test.yml` finds the new IDs. | — |
| V8 | By hand, once: run `ansible-playbook --syntax-check` and `ansible-lint` on a small playbook in a generated `ansible` project, and `bash -n` and `shellcheck` on a small script in a generated `bash` project. The commands are the ones in `CLAUDE.md`. | — |

V8 for Ansible ran 2026-12-01 in a scratch directory, not in a generated project. V6 ran once in
the scratch clone and is not a test in the suite.

## Blockers

### B1 — The handoff's `collections/` line hides `collections/requirements.yml` [resolved]

Resolved 2026-12-01. The Ansible block ignores `collections/ansible_collections/`. L2 passes, and its control with `collections/` fails.

Observed 2026-12-01 (`git` 2.34.1). With `collections/` in `.gitignore`, `git check-ignore -v
collections/requirements.yml` names the file as ignored, with the rule `collections/`. The
requirements file lives there in many Ansible repos. `git add -A` then skips it with no message,
and a clone of the repo cannot install its collections.

With `collections/ansible_collections/` in its place, `collections/requirements.yml` is tracked, and
`collections/ansible_collections/a/b/x.yml` is ignored. Collections that `ansible-galaxy` installs
under `collections/` go in `collections/ansible_collections/`.

**Decision (owner, 2026-12-01).** Write `collections/ansible_collections/` in the Ansible block of
`.gitignore.jinja`, not `collections/`. Test L2 checks that the requirements file is not ignored
and that an installed collection is. Its negative control puts `collections/` back, and the check
must fail. Tested 2026-12-01.

### B2 — A new answer with no Commands branch gives an empty block and exit 0 [resolved]

Resolved 2026-12-01. T1 reads its answers from `copier.yml` and asserts a command line. L1 passes, and its control (no `bash` branch) fails.

Observed 2026-12-01. With `bash` in `choices` and no `bash` branch in `CLAUDE.md.jinja`,
`copier copy` exited 0 and `CLAUDE.md` had `## Commands` with no line below it. The Jinja `if`
chain has no `else`. Test T1 does not see it today: it holds a fixed list of four answers, and its
assertion `"Run tests" in commands` could not pass for `bash` or `ansible` anyway.

**Decision (owner, 2026-12-01).** T1 reads its answers from `choices` in `copier.yml` and asserts that the
Commands block holds at least one line that starts with `- `. It replaces the assertion on
`Run tests`. Test L1 checks the exact commands for `bash` and `ansible`. L1's negative control
removes the `bash` branch from a scratch template, and the empty-block check must fail. Tested
2026-12-01. A later answer then fails T1 until its branch exists.

## Questions

### Q1 — Keep `python` as the default answer

The handoff offers two choices: keep `python` as the default, or remove the default so a person
must choose. Removing it also stops a person from getting Python by pressing Enter on a bash repo.

**Decision (owner, 2026-12-01).** Keep `default: python`. With the default removed, `copier copy --defaults`
without `--data language=...` exits 1 (`Question "language" is required`, observed 2026-12-01). The
README example and tests N1 to N9 use `--defaults`. The question already lists every choice when a
person is asked.

### Q2 — Wording of the Commands lines

The block has two lines per answer. The handoff names the commands, and gives no label. The
Python line is `Run tests (Python): `uv run pytest``. The new answers have no test command. The
placeholders `<file>` and `<playbook>` appear as written in a generated `CLAUDE.md`.

**Decision (owner, 2026-12-01).** Use the labels `Check syntax (bash)`, `Lint (bash)`, `Check syntax (Ansible)`
and `Lint (Ansible)`, with the commands from the handoff and the placeholders as written. A person
replaces `<file>` and `<playbook>` with real paths, as they replace `_(fill in)_` for `other`.

### Q3 — Also ignore `.ansible/`

The handoff does not list `.ansible/`. Running `ansible-playbook --syntax-check` and `ansible-lint`
created `.ansible/collections`, `.ansible/modules` and `.ansible/roles` in a clean directory
(2026-12-01). All three were empty, so git saw nothing. I did not observe a file inside. These two
are the commands that the Commands block names.

**Decision (owner, 2026-12-01).** Add `.ansible/` to the Ansible block. Running the two commands of the Commands
block together created it (I did not run them one by one). It is a directory that tools manage,
not a source directory, and a person does not commit it. Files inside it were not observed, so the
benefit is unproven.

### Q4 — Keep the broad `*vault_password*` line

The line ignores any file whose name holds `vault_password`. It also ignores
`group_vars/vault_password_policy.yml` (observed 2026-12-01). It does not ignore `vault.yml`. A
narrower line, such as `.vault_pass*` alone, would not protect a file named `vault_password.txt`.

**Decision (owner, 2026-12-01).** Keep both lines, `.vault_pass*` and `*vault_password*`, as in the handoff. A
committed vault password is the worse error, and a person finds an ignored source file the first
time `git status` omits it. `git add -f` overrides the line. Test L2 holds the line by checking
`.vault_pass.txt`, not the false positive.

## Recommendations

In priority order. Each entry is a copy of the solution in its item.

#### B1 — The handoff's `collections/` line hides `collections/requirements.yml` [resolved]

**Decision (owner, 2026-12-01).** Write `collections/ansible_collections/` in the Ansible block of
`.gitignore.jinja`, not `collections/`. Test L2 checks that the requirements file is not ignored
and that an installed collection is. Its negative control puts `collections/` back, and the check
must fail. Tested 2026-12-01.

#### B2 — A new answer with no Commands branch gives an empty block and exit 0 [resolved]

**Decision (owner, 2026-12-01).** T1 reads its answers from `choices` in `copier.yml` and asserts that the
Commands block holds at least one line that starts with `- `. It replaces the assertion on
`Run tests`. Test L1 checks the exact commands for `bash` and `ansible`. L1's negative control
removes the `bash` branch from a scratch template, and the empty-block check must fail. Tested
2026-12-01. A later answer then fails T1 until its branch exists.

#### Q1 — Keep `python` as the default answer

**Decision (owner, 2026-12-01).** Keep `default: python`. With the default removed, `copier copy --defaults`
without `--data language=...` exits 1 (`Question "language" is required`, observed 2026-12-01). The
README example and tests N1 to N9 use `--defaults`. The question already lists every choice when a
person is asked.

#### Q2 — Wording of the Commands lines

**Decision (owner, 2026-12-01).** Use the labels `Check syntax (bash)`, `Lint (bash)`, `Check syntax (Ansible)`
and `Lint (Ansible)`, with the commands from the handoff and the placeholders as written. A person
replaces `<file>` and `<playbook>` with real paths, as they replace `_(fill in)_` for `other`.

#### Q3 — Also ignore `.ansible/`

**Decision (owner, 2026-12-01).** Add `.ansible/` to the Ansible block. Running the two commands of the Commands
block together created it (I did not run them one by one). It is a directory that tools manage,
not a source directory, and a person does not commit it. Files inside it were not observed, so the
benefit is unproven.

#### Q4 — Keep the broad `*vault_password*` line

**Decision (owner, 2026-12-01).** Keep both lines, `.vault_pass*` and `*vault_password*`, as in the handoff. A
committed vault password is the worse error, and a person finds an ignored source file the first
time `git status` omits it. `git add -f` overrides the line. Test L2 holds the line by checking
`.vault_pass.txt`, not the false positive.

## Sequencing

1. Land plan 0005 first. Before it, the script runs `uv init` for every answer. A `bash` or
   `ansible` project would then get `pyproject.toml`, `.python-version` and `src/<name>/`. That is
   the defect that plan 0005 fixes. Plan 0005 needs no script change for these names, because
   neither contains `python`.
2. In the same commit as this plan, add `"bash": False` and `"ansible": False` to `RUNS_UV_INIT`
   (plan 0005, test U2). If the rows are missing, U2 fails. That is U2 doing its job.
3. Land the `copier.yml` choices, the two template files, the T1 change, L1 to L3, the CI step name
   and `CHANGELOG.md` in one commit. A choice without its Commands branch gives the empty block
   in B2.
4. Plan 0006 is not required first. It is better first: the 12 new tests then fail only for their
   own reasons on a machine that signs tags.
5. Do not bundle with plan 0008. Both edit `copier.yml`, in different places. Plan 0009 changes the
   `source_dir` default for `ansible`, so it needs the answer to exist: it lands after this plan.

## Implementation notes (2026-12-01)

- The suite count after this plan is 87, not the 85 in V1: U1 of plan 0005 runs the script for each
  row of `RUNS_UV_INIT`, and this plan added two rows (`bash`, `ansible`).
- Plan 0005's test U2 had a control that turned `other]` into `other, bash]` in `copier.yml`. After
  this plan the choices line ends in `ansible]`, so that replace did nothing and the control failed.
  The control now turns `ansible]` into `ansible, rust]`. This is the one edit to a test of an
  earlier plan beyond the two new rows.
- **Where the tests read the template.** In this git repository, `copier copy <repo>` with no
  `--vcs-ref` uses the latest tag, `v0.1.0`, which points at `889d1e2`, not the working tree. So
  `generate(REPO, ...)` does not see uncommitted template changes, and does not see committed ones
  until a newer tag exists. CI has no tags (a shallow checkout), so it uses `HEAD`. I ran the suite on
  a git-free copy of the working tree (`rsync --exclude .git`), where Copier reads the files. All
  later plans were checked the same way. In the repository itself, 21 tests fail until a new tag
  exists, and all 21 need a template change of plans 0007 to 0011.
