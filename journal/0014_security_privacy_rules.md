---
status: done
status_changed: 2026-12-04
type: plan
next: Approved by the owner 2026-12-04 (B1 to B5, Q1 to Q6, all as recommended) and implemented in the working tree, not committed. Owner commits, then tags a MINOR release (Q6), reinstalls npt-copier from the tag, and runs V10.
---

# Add security and privacy rules to the template, and keep the git author out of `pyproject.toml`

## Summary

No file that a generated `CLAUDE.md` loads tells Claude to keep identifiers out of tracked files. In
one session Claude kept IP addresses, SSH aliases and key paths out of its documents by its own
judgment. A later session can make the other choice. Separately, `npt-copier` runs `uv init`, and
`uv init` writes the name and email of the git config into `pyproject.toml`. These are the findings
of [the handoff note](misc/npt_handoff_security_privacy.md) (F1 to F7, proposals P1 to P6).

This BQRS plan takes the handoff's proposals, with five corrections that the prototype found:

1. **The rule file is imported from `.claude/conventions.md`, not from `CLAUDE.md`** (B1).
   `CLAUDE.md` is in `_skip_if_exists`, so `copier update` never adds an import to it. An older
   project would get the file and never load it.
2. **That import is `@security_privacy.md`** (B2). Claude Code resolves an import path relative to
   the file that holds it. `@.claude/security_privacy.md` in `conventions.md` loads nothing, and
   nothing says so.
3. **The check before a task is finished scans staged files before the first commit** (B3). The
   handoff's file list skips them.
4. **Claude checks a file with `git check-ignore` before it writes a private value to it**, and
   `npt-copier` adds the private-notes lines to an existing `.gitignore` (B4). Without this, an older
   or adopted project does not ignore the private directory that the rules point to.
5. **A test gives `uv init` a git identity** (B5). The suite hides the git config (plan 0006), so a
   test without one passes on the old script.

The private directory is `journal/private/`, not `journal/secret/` (Q1). The change is one new
template file, one `.gitkeep`, edits to five template files and to `scripts/new-project.sh`, 18
tests (E1 to E7), README and CHANGELOG text, and the CI step name.

## Motivation

The handoff was written on 2026-12-04 from a project generated with npt `v0.1.0`. It reports seven
findings in five local repositories (F1 to F7). Two are about npt itself:

- **F5 to F7: the template has no rule and no place.** Tracked docs in a generated project name key
  paths that the owner's own private checklist keeps out of git. Each project invents its own
  private-notes directory, or puts private notes in `journal/misc/`, which is tracked.
- **F6: npt writes personal data.** Line 182 of `scripts/new-project.sh` runs
  `uv init --no-workspace .`, and `uv init` fills `authors` from the git config. `SECURITY.md` counts
  "anything that writes a secret or personal data into a generated project" as a security problem.

Observed 2026-12-04 on this machine, at `1394b5a`:

- **`uv init` writes the email.** With uv 0.12.23 and a git config that holds a name and an email,
  `uv init --no-workspace .` wrote `authors = [{ name = "...", email = "..." }]`. With
  `--author-from none` it wrote no `authors` line, and no other file held the name or the email.
- **The tests cannot see this.** `tests/conftest.py` sets `GIT_CONFIG_GLOBAL` to `/dev/null`. With
  that, plain `uv init` also wrote no `authors` line.
- **`--author-from` first appears in uv 0.4.20.** It is absent in 0.4.0, 0.4.10, 0.4.12, 0.4.14,
  0.4.16, 0.4.18 and 0.4.19, and present in 0.4.20, 0.4.30 and 0.5.0. uv 0.4.10 exits 2 with
  "unexpected argument '--author-from' found".
- **An import in `conventions.md` loads, and its path is relative to `conventions.md`.** In a
  scratch project, `CLAUDE.md` imported `.claude/conventions.md`, and that file held two lines:
  `@security_relative.md` and `@.claude/security_rootpath.md`, each file with its own marker word.
  `claude -p` (Claude Code 2.1.333) reported the marker of the first file and not of the second, in
  two runs. A first try in a directory outside the trusted workspace loaded no project `CLAUDE.md`
  at all, so the test ran inside the workspace.
- **`copier update` does not change `CLAUDE.md` or `.gitignore`.** Both are in `_skip_if_exists`
  (`copier.yml`). The handoff's Q4 expects the update to bring the new file. It does, but without
  the import in `CLAUDE.md` (E6 negative control).
- **`npt-copier` does not add new ignore lines to an adopted directory.** `ensure_gitignore_lines`
  appends only `.env`, `.env.*` and `.claude/settings.local.json` when the directory already had a
  `.gitignore`.
- **The handoff's check misses a staged file.** In a repository with no commit, `git diff
  --name-only HEAD` fails ("ambiguous argument 'HEAD'"), and `git ls-files --others
  --exclude-standard` does not list a staged file. A staged file that held an IP was not scanned.
  After a delete, the draft gave grep the deleted path.
- **T9 needs the private directory to exist.** `assert_paths_resolve` checks that every path in
  backticks in "How this file is organized" exists in the generated project. Copier makes no empty
  directory, so `journal/private/` needs a file. The rule `journal/private/` would ignore that file
  too, and a clone would have no directory. The rules `journal/private/*` and
  `!journal/private/.gitkeep` keep the file and ignore everything else, also in a subdirectory.
- **`reports/` matches at any depth.** Without a leading slash it also ignores
  `roles/web/files/reports/x.txt` (E3 negative control).
- **In a Claude Code shell, `grep` is a function that runs ugrep.** `xargs` runs the `grep` on
  `PATH` (GNU grep 3.7 here). The check in Change 1 calls `grep` through `xargs`, and GNU grep found
  an IP, an email address, a home path and a private-key header in a test file.

**Prototype.** On a git-free copy of `1394b5a` with Changes 1 to 7, the full suite passed: 197 of
197 (179 before, 18 new). `shellcheck` 0.10.0.1 passed on `scripts/new-project.sh`, and
`detect-secrets` 1.5.0 (the CI secret scan) passed on the new and changed files. The README and
CHANGELOG text (Changes 8 and 9) was not in the prototype.

## Scope

In scope:

- `template/.claude/security_privacy.md` (new) and `template/journal/private/.gitkeep` (new, empty).
- `template/.claude/conventions.md`, `template/CLAUDE.md.jinja`, `template/.gitignore.jinja`,
  `template/.claude/docs/environment.md`, `template/README.md.jinja`.
- `scripts/new-project.sh`: `--author-from none`, and two more lines in `ensure_gitignore_lines`.
- `tests/test_generate.py`: tests E1 to E7, and changes to `REQUIRED`, `SECRET_LINES`, `script()`,
  `ANSIBLE_IGNORED`, `ANSIBLE_TRACKED` and `VOCABULARY_FILES`.
- `README.md`, `CHANGELOG.md`, and the name of the test step in `.github/workflows/test.yml`.

Not in scope:

- The five repositories behind F1 to F7. They belong to their owner, and the handoff does not ask
  npt to change them.
- A hook or a CI job in generated projects (Q4).
- IPv6 addresses, cloud account IDs and host names in the check. They have no simple pattern. The
  table in the rule file still names them.
- Rewriting history, in npt or in a generated project. The rule file says to tell the owner.
- Existing `pyproject.toml` files. The README tells the owner how to remove the line (Change 8).
- Rules for the npt repository itself. npt has no `CLAUDE.md`. Its CI already runs a secret scan.

## Options considered

1. **Import the rule file from `CLAUDE.md`** (handoff P1). Rejected: an older project never gets
   the import (B1).
2. **Put the rules in a section of `conventions.md`.** It works on update and needs no nested
   import. Rejected (Q2): it doubles a file that says "keep this file small".
3. **A separate file, imported at the end of `conventions.md`.** Chosen (B1, B2, Q2).
4. **A pre-commit hook that runs the check.** Not now (Q4).
5. **`journal/private/` as a plain ignored directory with no file in it.** Rejected: T9 fails, and
   a clone has no directory to show where private notes go.

## Design

Nine changes.

**Change 1.** New file `template/.claude/security_privacy.md`. It is template-owned: it is not in
`_skip_if_exists`, so `copier update` changes it. It passes the scrub gate (T5) and the vocabulary
test (R1). 54 lines:

````markdown
# Security and privacy (standing rules)

This file is always loaded: `.claude/conventions.md` imports it. Treat every tracked file as
public, even when the repository has no remote yet.

## What never goes in a tracked file

| Kind | Examples | Put it instead in |
|---|---|---|
| Secrets | passwords, API tokens, private keys, passphrases, vault passwords | the environment, a secret manager, or a gitignored `.env` |
| Infrastructure identifiers | IP addresses, SSH aliases, server and account IDs, host key and SSH key fingerprints, internal host names | `journal/private/`, or a gitignored inventory or report |
| Personal data | email addresses, phone numbers, postal addresses | nowhere, unless the owner asks |
| Local machine layout | absolute home paths, key file paths, local user names | write `~/...` or a placeholder; keep key paths in `journal/private/` |

Public facts are allowed: the project's public domain names and public URLs. Commit messages and
pull request descriptions follow the same rules. They are public too, and harder to change than a
file.

## Before you write a private value to a file

Run `git check-ignore -q <file>`. Exit code 0 means git ignores the file. Any other exit code means
stop: do not write the value, and tell the owner. A project made from an older template may not
ignore `journal/private/` yet.

## How to write about a private value in a tracked file

- Use a placeholder: `<vps-ip>`, `<deploy-key>`, `<admin-user>`.
- Refer to a private file by its section ("section 3 in journal/private/hosts.md"). Never copy its
  values into a tracked file.
- For a value that a tool needs, commit a `*.example` file with placeholders, and gitignore the
  real file.
- In a report or a log that you keep, record a key's fingerprint, never the key.

## Before calling a task finished

Run this, and read each hit. It checks every changed, staged and new file that git does not ignore,
also before the first commit. No output and exit code 1 mean no hits. Version numbers such as
`1.2.3.4` match the first pattern.

```bash
cd "$(git rev-parse --show-toplevel)" &&
  { git diff --name-only --diff-filter=d HEAD 2>/dev/null || git ls-files; git ls-files --others --exclude-standard; } |
  sort -u | tr '\n' '\0' | xargs -0 grep -nHE \
    -e '\b([0-9]{1,3}\.){3}[0-9]{1,3}\b' \
    -e '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' \
    -e '(/home|/Users)/[^/[:space:]]+/' \
    -e 'BEGIN [A-Z ]*PRIVATE KEY'
```

## When a value is already in git

Do not rewrite history on your own. Tell the owner which file and which kind of value, without
repeating the value. For a secret, rotate it: removing it from history is not enough. Before the
first push to a public remote, the owner can rewrite local history cheaply.
````

Differences from the handoff's draft:

- The first line says how the file loads (B1).
- New section "Before you write a private value to a file" (B4).
- `journal/private/` in place of `journal/secret/` (Q1).
- The section example names a file under `journal/private/`, not a file of another project.
- The check: one `grep` over one file list. The list falls back to `git ls-files` when there is no
  `HEAD`, drops deleted files, and the command first moves to the top of the work tree (B3). It
  says what "no hits" looks like.
- "Commit messages and PR descriptions" is two sentences under the table, not its own section.

**Change 2.** `template/.claude/conventions.md`: a section at the end, with the import.

```diff
@@ -48,3 +48,10 @@
   wrong later be quietly incorrect, or only a missed chance to know history? Only the first
   belongs here.
 - Target size for `CLAUDE.md`: under about 300 lines. If it grows past that, audit before adding.
+
+## Security and privacy (standing preference)
+
+The rules are in `.claude/security_privacy.md`. This file imports it, so it loads on every task. An
+import path is relative to the file that holds it.
+
+@security_privacy.md
```

**Change 3.** `template/CLAUDE.md.jinja`: two lines in the orientation list, and a note on
`journal/misc/`. No new `@` line (B1).

```diff
@@ -20,6 +20,8 @@
   section, how to maintain this file and the architecture map.
 - **`.claude/architecture_map.md`** (always loaded, imported below) — where each capability lives
   in code. Read it before touching code.
+- **`.claude/security_privacy.md`** (always loaded, imported by `.claude/conventions.md`) — what
+  never goes in a tracked file, and the check to run before a task is finished.
 {% if use_bqrs_plans -%}
@@ -33,7 +35,9 @@
   area that might already have a known gap.
 - **`journal/CHANGELOG.md`** — one line per feature or design change, newest first, each linking
   to its plan or spec, or to a summary of how it came to be.
-- **`journal/misc/`** — free-form notes.
+- **`journal/misc/`** — free-form notes. Tracked: nothing private goes here.
+- **`journal/private/`** — private notes, ignored by git: hosts, key paths, anything that
+  `.claude/security_privacy.md` keeps out of tracked files.
```

**Change 4.** `template/.gitignore.jinja`, and a new empty `template/journal/private/.gitkeep`. The
private-notes lines are for every language. The Ansible lines are in the `ansible` block (Q3).

```diff
@@ -2,6 +2,10 @@
 .env
 .env.*
 .claude/settings.local.json
+
+# Private notes (see .claude/security_privacy.md)
+journal/private/*
+!journal/private/.gitkeep
 {% if language in ['python', 'python+typescript'] %}
@@ -27,4 +31,7 @@
 *vault_password*
 collections/ansible_collections/
 .ansible/
+# the real inventory and run reports hold IPs; commit inventory/hosts.yml.example
+inventory/hosts.yml
+/reports/
 {% endif %}
```

**Change 5.** `template/.claude/docs/environment.md` (handoff P5) and `template/README.md.jinja`.
Both are in `_skip_if_exists`, so only new projects get them.

```diff
--- a/template/.claude/docs/environment.md
-- Secrets: how they reach the process, and which ones do not _(fill in)_
+- Secrets and private identifiers: how they reach the process, and which file under
+  `journal/private/` holds the ones a human needs _(fill in)_
--- a/template/README.md.jinja
 | `journal/misc/` | Free-form notes. |
+| `journal/private/` | Private notes. Git ignores everything here except `.gitkeep`. |
 | `journal/CHANGELOG.md` | One line per change, newest first. |
```

**Change 6.** `scripts/new-project.sh` (handoff P3, and B4).

```diff
@@ -73,10 +73,10 @@
-# Append, never remove: make sure .gitignore keeps secrets and local settings out of git.
+# Append, never remove: make sure .gitignore keeps secrets, private notes and local settings out of git.
 ensure_gitignore_lines() {
   local line first=1
-  for line in '.env' '.env.*' '.claude/settings.local.json'; do
+  for line in '.env' '.env.*' '.claude/settings.local.json' 'journal/private/*' '!journal/private/.gitkeep'; do
     if ! grep -qxF -- "$line" .gitignore 2>/dev/null; then
       if [ "$first" -eq 1 ]; then
@@
-        printf '# Secrets and local Claude Code settings (added by npt-copier)\n' >>.gitignore
+        printf '# Secrets, private notes and local Claude Code settings (added by npt-copier)\n' >>.gitignore
@@ -179,7 +179,8 @@
   elif [[ -z $lang || $lang == *python* ]]; then
     [[ -n $lang ]] || printf 'no language answer: running uv init\n'
-    uv init --no-workspace .
+    # --author-from none: no name or email from the git config goes into pyproject.toml.
+    uv init --no-workspace --author-from none .
```

**Change 7.** Tests in `tests/test_generate.py`. IDs `E1` to `E7`. `S` is not used, because
`conventions.md` uses `S8` for a section, and `V` is used for verification rows.

Changes to shared lists and helpers:

```diff
 REQUIRED = [
     ".claude/conventions.md",
+    ".claude/security_privacy.md",
     ...
     "journal/misc/.gitkeep",
+    "journal/private/.gitkeep",
 ]
-SECRET_LINES = [".env", ".env.*", ".claude/settings.local.json"]
+SECRET_LINES = [".env", ".env.*", ".claude/settings.local.json", "journal/private/*", "!journal/private/.gitkeep"]
-def script(args, cwd: Path, repo: Path, check=False):
-    env = {**os.environ, "NPT_REPO_URL": str(repo)}
+def script(args, cwd: Path, repo: Path, check=False, extra_env=None):
+    env = {**os.environ, "NPT_REPO_URL": str(repo), **(extra_env or {})}
-ANSIBLE_IGNORED = ["site.retry", ".vault_pass.txt", "collections/ansible_collections/a/b/x.yml", ".ansible/x"]
-ANSIBLE_TRACKED = ["collections/requirements.yml", "group_vars/all/vault.yml", "site.yml"]
+ANSIBLE_IGNORED = ["site.retry", ".vault_pass.txt", "collections/ansible_collections/a/b/x.yml", ".ansible/x",
+                   "inventory/hosts.yml", "reports/run.json"]
+ANSIBLE_TRACKED = ["collections/requirements.yml", "group_vars/all/vault.yml", "site.yml",
+                   "inventory/hosts.yml.example", "roles/web/files/reports/x.txt"]
 VOCABULARY_FILES = [
     ".claude/conventions.md",
+    ".claude/security_privacy.md",
```

With `SECRET_LINES` changed, N1 checks that the template `.gitignore` has the two lines, and N2
checks that the script appends them to an adopted `.gitignore`. With the Ansible lists changed, L2
checks the new rules and that the example inventory and a role file stay tracked.

New tests, at the end of the file:

```python
# --- plan 0014: security and privacy rules, tests E1 to E7 ---------------------------------------

RULES_PATH = ".claude/security_privacy.md"
PRIVATE_NOTE = "journal/private/hosts.md"
PRIVATE_KEEP = "journal/private/.gitkeep"


def loaded_files(project: Path) -> list:
    """The files Claude Code loads from CLAUDE.md: each @ line, relative to the file that holds it."""
    project = project.resolve()
    seen, todo = [], [project / "CLAUDE.md"]
    while todo:
        path = todo.pop(0)
        seen.append(str(path.relative_to(project)))
        if not path.is_file():
            continue
        for target in re.findall(r"^@(\S+)", path.read_text(), re.MULTILINE):
            child = (path.parent / target).resolve()
            if child.is_relative_to(project) and str(child.relative_to(project)) not in seen:
                todo.append(child)
    return seen


def assert_rules_loaded(project: Path):
    files = loaded_files(project)
    assert RULES_PATH in files, files
    missing = [f for f in files if not (project / f).is_file()]
    assert not missing, f"an import does not resolve: {missing}"


def test_e1_the_rules_load_from_conventions(tmp_path):
    project = generate(REPO, tmp_path / "p")
    assert_rules_loaded(project)
    assert "security_privacy" not in "".join(re.findall(r"^@.*", (project / "CLAUDE.md").read_text(), re.M))


def test_e1_negative_control_a_root_relative_import_in_conventions_is_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    conv = tpl / "template/.claude/conventions.md"
    conv.write_text(conv.read_text().replace("@security_privacy.md", "@.claude/security_privacy.md"))
    with pytest.raises(AssertionError):
        assert_rules_loaded(generate(tpl, tmp_path / "p"))


def assert_private_dir_ignored(project: Path):
    if not (project / ".git").exists():
        git(project, "init", "-q", "-b", "main")
    (project / PRIVATE_NOTE).write_text("x")
    assert (project / PRIVATE_KEEP).is_file()
    assert run(["git", "check-ignore", "-q", PRIVATE_NOTE], cwd=project, check=False).returncode == 0
    assert run(["git", "check-ignore", "-q", PRIVATE_KEEP], cwd=project, check=False).returncode == 1


@pytest.mark.parametrize("language", LANGUAGES)
def test_e2_private_notes_are_ignored_and_the_directory_is_kept(tmp_path, language):
    assert_private_dir_ignored(generate(REPO, tmp_path / "p", language=language))


def test_e2_negative_control_a_plain_directory_rule_hides_the_gitkeep(tmp_path):
    project = generate(REPO, tmp_path / "p")
    ignore = project / ".gitignore"
    ignore.write_text(ignore.read_text().replace("journal/private/*", "journal/private/"))
    with pytest.raises(AssertionError):
        assert_private_dir_ignored(project)


def test_e3_negative_control_an_unanchored_reports_rule_hides_a_role_file(tmp_path):
    project = generate(REPO, tmp_path / "p", language="ansible")
    ignore = project / ".gitignore"
    ignore.write_text(ignore.read_text().replace("/reports/", "reports/"))
    with pytest.raises(AssertionError):
        assert_ansible_ignore_rules(project)


def git_identity(tmp_path: Path) -> dict:
    config = tmp_path / "identity.gitconfig"
    config.write_text("[user]\n\tname = Test Person\n\temail = person@example.invalid\n")
    return {"GIT_CONFIG_GLOBAL": str(config)}


def assert_no_author(project: Path):
    text = (project / "pyproject.toml").read_text()
    assert "@" not in text and "authors" not in text, text


@needs_uv
def test_e4_uv_init_writes_no_author_from_the_git_config(tmp_path):
    repo, shas = npt_repo(tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    script(["proj", shas[1], *PASS_THROUGH], work, repo, check=True, extra_env=git_identity(tmp_path))
    assert_no_author(work / "proj")


@needs_uv
def test_e4_negative_control_the_old_uv_init_writes_the_email(tmp_path):
    project = tmp_path / "old"
    project.mkdir()
    env = {**os.environ, **git_identity(tmp_path)}
    subprocess.run(["uv", "init", "-q", "--no-workspace", "."], cwd=project, env=env, check=True)
    with pytest.raises(AssertionError):
        assert_no_author(project)


@needs_uv
def test_e5_an_adopted_directory_ignores_private_notes(tmp_path):
    repo, shas = npt_repo(tmp_path)
    work = tmp_path / "work"
    project = work / "bare"
    project.mkdir(parents=True)
    (project / ".gitignore").write_text("mine.log\n")
    script(["bare", shas[1], *PASS_THROUGH], work, repo, check=True)
    assert_private_dir_ignored(project)


@needs_uv
def test_e5_negative_control_without_the_script_lines_notes_are_tracked(tmp_path):
    repo, shas = npt_repo(tmp_path)
    work = tmp_path / "work"
    project = work / "bare"
    project.mkdir(parents=True)
    (project / ".gitignore").write_text("mine.log\n")
    script(["bare", shas[1], *PASS_THROUGH], work, repo, check=True)
    ignore = project / ".gitignore"
    ignore.write_text("".join(l for l in ignore.read_text().splitlines(True) if "journal/private" not in l))
    with pytest.raises(AssertionError):
        assert_private_dir_ignored(project)


def template_before_the_rules(tmp_path: Path, import_in_claude_md=False) -> Path:
    """A git template without the rules, tagged v0.1.0. v0.1.1 adds them, in conventions.md or in CLAUDE.md."""
    tpl = scratch_template(tmp_path, "gittpl")
    rules = tpl / "template" / RULES_PATH
    conv = tpl / "template/.claude/conventions.md"
    claude = tpl / "template/CLAUDE.md.jinja"
    current = {p: p.read_text() for p in (rules, conv, claude)}
    rules.unlink()
    conv.write_text(current[conv].split("\n## Security and privacy")[0] + "\n")
    git(tpl, "init", "-q", "-b", "main")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.0")
    git(tpl, "tag", "v0.1.0")
    for path, text in current.items():
        path.write_text(text)
    if import_in_claude_md:
        conv.write_text(current[conv].split("\n## Security and privacy")[0] + "\n")
        claude.write_text(current[claude] + "@.claude/security_privacy.md\n")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.1")
    git(tpl, "tag", "v0.1.1")
    return tpl


def test_e6_an_older_project_loads_the_rules_after_update(tmp_path):
    project = _generated_repo(template_before_the_rules(tmp_path), tmp_path / "proj")
    claude_before = (project / "CLAUDE.md").read_bytes()
    _update(project, "v0.1.1")
    assert_rules_loaded(project)
    assert (project / "CLAUDE.md").read_bytes() == claude_before


def test_e6_negative_control_an_import_in_claude_md_never_reaches_an_older_project(tmp_path):
    project = _generated_repo(template_before_the_rules(tmp_path, import_in_claude_md=True), tmp_path / "proj")
    _update(project, "v0.1.1")
    assert (project / RULES_PATH).is_file()
    with pytest.raises(AssertionError):
        assert_rules_loaded(project)


DRAFT_FILES = "{ git diff --name-only HEAD; git ls-files --others --exclude-standard; }"


def gate_command(project: Path) -> str:
    return re.search(r"```bash\n(.*?)```", (project / RULES_PATH).read_text(), re.S).group(1)


def run_gate(project: Path, command: str) -> str:
    """A repo with no commit yet: one staged file and one private note hold an IP."""
    git(project, "init", "-q", "-b", "main")
    (project / "docs").mkdir()
    (project / "docs/staged.md").write_text("server 203.0.113.7\n")
    (project / PRIVATE_NOTE).write_text("server 198.51.100.9\n")
    git(project, "add", "docs/staged.md")
    return run(["bash", "-c", command], cwd=project / "docs", check=False).stdout


def test_e7_the_gate_reads_staged_files_before_the_first_commit_and_skips_private_notes(tmp_path):
    project = generate(REPO, tmp_path / "p")
    out = run_gate(project, gate_command(project))
    assert "docs/staged.md:1:server 203.0.113.7" in out
    assert "198.51.100.9" not in out


def test_e7_negative_control_the_draft_file_list_misses_the_staged_file(tmp_path):
    project = generate(REPO, tmp_path / "p")
    draft = re.sub(r"\{.*?\}", DRAFT_FILES, gate_command(project), count=1, flags=re.S)
    assert DRAFT_FILES in draft
    assert "203.0.113.7" not in run_gate(project, draft)
```

The test IPs are in the documentation ranges of RFC 5737, and the test email is under
`example.invalid`.

**Change 8.** `README.md`:

- "What is in the script", step 8: the lines are `.env`, `.env.*`, `.claude/settings.local.json`,
  `journal/private/*` and `!journal/private/.gitkeep`.
- Step 10: the command is `uv init --no-workspace --author-from none .`. Add: "`--author-from none`
  keeps the name and email of your git config out of `pyproject.toml`. It needs uv 0.4.20 or newer.
  An older uv stops with exit code 2 after Copier has run."
- "The same steps by hand": `uv init --no-workspace --author-from none .`.
- "What an update changes": add `.claude/security_privacy.md` to the template-owned files.
- A new subsection after "Moving a project to the renamed BQRS plan files":

  ````markdown
  ### Security and privacy rules in an older project

  `copier update` adds `.claude/security_privacy.md` and imports it from `.claude/conventions.md`,
  so the rules load. `.gitignore` is yours, so add these lines by hand:

  ```
  # Private notes (see .claude/security_privacy.md)
  journal/private/*
  !journal/private/.gitkeep
  ```

  For an Ansible project, also add `inventory/hosts.yml` and `/reports/` if they hold real hosts.
  Then `git check-ignore -v journal/private/x` prints the rule. Until the lines are there, the rules
  tell Claude to stop before it writes a private value. If the project already keeps private notes
  in another ignored directory, move them into `journal/private/` with `mv`.

  A Python project made by `npt-copier` before this change has your name and email in the
  `authors` line of `pyproject.toml`. Delete the line if the repository will be public. The git
  history still holds it: rewrite it before the first push, or accept it.
  ````

- "Threat model": add "The script runs `uv init` with `--author-from none`, so no name or email from
  your git config reaches a generated project."

**Change 9.** `CHANGELOG.md`, one line at the end. It does not start with "- Unreleased — MAJOR",
so R3 still reads the MAJOR line of plan 0012.

```markdown
- Unreleased — new `.claude/security_privacy.md` (template-owned), imported by `.claude/conventions.md`: what never goes in a tracked file, `git check-ignore` before a private value is written, and a grep check before a task is finished. New `journal/private/` for private notes, ignored by git except its `.gitkeep`. Ansible projects also ignore `inventory/hosts.yml` and `/reports/`. `npt-copier` runs `uv init --author-from none` (uv 0.4.20 or newer), so `pyproject.toml` gets no name or email. `copier update` adds the file and the import. Add the `.gitignore` lines by hand (README). If you edited the end of `.claude/conventions.md`, search for `<<<<<<<`. Plan: [journal/0014_security_privacy_rules.md](journal/0014_security_privacy_rules.md)
```

In `.github/workflows/test.yml`, the name of the test step adds `E1 to E7` after `I1 to I9`.

## Verification

Copier reads the latest tag (`v0.3.1`) of a git checkout, not the working tree. Run V1 to V9 on a
git-free copy, or after a tag:
`rsync -a --delete --exclude .git --exclude tmp ./ <dir>/`, then
`uv run --with copier==9.19.1 --with pytest pytest -q tests` in `<dir>`.

| ID | Check | Negative control |
|---|---|---|
| V1 | The full suite passes. On `1394b5a` the count is 179 on a git-free copy, and 197 with this plan. | Each row below. |
| V2 | **E1**: following the `@` lines from `CLAUDE.md`, each relative to its file, reaches `.claude/security_privacy.md`, and every target exists. `CLAUDE.md` has no `@` line for it. | `@.claude/security_privacy.md` in `conventions.md` is caught (B2). |
| V3 | **E2**: for each of the six languages, `journal/private/hosts.md` is ignored and `journal/private/.gitkeep` exists and is not ignored. **T9** passes with the new orientation lines. | A plain `journal/private/` rule ignores the `.gitkeep`, and the check fails. |
| V4 | **L2** with the new lists: `inventory/hosts.yml` and `reports/run.json` are ignored, and `inventory/hosts.yml.example` and `roles/web/files/reports/x.txt` are not. | **E3**: an unanchored `reports/` ignores the role file. |
| V5 | **E4**: with a git identity, `npt-copier` for `python` writes a `pyproject.toml` with no `@` and no `authors`. | The old `uv init --no-workspace .` with the same identity writes the email (B5). |
| V6 | **E5** and **N2**: an adopted directory with its own `.gitignore` gets the two lines, and the private note is ignored. **N1**: the template `.gitignore` already has them, and the script appends nothing. | Without the two lines, the note is not ignored. |
| V7 | **E6**: a project from a template without the rules, updated to the current template, loads the rules, and its `CLAUDE.md` is byte-identical. | A template that imports the file from `CLAUDE.md.jinja` delivers the file but not the import (B1). |
| V8 | **E7**: the check from the generated rule file, run from a subdirectory of a repository with no commit, reports the staged file and not the ignored note. | The handoff's file list misses the staged file (B3). |
| V9 | **T5** (scrub gate), **R1** (vocabulary, now with the rule file), **N10** (`shellcheck`) pass. `detect-secrets` 1.5.0 passes on the new and changed files. | T5, R1 and N10 already have their controls. |
| V10 | By hand, once, after the tag: reinstall `npt-copier` from the tag, make a `python` project with your real git config, and check `pyproject.toml` has no `authors`. In that project, `claude -p` names the heading "Security and privacy (standing rules)" from its loaded instructions. | Not run. It needs the tag. |

V1 to V9 ran on 2026-12-04 on a git-free copy of `1394b5a` with Changes 1 to 7: 197 passed. The
heading change in `ensure_gitignore_lines` came after the full run; N1 to N11, E4 and E5 passed
again with it (35 tests), and `shellcheck` passed. V10 has not been run.

## Blockers

### B1 — `copier update` adds the rule file but never its import in `CLAUDE.md` [resolved]

`CLAUDE.md` is in `_skip_if_exists` in `copier.yml`. An update never changes it. With the import in
`CLAUDE.md.jinja`, as handoff P1 proposes, an older project gets `.claude/security_privacy.md` and
no `@` line that loads it. Claude never reads the rules. Nothing shows this: the file is present,
and the update exits 0. The handoff's Q4 expects `copier update` to bring the rules to existing
projects. It brings only the file. The E6 negative control shows it.

**Decision (owner, 2026-12-04).** Import the file from `.claude/conventions.md`, which is template-owned, and not
from `CLAUDE.md`. `copier update` then delivers both the file and the import. Name the file in the
orientation list of `CLAUDE.md.jinja` as "imported by `.claude/conventions.md`", for new projects.
Test E6 holds this: an older project updated to the new template loads the file, and its
`CLAUDE.md` is unchanged.

### B2 — An import in `conventions.md` is relative to `conventions.md` [resolved]

Claude Code resolves an `@` path relative to the file that holds it. In `.claude/conventions.md`,
`@.claude/security_privacy.md` points to `.claude/.claude/security_privacy.md`. That file does not
exist. Claude Code loads nothing and says nothing (observed with Claude Code 2.1.333, see
Motivation). The same line works in `CLAUDE.md`, so moving the handoff's line into the new file
gives exactly this failure.

**Decision (owner, 2026-12-04).** Write the import in `.claude/conventions.md` as `@security_privacy.md`. Say in
that section that an import path is relative to the file that holds it. Test E1 follows every `@`
line from `CLAUDE.md`, resolves each one relative to its file, and fails if the rule file is not
reached or a target does not exist. Its negative control writes `@.claude/security_privacy.md` and
fails.

### B3 — The handoff's check skips a staged file before the first commit [resolved]

The draft lists files with `git diff --name-only HEAD; git ls-files --others --exclude-standard`. In
a repository with no commit, the first command fails, and the second does not list a staged file.
A staged file that holds an IP is never given to grep, so grep reports no hit for it. A new project
is in this state until its first commit, which is when most of its docs are written. The draft also
gives grep a deleted file, and from a subdirectory its two commands print paths relative to
different directories.

**Decision (owner, 2026-12-04).** Use the command in Change 1. It moves to the top of the work tree first, and
fails outside a git repository. It falls back to `git ls-files` when there is no `HEAD`, drops
deleted files with `--diff-filter=d`, and gives the names to one `grep` with NUL separators, so a
name with a space works. Test E7 runs the command from the generated file, from a subdirectory of
a repository with no commit: it reports the staged file and not the ignored private note. Its
negative control puts back the draft file list and misses the staged file.

### B4 — An older project, or an adopted directory, does not ignore `journal/private/` [resolved]

The rules send private values to `journal/private/`. Two kinds of project have no ignore line for
it. A project made before this change keeps its `.gitignore`, because the file is in
`_skip_if_exists`. A directory with its own `.gitignore` that `npt-copier` adopts gets only `.env`,
`.env.*` and `.claude/settings.local.json` from `ensure_gitignore_lines`. In both, Claude follows
the rules and writes a private note into a tracked directory. `git add -A` then stages it.

**Decision (owner, 2026-12-04).** Three changes. (1) The rule file tells Claude to run `git check-ignore -q
<file>` before it writes a private value, and to stop and tell the owner when the exit code is not
0. (2) `ensure_gitignore_lines` also appends `journal/private/*` and `!journal/private/.gitkeep`.
(3) The README tells the owner of an older project to add the two lines by hand. Test E5 holds (2):
an adopted directory with its own `.gitignore` ignores `journal/private/hosts.md` after the script.
Its negative control removes the two lines, and the note is not ignored.

### B5 — The tests cannot see an email in `pyproject.toml` [resolved]

`tests/conftest.py` sets `GIT_CONFIG_GLOBAL` to `/dev/null` for every test (plan 0006). With no git
identity, `uv init` writes no `authors` line, with or without `--author-from none`. A test that
checks `pyproject.toml` for an `@` therefore passes on the old script too. It agrees with the bug.

**Decision (owner, 2026-12-04).** Test E4 gives the script a git config with a test name and the address
`person@example.invalid`, through a new `extra_env` argument of `script()`. It asserts that
`pyproject.toml` has no `@` and no `authors`. Its negative control runs the old command,
`uv init --no-workspace .`, with the same config, and the check fails.

## Questions

### Q1 — The name of the private directory

The handoff recommends `journal/secret/`, which one generated project already uses. The rule table
sends secrets (passwords, tokens, keys) to the environment or `.env`, and identifiers to the
private directory. A directory named `secret` reads as the place for a password. `private` names
what goes there: private notes and private identifiers. Either name gives a working system.

**Decision (owner, 2026-12-04).** `journal/private/`. The project that uses `journal/secret/` moves its files with
`mv`. They are ignored, so git has nothing to record.

### Q2 — A separate file, or a section in `conventions.md`

Both load on every task, and both reach an older project by `copier update`. A section needs no
nested import (B2). But `conventions.md` says "keep this file small", and the rules would double
it, from 50 to about 105 lines. A separate file has its own line in the orientation list, and a
project can read or change it alone.

**Decision (owner, 2026-12-04).** A separate file, `.claude/security_privacy.md`, imported at the end of
`.claude/conventions.md` as `@security_privacy.md` (B1, B2). It is 54 lines.

### Q3 — Which Ansible paths to ignore by default

The handoff proposes `inventory/hosts.yml` and `reports/`. Ansible inventories have other layouts,
such as `hosts`, `inventory.ini` and `inventory/production/hosts.yml`, and one default cannot cover
them all. `reports/` without a leading slash also matches a directory at any depth, for example
`roles/web/files/reports/` in a role.

**Decision (owner, 2026-12-04).** Ignore `inventory/hosts.yml` and `/reports/`, anchored to the root, with a
comment that says to commit `inventory/hosts.yml.example`. For other layouts, the rule in B4
applies: Claude runs `git check-ignore` on the file before it writes an IP. L2 adds
`inventory/hosts.yml` and `reports/run.json` as ignored, and `inventory/hosts.yml.example` and
`roles/web/files/reports/x.txt` as tracked. E3 shows that an unanchored `reports/` ignores the role
file.

### Q4 — A hook or a CI job that runs the check in generated projects

The handoff recommends not now. The template ships no hook today: the README threat model says so,
and T1 fails if `.claude/settings.json` or `.claude/hooks` exists.

**Decision (owner, 2026-12-04).** Not now. Ship the rule file and the check in it. Add a hook only if a leak
passes the rule. A hook would also change the threat model, so it needs its own BQRS plan.

### Q5 — A check for the uv version

`--author-from` first appears in uv 0.4.20. An older uv exits 2 with "unexpected argument
'--author-from' found", after Copier has run. The project then has the template files and no
`pyproject.toml`.

**Decision (owner, 2026-12-04).** No version check in the script. The failure is loud, and the message names the
flag. The README says that the script needs uv 0.4.20 or newer.

### Q6 — The release

No file is renamed or removed. An update adds one file, one `.gitkeep` and one section at the end of
`conventions.md`. A project that edited the end of `conventions.md` can get conflict markers there,
as in plan 0010.

**Decision (owner, 2026-12-04).** A MINOR release, the next after `v0.3.1`. The CHANGELOG line says what an update
adds, that `.gitignore` needs two lines by hand, and to search for `<<<<<<<`. After the tag,
reinstall `npt-copier` with `bash scripts/reinstall-npt-copier.sh <tag>`, so that new Python
projects get `--author-from none`.

## Recommendations

#### B1 — `copier update` adds the rule file but never its import in `CLAUDE.md` [resolved]

**Decision (owner, 2026-12-04).** Import the file from `.claude/conventions.md`, which is template-owned, and not
from `CLAUDE.md`. `copier update` then delivers both the file and the import. Name the file in the
orientation list of `CLAUDE.md.jinja` as "imported by `.claude/conventions.md`", for new projects.
Test E6 holds this: an older project updated to the new template loads the file, and its
`CLAUDE.md` is unchanged.

#### B2 — An import in `conventions.md` is relative to `conventions.md` [resolved]

**Decision (owner, 2026-12-04).** Write the import in `.claude/conventions.md` as `@security_privacy.md`. Say in
that section that an import path is relative to the file that holds it. Test E1 follows every `@`
line from `CLAUDE.md`, resolves each one relative to its file, and fails if the rule file is not
reached or a target does not exist. Its negative control writes `@.claude/security_privacy.md` and
fails.

#### B4 — An older project, or an adopted directory, does not ignore `journal/private/` [resolved]

**Decision (owner, 2026-12-04).** Three changes. (1) The rule file tells Claude to run `git check-ignore -q
<file>` before it writes a private value, and to stop and tell the owner when the exit code is not
0. (2) `ensure_gitignore_lines` also appends `journal/private/*` and `!journal/private/.gitkeep`.
(3) The README tells the owner of an older project to add the two lines by hand. Test E5 holds (2):
an adopted directory with its own `.gitignore` ignores `journal/private/hosts.md` after the script.
Its negative control removes the two lines, and the note is not ignored.

#### B3 — The handoff's check skips a staged file before the first commit [resolved]

**Decision (owner, 2026-12-04).** Use the command in Change 1. It moves to the top of the work tree first, and
fails outside a git repository. It falls back to `git ls-files` when there is no `HEAD`, drops
deleted files with `--diff-filter=d`, and gives the names to one `grep` with NUL separators, so a
name with a space works. Test E7 runs the command from the generated file, from a subdirectory of
a repository with no commit: it reports the staged file and not the ignored private note. Its
negative control puts back the draft file list and misses the staged file.

#### B5 — The tests cannot see an email in `pyproject.toml` [resolved]

**Decision (owner, 2026-12-04).** Test E4 gives the script a git config with a test name and the address
`person@example.invalid`, through a new `extra_env` argument of `script()`. It asserts that
`pyproject.toml` has no `@` and no `authors`. Its negative control runs the old command,
`uv init --no-workspace .`, with the same config, and the check fails.

#### Q2 — A separate file, or a section in `conventions.md`

**Decision (owner, 2026-12-04).** A separate file, `.claude/security_privacy.md`, imported at the end of
`.claude/conventions.md` as `@security_privacy.md` (B1, B2). It is 54 lines.

#### Q1 — The name of the private directory

**Decision (owner, 2026-12-04).** `journal/private/`. The project that uses `journal/secret/` moves its files with
`mv`. They are ignored, so git has nothing to record.

#### Q3 — Which Ansible paths to ignore by default

**Decision (owner, 2026-12-04).** Ignore `inventory/hosts.yml` and `/reports/`, anchored to the root, with a
comment that says to commit `inventory/hosts.yml.example`. For other layouts, the rule in B4
applies: Claude runs `git check-ignore` on the file before it writes an IP. L2 adds
`inventory/hosts.yml` and `reports/run.json` as ignored, and `inventory/hosts.yml.example` and
`roles/web/files/reports/x.txt` as tracked. E3 shows that an unanchored `reports/` ignores the role
file.

#### Q6 — The release

**Decision (owner, 2026-12-04).** A MINOR release, the next after `v0.3.1`. The CHANGELOG line says what an update
adds, that `.gitignore` needs two lines by hand, and to search for `<<<<<<<`. After the tag,
reinstall `npt-copier` with `bash scripts/reinstall-npt-copier.sh <tag>`, so that new Python
projects get `--author-from none`.

#### Q5 — A check for the uv version

**Decision (owner, 2026-12-04).** No version check in the script. The failure is loud, and the message names the
flag. The README says that the script needs uv 0.4.20 or newer.

#### Q4 — A hook or a CI job that runs the check in generated projects

**Decision (owner, 2026-12-04).** Not now. Ship the rule file and the check in it. Add a hook only if a leak
passes the rule. A hook would also change the threat model, so it needs its own BQRS plan.

## Sequencing

1. Nothing blocks this BQRS plan. The tag `v0.3.1` holds plans 0005 to 0013.
2. Land Changes 1 to 9 in one commit. The tests, the template and the script change together: N1,
   N2 and E5 read `SECRET_LINES`, which must match both the template and the script.
3. Commit the handoff note `journal/misc/npt_handoff_security_privacy.md` before or with it. This
   BQRS plan links to it.
4. Tag the MINOR release (Q6). Then reinstall `npt-copier` from that tag, then run V10.
5. After the tag, each existing project runs `copier update` and adds the `.gitignore` lines by hand
   (README). The order of these two steps does not matter.

## Implementation notes (2026-12-04)

- The owner approved every recommendation on 2026-12-04. Changes 1 to 9 are in the working tree,
  copied from the prototype for Changes 1 to 7, and written by hand for Changes 8 and 9.
- V1 to V9: on a git-free copy of the working tree, the full suite passed, 197 of 197. This run
  includes R3 with the new CHANGELOG line, and N11 and I8 with the new README text. `shellcheck`
  0.10.0.1 and `detect-secrets` 1.5.0 passed on the changed and new files.
- The check from Change 1, run over the diff of this change, finds only the test fixtures: the RFC
  5737 addresses and `person@example.invalid`.
- npt's own `.gitignore` does not ignore `template/journal/private/.gitkeep`, so the file is
  committed with the template.
- V10 is not run. It needs the tag.
