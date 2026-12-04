# Environment

Setup steps, dependency pinning, provider or API quirks, and the checklist before a first live
run. Keep this file to facts a reader cannot get by reading the code.

- Setup: `git`, `uv` 0.4.20 or newer, and `gpg` (the signed-tag tests I7 skip without it). Copier is
  pinned to 9.19.1 in `scripts/new-project.sh` and in the test command. `shellcheck` runs through
  `uvx`.
- **Local pytest reads the latest tag.** `generate(REPO, ...)` runs `copier copy` with no
  `--vcs-ref`, so in this git checkout Copier uses the latest tag and ignores edits and commits
  after it. A pass can test an old template. CI uses `HEAD`, because its checkout has no tags. To
  test the working tree, run the suite on a copy without `.git`:

  ```bash
  D=$(mktemp -d) && rsync -a --exclude .git --exclude tmp ./ "$D"/ && (cd "$D" && uv run --with copier==9.19.1 --with pytest pytest -q tests)
  ```

- Secrets and private identifiers: the repository has no secrets and is public. The CI secret scan
  (`detect-secrets`) runs over every tracked file. The key that signs tags stays in the owner's gpg
  keyring. Nothing in `journal/private/` yet.
