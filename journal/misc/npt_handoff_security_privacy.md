# Handoff to the npt owner: security and privacy rules for generated projects

Written 2026-12-04 from a project generated with npt `v0.1.0`. For the owner of
https://github.com/jga/npt and the authors of `template/CLAUDE.md.jinja` and its imports. All npt
references are to commit `1394b5a`. I changed nothing in npt.

This repository is public. This note therefore names each finding by its kind and its file type,
never by its value. It contains no IP address, host alias, key path, email address or absolute
home path. That is also an example of the rule it proposes.

## Diagnosis

No file that `CLAUDE.md` imports tells Claude to keep identifiers out of tracked files. In the
session behind this note, Claude kept IP addresses, SSH aliases and key paths out of the documents
it wrote, by its own judgment. A later session can make the other choice, and nothing in the
project's instructions will stop it.

npt itself writes personal data into every Python project. `scripts/new-project.sh` (line 182)
runs `uv init --no-workspace .`. `uv init` fills `authors` in `pyproject.toml` from the git
configuration, with the user's name and email address. `SECURITY.md` counts "anything that writes
a secret or personal data into a generated project" as a security problem.

## What I observed

Five local repositories were read for one deployment task. Only npt has a remote. The others
have none yet, so nothing below has left the machine. The risk arrives with the first
`git push` to a public remote.

| # | Kind | Where | In git? |
|---|---|---|---|
| F1 | IP addresses of servers | An Ansible inventory file in an older Ansible project | Committed |
| F2 | Full cloud API output: server IDs, IPs, region, image, VPC ID | JSON files saved by a playbook, in the same project (about 10 KB each) | Committed |
| F3 | An SSH key fingerprint, and absolute home paths that contain the local user name | A playbook and `ansible.cfg` in the same project | Committed |
| F4 | A server IP | A site's `deploy.sh` | Not a git repository |
| F5 | Local SSH key paths and the deploy user name | `.claude/docs/environment.md`, `.claude/architecture_map.md` and a plan, in a generated Pelican project | Committed |
| F6 | The author's email address | `pyproject.toml` `authors`, written by `uv init` | Committed in every generated Python project |
| F7 | A private-notes directory, added to `.gitignore` by hand | A generated Ansible project | `.gitignore` change not yet committed |

Two more details matter:

- **F5 disagrees with the owner's own rule.** A private checklist in that project says it "names
  key paths, hosts and local SSH setup of this machine, so it stays out of git". The tracked docs
  of the same project name the same key path.
- **F7 shows a missing template feature.** The template has no place for private notes, so each
  project invents one. A project that does not invent one puts private notes in `journal/misc/`,
  which is tracked.

### An IP in public DNS is not a secret. The combination is the risk.

A site's A record already publishes its IP address. The risk in a tracked file is what sits next
to that IP: the SSH user, the key file name, whether that user has sudo, the web root, and the
deploy method. Together they give an attacker a map of the server. An inventory of servers that
are not in public DNS (F1, F2) has a second risk: those IPs are not discoverable any other way.

## What Claude did without an instruction

These are the practices to turn into rules:

1. Wrote `<vps>` and "the VPS SSH alias" in tracked documents instead of the values.
2. Referred to a gitignored file by its section ("section 3 in <file>"), and did not copy its
   values into a tracked file.
3. Proposed a gitignored `inventory/hosts.yml` with a tracked `inventory/hosts.yml.example`, and a
   gitignored `reports/` directory for output that holds IPs and key fingerprints.
4. Ran a `grep` for IP addresses and SSH aliases over the tracked documents before calling the
   task finished.
5. Listed key fingerprints only, never key bodies, in planned audit reports.

## Proposal

### P1 — A new always-imported file: `.claude/security_privacy.md`

Add it to `template/.claude/`, import it in `template/CLAUDE.md.jinja` after `conventions.md`, and
add a line for it in "How this file is organized". It must be always loaded: a rule that Claude
reads only when a task "touches security" is never read by the task that leaks.

Keep it short, like `conventions.md`. A draft to adapt:

````markdown
# Security and privacy (standing rules)

Treat every tracked file as public, even when the repository has no remote yet.

## What never goes in a tracked file

| Kind | Examples | Put it instead in |
|---|---|---|
| Secrets | passwords, API tokens, private keys, passphrases, vault passwords | the environment, a secret manager, or a gitignored `.env` |
| Infrastructure identifiers | IP addresses, SSH aliases, server and account IDs, host key and SSH key fingerprints, internal host names | `journal/secret/`, or a gitignored inventory or report |
| Personal data | email addresses, phone numbers, postal addresses | nowhere, unless the owner asks |
| Local machine layout | absolute home paths, key file paths, local user names | write `~/...` or a variable; keep key paths in `journal/secret/` |

Public facts are allowed: the project's public domain names, and public URLs.

## How to write about a private value

- Use a placeholder: `<vps-ip>`, `<deploy-key>`, `<admin-user>`.
- Refer to a private file by its section ("section 3 in first_deploy.md"). Never copy its values
  into a tracked file.
- For a value that a tool needs, commit a `*.example` file with placeholders, and gitignore the
  real file.
- In a report or a log you plan to keep, record a key's fingerprint, never the key.

## Before calling a task finished

Run this over every tracked file the task created or changed, and read each hit:

```bash
git diff --name-only HEAD; git ls-files --others --exclude-standard   # the files to check
grep -nE '\b([0-9]{1,3}\.){3}[0-9]{1,3}\b' <files>                    # IPv4 (version numbers also match)
grep -nE '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' <files>      # email addresses
grep -nE '(/home|/Users)/[^/[:space:]]+/' <files>                      # absolute home paths
grep -nE 'BEGIN [A-Z ]*PRIVATE KEY' <files>                           # private keys
```

## When a value is already in git

Do not rewrite history on your own. Tell the owner which file and which kind of value, without
repeating the value. For a secret, rotating it is the fix; removing it from history is not
enough. Before the first push to a public remote, the owner can rewrite local history cheaply.

## Commit messages and PR descriptions

The same rules apply. They are public too, and harder to change than a file.
````

### P2 — A private-notes directory in the template

Add `journal/secret/` to `template/.gitignore.jinja`, under the existing "Secrets" heading, and
mention it in the orientation list in `template/CLAUDE.md.jinja` next to `journal/misc/`. One
fixed name lets the P1 rules point to it.

### P3 — No email from `uv init`

Change line 182 of `scripts/new-project.sh` to
`uv init --no-workspace --author-from none .`. uv 0.12.23 accepts `--author-from` with the values
`auto`, `git` and `none`. A project that wants an author can add it by hand.

### P4 — Ansible projects: ignore the real inventory and the reports

In the `language == 'ansible'` block of `template/.gitignore.jinja`, add `inventory/hosts.yml` and
`reports/`. Projects that track their inventory on purpose can remove the line. The default
then protects the case F1 and F2 show.

### P5 — `environment.md` names the private location

In `template/.claude/docs/environment.md`, extend the "Secrets" line:
"Secrets and private identifiers: how they reach the process, and which file under
`journal/secret/` holds the ones a human needs _(fill in)_".

### P6 — Tests

In `tests/test_generate.py`:

- The generated `CLAUDE.md` imports `.claude/security_privacy.md`, and the file exists.
- The generated `.gitignore` contains `journal/secret/`, for every language; and `inventory/hosts.yml`
  and `reports/` for `ansible`.
- After `new-project.sh` runs for `python`, `pyproject.toml` has no `@` character. Run it with a
  git configuration that has a test email, so the negative control (the old `uv init` line) fails.

## Questions for the owner

| # | Question | Recommendation |
|---|---|---|
| Q1 | Name of the private directory | `journal/secret/`. One generated project already uses it, so no rename is needed there. |
| Q2 | Always imported, or read on demand? | Always imported. About 40 lines. The task that leaks is never the one that thinks to read it. |
| Q3 | A pre-commit hook or CI job that runs the P1 grep gate in generated projects? | Not now. Start with the rule file. Add a hook if a leak gets past it. npt's own CI already runs a secret scanner for npt itself (T5 in `journal/0001_copier_template_repo.md`). |
| Q4 | Existing generated projects | `copier update` adds the new template file. Projects that already have a private-notes directory keep it. `.gitignore` is in `_skip_if_exists`, so each project adds the P2 and P4 lines by hand. |

The repositories behind F1 to F7 belong to their owner. I did not change them, and this note does
not ask npt to.
