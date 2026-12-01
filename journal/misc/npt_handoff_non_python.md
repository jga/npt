# Handoff to the npt owner: projects that are not Python

Written 2026-11-30 from the `hostess` repo. For the owner of https://github.com/jga/npt. All npt
references are to commit `889d1e2`. I changed nothing in npt. Prototypes ran in scratch clones.

## Diagnosis

`scripts/new-project.sh` runs `uv init` for every project, because `main` checks only if
`pyproject.toml` exists. It never reads the `language` answer.

- **Observed:** `language: other` gave `pyproject.toml`, `.python-version`, and a Python entry point
  `hostess = "hostess:main"`.
- **Expected:** no Python files.
- **Ruled out:** the Copier template. `template/` holds no `pyproject.toml`, and it uses `language`
  correctly in `.gitignore.jinja` and `CLAUDE.md.jinja`.

`uv init` (0.12.23) in an empty directory also writes `src/<name>/__init__.py`. In a bash project,
that directory takes the path where a script `src/<name>` would go. The `typescript` answer has the
same problem. The npt `README.md` tells JS and TS users to follow the by-hand steps, but the script
accepts `typescript` and runs `uv init`.

## What to keep, change, and drop

For a bash, Ansible, or script repo:

| Item | Verdict | Reason |
|---|---|---|
| `CLAUDE.md`, `README.md`, `.copier-answers.yml` | Keep | No language in them, except the Commands block |
| `.claude/conventions.md`, `architecture_map.md` | Keep, see P5 in npt_handoff_non_python.md | Useful for any code |
| `.claude/docs/environment.md`, `known_gaps.md` | Keep | Short. `hostess` filled both with real facts. |
| `journal/CHANGELOG.md`, `journal/misc/` | Keep | Used from the first day in `hostess` |
| The `.env` lines in `.gitignore` | Keep | Protects secrets in any language |
| `git init` | Keep | `copier update` needs a repository. It comes from `uv init` today, see P1 in npt_handoff_non_python.md. |
| `pyproject.toml`, `.python-version`, `src/<name>/__init__.py` | Drop | Python only |
| `bqrs.md`, `plan_numbering.md`, `plan_settings.md` | Make optional, see P3 in npt_handoff_non_python.md | 173 lines of plan process for a one-file script |
| `specify init` in the closing message | Make optional, see P6 in npt_handoff_non_python.md | Printed for every project |

## Changes, in priority order

### P1. Run `uv init` only for Python (tested)

Do not only skip `uv init`. It also runs `git init`, so a plain skip leaves the project without a
repository. This patch keeps both behaviours apart:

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

An empty `language` means a template commit without that question. The patch then runs `uv init`, as
the script does today.

Results with the patched script, one new project per answer:

| `language` | `uv init` | Python files | `.git` |
|---|---|---|---|
| `python`, `python+typescript` | Runs | Yes | Yes |
| `typescript`, `other` | Skipped | None | Yes |

`shellcheck` 0.10.0.1 passes. The existing tests pass, 60 of 60, with `GIT_CONFIG_GLOBAL=/dev/null`
(see P7 in npt_handoff_non_python.md). No existing test runs the script with a non-Python answer, which is why the defect passed.
Add tests for `other` and `typescript`: no `pyproject.toml`, `.python-version`, or `src/`, and `.git`
exists. Then change the `README.md` text that says the script runs `uv init`.

### P2. Add `bash` and `ansible` to `language` (not tested)

`other` gives an empty Commands block and no ignore lines. `other` stays the default for the rest.

| Answer | Commands block | `.gitignore` additions |
|---|---|---|
| `bash` | `bash -n <file>`, `shellcheck <file>` | None |
| `ansible` | `ansible-playbook --syntax-check <playbook>`, `ansible-lint` | `*.retry`, `.vault_pass*`, `*vault_password*`, `collections/` |

The patch in P1 in npt_handoff_non_python.md needs no change for these, because neither name contains `python`. Keep `python` as
the default, or use no default, so that a person must choose.

### P3. Make the plan files optional (partly tested)

Add a boolean question, `use_plans`, default `true`, and exclude three files when it is false:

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

With `use_plans=false`, Copier 9.19.1 omitted the three files and wrote the rest. Three parts remain:

- `CLAUDE.md.jinja` and `README.md.jinja` still name the missing files. Wrap those lines in
  `{% if use_plans %}`. In the prototype, `CLAUDE.md` had dead references.
- Keep the default `true`. An existing project has no `use_plans` answer, so `copier update` uses
  the default. I did not run `copier update` with this change.
- `tests/test_generate.py` needs a case with `use_plans=false`.

The plan files are not imported by `CLAUDE.md`, so they do not use context in every session. The
cost is the extra files and links in a small repo.

### P4. Ask for a layout that fits the project (not tested)

`source_dir` defaults to `src` for every language. An Ansible repo keeps code in `roles/`,
`playbooks/`, and `inventory/`, so the map rule in `conventions.md` would watch an empty directory.
Make the default depend on `language`: `.` for `ansible`, `src` for the rest. The validator already
accepts `.`. With `.`, the architecture map text would read `./`, so check that line.

For a bash command, `src/<name>` with no extension and mode 755 worked well. The template should
not create it, because it creates no code for other languages.

### P5. Replace `{source_dir}` in `conventions.md` (not tested)

Claude and a human both see the literal text `{source_dir}` in a generated project. The text is
deliberate, according to 0001_copier_template_repo.md, because the file is static. Static text also
works: "the source directory named in `architecture_map.md`". Also use "file" in place of "module",
which fits a script or a playbook.

### P6. Make the closing message match the answers (not tested)

`_message_after_copy` always prints `specify init --here --force --integration claude`. Print it
only for projects that want SpecKit. Also drop "nothing was run for you" when `npt-copier` runs
Copier, because the script runs `uv init` after that text.

### P7. Make the tests independent of the developer's git config (cause confirmed)

On this machine, 6 of 60 tests fail at `889d1e2`, before any patch: `fatal: no tag message?`.
`_git_template` runs `git tag v0.1.0`, and the global setting `tag.gpgsign true` makes that a signed
tag, which needs a message. With `GIT_CONFIG_GLOBAL=/dev/null`, 60 of 60 pass. Set that variable in
the test `run` helper, or use `git tag --no-sign`.

## What not to do

- Do not add `_tasks` to `copier.yml` for this. Every user would then need `--trust`, which
  0001_copier_template_repo.md rules out.
- Do not create a template for each language. The files differ in a few lines, and `language`
  already controls those.
- Do not delete Python files from existing projects in the script. A project can contain real ones.

## Repair an existing non-Python project

Check first that the project has no Python code. Then, in the project root:

```bash
rm pyproject.toml .python-version
rm -r src/<name>        # only if it holds nothing but the generated __init__.py
```

`copier update` does not restore these files. A new run of `npt-copier` does, until the `uv init` fix ships.

## Suggested order

1. The `uv init` fix, with its tests and the README change. This alone fixes the reported problem.
2. The git config fix for the tests.
3. The `bash` and `ansible` answers, and the optional plan files.
4. The layout default, the `{source_dir}` text, and the closing message.
