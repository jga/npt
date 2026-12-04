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
