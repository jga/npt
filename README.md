# npt

New Project Template (NPT).

A [Copier](https://copier.readthedocs.io) template for the Claude Code project layer: a thin
`CLAUDE.md`, imported convention files under `.claude/`, a `journal/` directory, and a starter
`README.md`. A bash script, `npt-copier`, applies the template. For a Python project it also runs
`uv init`.

The template is a layer, not a project scaffold. It creates no `pyproject.toml` or
`package.json`. The script adds `pyproject.toml` with `uv init`, only when the `language` answer is
`python` or `python+typescript`. For `typescript` and `other` it makes a git repository and nothing
else. For a JS or TS project, run `npm create` yourself after the script.

## Set up the script

```bash
mkdir -p ~/.local/bin
curl -fsSL https://raw.githubusercontent.com/jga/npt/<commit-sha>/scripts/new-project.sh \
  -o ~/.local/bin/npt-copier
less ~/.local/bin/npt-copier       # read it before you run it
chmod +x ~/.local/bin/npt-copier
```

- Replace `<commit-sha>` with a commit of this repo. The URL names a commit, not `main`, so the
  file cannot change after you read it. To get the latest commit on `main`:
  `git ls-remote https://github.com/jga/npt.git refs/heads/main`.
- `~/.local/bin` must be on your `PATH`.
- The script needs `bash`, `git` and [`uv`](https://docs.astral.sh/uv/) (which provides `uvx`).
  It checks for them at the start.
- It is tested on Linux. macOS is untested. On Windows, use WSL.
- To update it later, use `scripts/reinstall-npt-copier.sh` (next section).

## Reinstall the script from a tag

`scripts/reinstall-npt-copier.sh` replaces your installed `npt-copier` with the script of a release.
Use it to update, after the first install above. It is a helper that you run from a checkout of this
repo. It is not meant to be put on your `PATH`, and it does not install itself.

Run it with `bash`, and give it a semver tag, `v` followed by three numbers:

```bash
cd /path/to/your/npt/checkout
bash scripts/reinstall-npt-copier.sh v0.3.0
```

`bash` needs no execute permission on the file. To run the file by its path, set the permission
once:

```bash
chmod 755 scripts/reinstall-npt-copier.sh    # you: read, write, run. Others: read, run
ls -l scripts/reinstall-npt-copier.sh        # expect -rwxr-xr-x
./scripts/reinstall-npt-copier.sh v0.3.0
```

Git keeps the execute bit, so a clone has it. A zip download or a plain copy does not.

What it does, in order. It stops at the first step that fails, and it changes nothing until the last
step.

1. **It checks the argument.** Only `v<major>.<minor>.<patch>` passes (`v0.3.0`, `v10.2.1`).
   Anything else is skipped: `0.3.0`, `v0.3`, `v1.0.0-rc.1`, `main`, a second argument, no
   argument. It prints "Skipped: nothing was installed" and exits 2.
2. **It finds the commit of the tag** with `git ls-remote`, and prints it. Then it makes a shallow
   clone of the tag and checks that the clone is at that commit.
3. **It checks the signature** with `git verify-tag`. A good signature prints `signature: good`. A
   bad signature stops the run. An unsigned tag, or a key that is not in your keyring, prints a
   warning and goes on. Step 5 then shows you the whole change.
4. **It checks the file.** `scripts/new-project.sh` of the tag must start with
   `#!/usr/bin/env bash` and pass `bash -n`.
5. **It shows you the change.** If the signature is good, you get one line, such as "changes the
   installed one by: 52 lines added, 3 removed" (or the line count of a first install). The
   signature is the check, so there is nothing to read. If the tag is unsigned or its key is not in
   your keyring, nothing verifies it, so the script prints the whole diff against the installed
   script, or the whole script on a first install, in your terminal. Read it before you answer. If
   the installed script is already the same, the script says so and stops.
6. **It asks** `[y/N]`. Only `y` goes on. Anything else, or no input, installs nothing and exits 1.
7. **It installs.** It keeps the old script as `~/.local/bin/npt-copier.previous`, writes the new
   one as `~/.local/bin/npt-copier` with mode 755, and prints the commit. It makes `~/.local/bin` if
   it is missing, and tells you if that directory is not on your `PATH`.

To go back: `mv ~/.local/bin/npt-copier.previous ~/.local/bin/npt-copier`.

It needs `bash` and `git`, and a network for the tag. Set `NPT_REPO_URL` to read the tag from a fork
or a local clone, as with `npt-copier`.

## Use the script

```bash
npt-copier my-project                 # latest commit on main
npt-copier my-project 33615e3         # a chosen template commit
npt-copier my-project -- --defaults --data one_line_description="A demo"   # no prompts
```

| Argument | Meaning |
|---|---|
| `<project-name>` | Required. The directory to create or reuse, and the `project_name` answer. 1 to 80 characters: letters, digits, `.`, `_`, `-`. |
| `<commit-sha>` | Optional. 7 to 40 lowercase hex characters. Default: the latest commit on `main`. The script prints the full SHA it used. |
| `-- ...` | Optional. Everything after `--` goes to `copier copy` unchanged. |

Set `NPT_REPO_URL` to use a fork or a local clone as the template source.

The script has two use cases:

1. **A new project.** The directory does not exist. The script creates it, applies the template,
   and, for a Python answer, runs `uv init`.
2. **A bare or minimal directory.** The directory exists and holds some files, but has no
   `pyproject.toml`. The script keeps your files, applies the template, and, for a Python answer,
   runs `uv init`. If a `pyproject.toml` already exists, it skips `uv init`.

Copier asks the remaining questions: a one-line description, the language, the source
directory (`src`, or `.` for `ansible`), whether to include the BQRS plan files
(`use_bqrs_plans`), and whether the project uses SpecKit (`use_speckit`). The script never passes
`--overwrite`. If a template file would change a file you already have, Copier asks you, or keeps
your file when it has no terminal.

## What is in the script

`scripts/new-project.sh` runs these steps in order:

1. Check the arguments. A bad name, a bad SHA or a stray argument exits with code 2, and nothing
   is created. A target that is a file or a symlink exits with code 2 too.
2. Check that `git`, `uv` and `uvx` are on `PATH`.
3. If no SHA was given, run `git ls-remote` for `refs/heads/main` and print the full SHA. If
   `main` does not exist, stop. The script does not guess another branch.
4. Create the directory, or use the existing one.
5. Delete a README file that is empty (zero bytes, or only whitespace). Any case counts:
   `README.md`, `readme.md`, `Readme.md`. A file with any content is kept. This matters because
   Copier never overwrites an existing `README.md`, so an empty one would stay empty.
6. If a `readme.md` (or `README.rst`, or `README`) with content is kept, print a warning. Copier
   will add `README.md` beside it.
7. Run `uvx --from copier==9.19.1 copier copy` with the SHA. The script pins the Copier version
   that the tests run against.
8. Make sure `.gitignore` has the lines `.env`, `.env.*`, `.claude/settings.local.json`,
   `journal/private/*` and `!journal/private/.gitkeep`. Lines are only appended, never removed, and
   each one added is printed. A new project already has them from the template.
9. Read the `language` answer from `.copier-answers.yml`.
10. Run `uv init --no-workspace --author-from none .` unless `pyproject.toml` exists or the answer
    has no `python` in it. `--no-workspace` stops `uv` from adding the project to a parent
    directory's workspace. `--author-from none` keeps the name and email of your git config out of
    `pyproject.toml`. It needs uv 0.4.20 or newer. An older uv stops with exit code 2 after Copier
    has run. If the script skips `uv init` for the answer, it runs `git init` unless the directory
    is already inside a git work tree.
11. Print the directory and the template commit. Record the commit in your notes.

If Copier fails and the script created the directory, the script removes it with `rmdir`, which
only removes an empty directory.

Copier runs before `uv init` on purpose. `uv init` writes its own empty `README.md` and its own
`.gitignore`, and Copier does not overwrite those. In that order the template `README.md` and
`.gitignore` would be skipped. `uv init` does not overwrite existing files, so the reverse order
keeps the template files.

## How `uvx copier` works

- `uvx` runs a Python tool in a throwaway environment. Nothing is installed globally.
- `copier copy <url> <dest> --vcs-ref <sha>` clones the repo into a temp directory, checks out the
  SHA, and reads `copier.yml`. The setting `_subdirectory: template` means only the `template/`
  directory is rendered. This script and the tests are not copied.
- Copier asks the questions in `copier.yml`. It renders files whose names end in `.jinja`, and
  copies every other file byte for byte.
- A file in `_skip_if_exists` is written only when it does not exist yet. That protects your
  `CLAUDE.md`, `README.md` and `.gitignore`.
- Copier writes `.copier-answers.yml` with your answers and the template commit (`_commit`, in
  short form). Commit that file.
- Without `--vcs-ref`, Copier uses the latest git tag, or `HEAD` when the repo has no tags. The
  script always passes a SHA.

## The same steps by hand

```bash
mkdir my-project && cd my-project
uvx --from copier==9.19.1 copier copy https://github.com/jga/npt.git . --vcs-ref <commit-sha>
uv init --no-workspace --author-from none .   # or: npm create ...
```

Run Copier first. For an existing directory, also delete any empty `README.md` first, because
Copier will not fill it in.

## Update a project

Run an update when the template changed a file that you want in your project, for example new
text in `.claude/conventions.md`. A project never changes on its own. Nothing runs until you run
`copier update`.

### Steps

1. **Read what changed.** Open `CHANGELOG.md` in this repo. A MAJOR entry says what the update
   breaks, and what to do first. Do that first. The rename below is one such step.
2. **Commit your work.** `copier update` needs a git repository and a clean working tree. It
   refuses to run on uncommitted changes.
3. **Preview (optional).** Add `--pretend` to run the update without writing any file:

   ```bash
   cd my-project
   uvx --from copier==9.19.1 copier update --pretend --vcs-ref <commit-sha>
   ```

4. **Run the update.** Use the same command without `--pretend`:

   ```bash
   uvx --from copier==9.19.1 copier update --vcs-ref <commit-sha>
   ```

   Copier asks the questions again, with your old answers as the defaults. Press Enter to keep each
   one. It updates `.copier-answers.yml` to the new template commit.
5. **Check for conflicts.** `copier update` exits 0 even when it leaves conflicts.

   ```bash
   git status
   git diff
   grep -rn '<<<<<<<' .
   ```

   Fix each conflict by hand, then delete the marker lines.
6. **Commit the result.** To undo an update before you commit, run `git stash -u`. The tree was
   clean at step 2, so the stash holds only the update, and `git stash pop` brings it back.

### What an update changes

`copier update` reads `.copier-answers.yml`, and does a three-way merge between the old template,
the new template and your files.

- **Template-owned files change:** `.claude/conventions.md`, `.claude/security_privacy.md`,
  `.claude/bqrs.md` and `.claude/bqrs_plan_numbering.md`. A file that you edited can come out of the merge with conflict
  markers.
- **Your files stay:** everything else is yours after the first copy, including `CLAUDE.md`,
  `README.md`, `.gitignore`, `.claude/architecture_map.md`, `.claude/docs/` and
  `journal/CHANGELOG.md`. The template lists these in `_skip_if_exists`.
- **A changed answer changes the file set.** In `copier update`, changing `use_bqrs_plans` from
  `false` to `true` adds the three BQRS plan files. Changing it from `true` to `false` deletes
  them, including your settings file and its edits. Neither edits `CLAUDE.md` or `README.md`.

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

## Threat model

- The template (`template/`) has no `_tasks`, no `_migrations` and no Jinja extensions, so it
  needs no `--trust`. A test fails if one is added.
- The template ships no hook, no script and no `settings.json`. The bootstrap script is outside
  `template/`: Copier never copies or runs it.
- The script is code that you run. Download it by commit SHA and read it first. It has no `eval`,
  no `curl` and no `sh -c`. It checks every argument before it uses it. Its only network use is
  `git ls-remote` and `uvx` with a pinned Copier version.
- The script runs `uv init` with `--author-from none`, so no name or email from your git config
  reaches a generated project.
- The default (no SHA) takes whatever is on `main` at that moment. The template text is
  instructions to Claude, so review a commit before you rely on it. The script prints the SHA it
  used. Pass that SHA next time to repeat the result.
- Every answer that reaches a file has a `validator:` regex, and no question asks for a secret.
- Pin by commit SHA, not by tag. A tag can move.
- `scripts/reinstall-npt-copier.sh` reads a tag, so it turns the tag into a commit first, prints
  it, and checks that its clone is at that commit. It has no `eval`, no `curl` and no `sh -c`. Its
  only network use is `git ls-remote` and `git clone`. It checks the tag signature, shows the full
  diff when the tag is not verified, and asks before it writes. It never runs the script it installs.
- The next steps are printed, not run.

## Develop

```bash
uv run --with copier==9.19.1 --with pytest pytest -q tests
```

`tests/test_generate.py` generates projects into temp directories, and runs the script against a
local copy of the template. It also runs `shellcheck` through `uvx`. The SpecKit test (T10) is
skipped when the `specify` CLI is not on `PATH`.

The tests ignore your global and system git config (they set `GIT_CONFIG_GLOBAL` and
`GIT_CONFIG_NOSYSTEM`). This needs a git that reads those variables (the suite ran on git 2.34.1).
