---
status: done
status_changed: 2026-12-02
type: plan
next: Implemented 2026-12-02 in the working tree, not committed. Owner commits. After the tag v0.3.0 is pushed, run V9: bash scripts/reinstall-npt-copier.sh v0.3.0.
---

# Add a script that reinstalls npt-copier from a semver tag

## Summary

`npt-copier` is a copy of `scripts/new-project.sh` in `~/.local/bin`. Nothing updates it. On
2026-12-01 the copy was the version of `889d1e2`, before plan 0005, so it ran `uv init` for every
language. To update it you must run six steps by hand: find the commit of the release, download that
file, read it, compare it with the installed one, set its permission, and move it into place. The
README gives the first three and the last two.

This plan adds `scripts/reinstall-npt-copier.sh`, which does those steps. You give it one argument,
a semver tag such as `v0.3.0`. Any other argument is skipped: it prints a message, installs nothing,
and exits 2. You run it with `bash` from a checkout. It is a helper, not a command, and it is not
installed on `PATH`.

The script turns the tag into a commit and prints it, clones the tag and checks the clone is at that
commit, checks the tag's signature with `git verify-tag`, and asks `[y/N]`. With a good signature it
shows a one-line summary of the change. With an unsigned tag or an unknown key it shows the whole
change. Only `y` installs. It keeps the old script as `npt-copier.previous`.

The change is one new script, forty-three tests (I1 to I9), a README section, and one change to a test of
plan 0012. Nothing in `template/` changes, and Copier never copies a file in `scripts/`.

## Motivation

The owner asked for this on 2026-12-02: a script that "creates a reinstall-npt-copier script
following the directions in this chat and the readme", that takes the semver tag as its argument,
skips the reinstall if the tag is not in that format, and is run by a `bash` call with the tag, not
installed as a local bin command. The README must say how to use it, and how to set its permissions.

Observed 2026-12-02 on this machine, with git 2.34.1 and gpg 2.2.27.

- **The installed script.** `~/.local/bin/npt-copier` is a regular file of 5193 bytes, not a symlink.
  It is byte-identical to `scripts/new-project.sh` at `889d1e2` and at `2b179ba`, and it is not the
  script of plan 0005. Nothing points it at a version.
- **The steps that exist today.** The README ("Set up the script") gives `curl` of the file at a
  commit SHA into `~/.local/bin/npt-copier`, `less` to read it, and `chmod +x`. The steps in this
  chat added: find the SHA of the tag, download to `npt-copier.new`, compare with the checkout, then
  `mv` it over the old one.
- **A tag names a commit.** `git ls-remote --tags https://github.com/jga/npt.git v0.1.0` prints two
  lines for an annotated tag: the tag object (`9a65e89...`) and, for `v0.1.0^{}`, the commit
  (`889d1e2...`). A lightweight tag prints one line. The README says "Pin by commit SHA, not by tag.
  A tag can move." So the script must use the commit, and say which.
- **The tag can be cloned, and its signature checked.** `git clone --depth 1 --branch v0.1.0` on
  GitHub gave a clone at `889d1e2`, and `refs/tags/v0.1.0` in the clone is the tag object, so
  `git verify-tag` works on it. With the owner's keyring it printed `GOODSIG 9EA780A2CB76BCD3`. With
  an empty keyring it printed `NO_PUBKEY`. For an unsigned annotated tag it printed `error: no
  signature found`, and for a lightweight tag `cannot verify a non-tag object of type commit`.
- **The key ring follows `HOME`.** gpg reads `~/.gnupg` unless `GNUPGHOME` is set. A run with a
  temporary `HOME` printed "not in your keyring" for the owner's own signed tag. This matters only for
  tests.
- **A dry run of the prototype on the real remote.** With the real `HOME`, `v0.1.0` printed
  `signature: good`, found the installed script identical to it, and stopped: "already the script of
  v0.1.0. Nothing to do." A missing tag exited 1, and `0.1.0` exited 2. The installed script and
  `~/.local/bin` were unchanged afterwards.
- **A signed tag that was changed after signing is caught.** In a local repo I signed a tag with a
  throwaway key, changed its message and kept the signature block, and pointed the tag at the changed
  object. `git verify-tag` reported a bad signature (test I7).
- **`new-project.sh` has no `curl`**, and the README threat model says so. A reinstall script that
  clones with `git` keeps that true. A `curl` of the raw file gives no signature to check.
- **The tests found one bug in my first draft.** With `set -u`, an `EXIT` trap that read a `local`
  variable failed after `main` returned, so every successful install exited 1 although it had
  installed the file. The script now keeps the temp directory in a global.
- **A test of plan 0012 is fragile.** R3 checks that the *last* line of `CHANGELOG.md` holds the
  rename command. The line this plan adds comes after it, and R3 failed. It must look for the line
  that starts "- Unreleased — MAJOR".

## Scope

In scope:

- `scripts/reinstall-npt-copier.sh` (new, mode 755).
- `tests/test_generate.py`: tests I1 to I9, and the check in R3.
- `README.md`: a new section "Reinstall the script from a tag", one bullet in "Set up the script",
  and one bullet in "Threat model".
- `.github/workflows/test.yml`: the name of the test step lists test IDs. Add `I1 to I9`.
- One `CHANGELOG.md` line.

Not in scope:

- `scripts/new-project.sh`. It does not change.
- Installing the new script on `PATH`, or making it update itself.
- A check for a newer tag, an uninstall, or a rollback command. The README names the one `mv` that
  goes back.
- Running the installed script. The script copies it and never runs it.
- Trust in the signing key. `git verify-tag` says the signature matches a key in your keyring. It
  does not say whose key it is (Q4).
- `npt-copier` for Windows and macOS. They stay as the README says.

## Options considered

1. **Leave the manual steps in the README.** Rejected. Six steps by hand are how an old script stayed
   installed.
2. **A script that downloads the file with `curl` by commit SHA.** The README's method. Rejected
   (Q3).
3. **A script that clones the tag with `git`.** Chosen (Q3).
4. **A `Makefile` target or a shell function in your profile.** Rejected. The owner wants a file that
   is run with `bash` and a tag, not a built-in command.
5. **Make `npt-copier` update itself.** Rejected. A tool that rewrites itself is harder to read before
   it runs.

## Design

Four changes.

**Change 1.** Add `scripts/reinstall-npt-copier.sh` with mode 755. It ran in a scratch copy. It
passes `shellcheck` 0.10.0.1 and `bash -n`:

```bash
#!/usr/bin/env bash
# Replace the installed npt-copier with the script of a tag of the npt repo.
# Run it with bash, from a checkout, and give it a semver tag:
#   bash scripts/reinstall-npt-copier.sh v0.3.0
# It is a helper, not a command to put on PATH. See README.md.
set -euo pipefail

NPT_REPO_URL="${NPT_REPO_URL:-https://github.com/jga/npt.git}"
TAG_PATTERN='^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$'

usage() {
  cat <<'USAGE'
Usage: bash scripts/reinstall-npt-copier.sh <tag>

  <tag>  A semver tag of the npt repo: v<major>.<minor>.<patch>, for example v0.3.0.
         Any other form is skipped: nothing is installed, and the exit code is 2.

Installs scripts/new-project.sh of that tag as ~/.local/bin/npt-copier. If the tag
signature is good, it shows a one-line summary of the change. Otherwise it shows the full
change. Then it asks before it writes. The old script is kept as npt-copier.previous.

Environment:
  NPT_REPO_URL  Repository to read the tag from. Default: https://github.com/jga/npt.git
USAGE
}

fail() {
  local code=$1
  shift
  printf 'reinstall-npt-copier: %s\n' "$*" >&2
  exit "$code"
}

valid_tag() {
  [[ $1 =~ $TAG_PATTERN ]]
}

# The temp directory is global: the EXIT trap runs after main returns, when a local is gone.
TMP_DIR=""
cleanup() {
  if [[ -n $TMP_DIR ]]; then
    rm -rf "$TMP_DIR"
  fi
}

# Print the commit that the tag names. An annotated tag has a second, peeled line.
resolve_commit() {
  local tag=$1 out sha
  out=$(GIT_TERMINAL_PROMPT=0 git ls-remote --tags "$NPT_REPO_URL" "refs/tags/$tag" "refs/tags/$tag^{}") ||
    fail 1 "cannot read $NPT_REPO_URL"
  sha=$(printf '%s\n' "$out" | awk -v t="refs/tags/$tag^{}" '$2 == t { print $1; exit }')
  if [[ -z $sha ]]; then
    sha=$(printf '%s\n' "$out" | awk -v t="refs/tags/$tag" '$2 == t { print $1; exit }')
  fi
  [[ $sha =~ ^[0-9a-f]{40}$ ]] || fail 1 "tag $tag is not in $NPT_REPO_URL. Nothing was installed."
  printf '%s\n' "$sha"
}

# Print one word for the signature of the tag in clone $1: good, bad, unknown-key or unsigned.
signature_state() {
  local raw
  raw=$(git -C "$1" verify-tag --raw "$2" 2>&1) || true
  case $raw in
    *BADSIG* | *EXPKEYSIG* | *REVKEYSIG* | *EXPSIG*) printf 'bad\n' ;;
    *GOODSIG*) printf 'good\n' ;;
    *NO_PUBKEY*) printf 'unknown-key\n' ;;
    *) printf 'unsigned\n' ;;
  esac
}

# Print "N lines added, M removed" for the change from file $1 to file $2.
change_summary() {
  { diff -u "$1" "$2" || true; } | tail -n +3 |
    awk '/^\+/ { added++ } /^-/ { removed++ } END { printf "%d lines added, %d removed", added, removed }'
}

confirm() {
  local answer=""
  printf '%s [y/N] ' "$1" >&2
  read -r answer || true
  [[ $answer == y || $answer == Y ]]
}

main() {
  case ${1:-} in
    -h | --help)
      usage
      return 0
      ;;
    '')
      usage >&2
      return 2
      ;;
  esac
  [[ $# -eq 1 ]] || fail 2 "expected one argument, a semver tag like v1.2.3. Skipped: nothing was installed."
  local tag=$1
  valid_tag "$tag" ||
    fail 2 "$(printf '%q' "$tag") is not a semver tag like v1.2.3. Skipped: nothing was installed."
  command -v git >/dev/null 2>&1 || fail 1 "git is not on PATH"

  local dest="${HOME:?HOME is not set}/.local/bin/npt-copier"
  TMP_DIR=$(mktemp -d)
  trap cleanup EXIT

  local sha
  sha=$(resolve_commit "$tag")
  printf '%s is commit %s\n' "$tag" "$sha"

  GIT_TERMINAL_PROMPT=0 git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$tag" \
    "$NPT_REPO_URL" "$TMP_DIR/src" || fail 1 "cannot clone $tag from $NPT_REPO_URL"
  [[ $(git -C "$TMP_DIR/src" rev-parse HEAD) == "$sha" ]] ||
    fail 1 "the clone is not at commit $sha. The tag moved while it was read. Nothing was installed."

  local signature
  signature=$(signature_state "$TMP_DIR/src" "$tag")
  case $signature in
    good) printf 'signature: good\n' ;;
    bad) fail 1 "the signature of $tag is bad. Nothing was installed." ;;
    unknown-key) printf 'warning: the key that signed %s is not in your keyring, so it is not verified\n' "$tag" >&2 ;;
    *) printf 'warning: %s is not signed, so it is not verified\n' "$tag" >&2 ;;
  esac

  local new="$TMP_DIR/src/scripts/new-project.sh"
  [[ -f $new ]] || fail 1 "$tag has no scripts/new-project.sh. Nothing was installed."
  [[ $(head -n 1 "$new") == '#!/usr/bin/env bash' ]] || fail 1 "scripts/new-project.sh of $tag has no bash shebang. Nothing was installed."
  bash -n "$new" || fail 1 "scripts/new-project.sh of $tag has a syntax error. Nothing was installed."

  if [[ -f $dest ]]; then
    if cmp -s "$dest" "$new"; then
      printf 'npt-copier at %s is already the script of %s. Nothing to do.\n' "$dest" "$tag"
      return 0
    fi
    if [[ $signature == good ]]; then
      printf 'the script of %s changes the installed one by: %s\n' "$tag" "$(change_summary "$dest" "$new")"
    else
      printf 'changes from the installed script to the script of %s (not verified, so read them):\n' "$tag"
      { diff -u "$dest" "$new" || true; }
    fi
  elif [[ $signature == good ]]; then
    printf 'no npt-copier is installed at %s yet. The script of %s has %s lines.\n' \
      "$dest" "$tag" "$(wc -l <"$new" | tr -d ' ')"
  else
    printf 'no npt-copier is installed at %s yet. The script of %s (not verified, so read it):\n' "$dest" "$tag"
    cat "$new"
  fi

  confirm "Install the script of $tag (commit ${sha:0:7}) as $dest?" || fail 1 "not confirmed. Nothing was installed."

  mkdir -p "$(dirname "$dest")"
  if [[ -f $dest ]]; then
    cp -p "$dest" "$dest.previous"
  fi
  cp "$new" "$dest.new"
  chmod 755 "$dest.new"
  mv -f "$dest.new" "$dest"
  printf 'installed: %s (from %s, commit %s)\n' "$dest" "$tag" "$sha"
  case ":$PATH:" in
    *":$(dirname "$dest"):"*) ;;
    *) printf 'note: %s is not on your PATH\n' "$(dirname "$dest")" ;;
  esac
}

# Run main only when the file is executed. Tests source the file and call the functions.
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
  main "$@"
fi
```

Points about its behaviour:

- Only the exact form `v<major>.<minor>.<patch>` passes, with no leading zeros. `main`, `0.3.0`,
  `v0.3`, `v1.0.0-rc.1` and `v1.2.3; touch x` are skipped (Q1, Q2).
- It never runs the script it installs. It runs `bash -n` on it, which parses and does not run.
- The new script is written next to the old one as `npt-copier.new`, then moved with `mv -f`, so a
  failure leaves the old script in place.
- The diff and the installed bytes come from the same file in the temp clone. There is no second
  download between reading and installing (B1).

**Change 2.** Tests, at the end of `tests/test_generate.py`. They need no network: a local git repo
with tags stands in for GitHub. The signed-tag tests make a throwaway key in a temp `GNUPGHOME`, and
are skipped when `gpg` is not on `PATH`. All forty-three ran and passed, with the rest
of the suite (179 of 179). Their test IDs are `I1` to `I9`. The IDs `T`, `N`, `P`, `U`, `G`, `L`,
`O`, `D`, `C`, `M` and `R` are in use:

```python
# --- plan 0013: scripts/reinstall-npt-copier.sh, tests I1 to I9 --------------------------------

REINSTALL = REPO / "scripts" / "reinstall-npt-copier.sh"
SCRIPT_BODIES = {
    "v0.1.0": "#!/usr/bin/env bash\necho one\n",
    "v0.2.0": "#!/usr/bin/env bash\necho two\n",
    "head": "#!/usr/bin/env bash\necho three, after the last tag\n",
}


def reinstall_repo(tmp_path: Path, sign_with=None) -> Path:
    """A local repo whose scripts/new-project.sh differs at v0.1.0, at v0.2.0 and at HEAD."""
    repo = tmp_path / "npt_origin"
    (repo / "scripts").mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    for tag in ("v0.1.0", "v0.2.0", "head"):
        (repo / "scripts" / "new-project.sh").write_text(SCRIPT_BODIES[tag])
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", tag)
        if tag != "head":
            if tag == "v0.2.0" and sign_with:
                git(repo, "-c", f"user.signingkey={sign_with}", "tag", "-s", tag, "-m", tag)
            else:
                git(repo, "tag", "-a", tag, "-m", tag)
    return repo


def run_reinstall(args, home: Path, repo: Path, stdin="", extra_env=None):
    env = {**os.environ, "HOME": str(home), "NPT_REPO_URL": str(repo), **(extra_env or {})}
    return subprocess.run(
        ["bash", str(REINSTALL), *args], env=env, input=stdin, capture_output=True, text=True
    )


def installed(home: Path) -> Path:
    return home / ".local" / "bin" / "npt-copier"


def valid_tag(script_path: Path, tag: str) -> bool:
    result = subprocess.run(
        ["bash", "-c", 'source "$1" && valid_tag "$2"', "bash", str(script_path), tag]
    )
    return result.returncode == 0


VALID_TAGS = ["v0.3.0", "v1.0.0", "v10.20.30", "v0.0.0"]
INVALID_TAGS = ["0.3.0", "v0.3", "v1.2.3.4", "v0.3.0-rc.1", "v0.3.0+build", "V0.3.0", "main", "v01.2.3",
                "v1..2", "v1.2.3 ", " v1.2.3", "", "v1.2.3; touch pwned", "v1.2.3\n"]


@pytest.mark.parametrize("tag", VALID_TAGS)
def test_i1_a_semver_tag_is_accepted(tag):
    assert valid_tag(REINSTALL, tag)


@pytest.mark.parametrize("tag", INVALID_TAGS)
def test_i1_any_other_form_is_refused(tag):
    assert not valid_tag(REINSTALL, tag)


def test_i1_negative_control_a_loose_pattern_accepts_a_bad_tag(tmp_path):
    loose = tmp_path / "loose.sh"
    loose.write_text(REINSTALL.read_text().replace(
        "TAG_PATTERN='^v(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$'", "TAG_PATTERN='^v[0-9.]+$'"))
    assert valid_tag(loose, "v1..2")


@pytest.mark.parametrize("args", [["0.3.0"], ["v0.3"], ["v0.3.0-rc.1"], ["v1.2.3; touch pwned"], ["v0.2.0", "v0.1.0"], []])
def test_i2_a_bad_argument_skips_the_reinstall(tmp_path, args):
    repo, home = reinstall_repo(tmp_path), tmp_path / "home"
    home.mkdir()
    result = run_reinstall(args, home, repo)
    assert result.returncode == 2
    assert not (home / ".local").exists()
    assert not (tmp_path / "pwned").exists() and not Path("pwned").exists()
    if args:
        assert "Skipped: nothing was installed" in result.stderr


def test_i2_help_exits_0_and_names_the_format(tmp_path):
    result = run_reinstall(["--help"], tmp_path, tmp_path)
    assert result.returncode == 0 and "v<major>.<minor>.<patch>" in result.stdout


def test_i3_the_script_of_the_tag_is_installed_and_the_old_one_is_kept(tmp_path):
    repo, home = reinstall_repo(tmp_path), tmp_path / "home"
    installed(home).parent.mkdir(parents=True)
    installed(home).write_text("old script\n")
    result = run_reinstall(["v0.2.0"], home, repo, stdin="y\n")
    assert result.returncode == 0, result.stderr
    assert installed(home).read_text() == SCRIPT_BODIES["v0.2.0"]
    assert installed(home).read_text() != SCRIPT_BODIES["head"]
    assert installed(home).stat().st_mode & 0o777 == 0o755
    assert (installed(home).parent / "npt-copier.previous").read_text() == "old script\n"
    assert not (installed(home).parent / "npt-copier.new").exists()
    assert "+echo two" in result.stdout and "is not signed" in result.stderr


def test_i3_a_first_install_makes_the_directory(tmp_path):
    repo, home = reinstall_repo(tmp_path), tmp_path / "home"
    result = run_reinstall(["v0.1.0"], home, repo, stdin="y\n")
    assert result.returncode == 0, result.stderr
    assert installed(home).read_text() == SCRIPT_BODIES["v0.1.0"]
    assert installed(home).stat().st_mode & 0o777 == 0o755
    assert not (installed(home).parent / "npt-copier.previous").exists()


@pytest.mark.parametrize("stdin", ["n\n", "\n", "yes please\n", ""])
def test_i4_anything_but_y_installs_nothing(tmp_path, stdin):
    repo, home = reinstall_repo(tmp_path), tmp_path / "home"
    installed(home).parent.mkdir(parents=True)
    installed(home).write_text("old script\n")
    result = run_reinstall(["v0.2.0"], home, repo, stdin=stdin)
    assert result.returncode == 1 and "Nothing was installed" in result.stderr
    assert installed(home).read_text() == "old script\n"
    assert sorted(p.name for p in installed(home).parent.iterdir()) == ["npt-copier"]


def test_i5_a_tag_that_does_not_exist_installs_nothing(tmp_path):
    repo, home = reinstall_repo(tmp_path), tmp_path / "home"
    result = run_reinstall(["v9.9.9"], home, repo, stdin="y\n")
    assert result.returncode == 1 and "is not in" in result.stderr
    assert not (home / ".local").exists()


def test_i6_an_installed_script_that_is_already_the_tag_is_left_alone(tmp_path):
    repo, home = reinstall_repo(tmp_path), tmp_path / "home"
    installed(home).parent.mkdir(parents=True)
    installed(home).write_text(SCRIPT_BODIES["v0.2.0"])
    result = run_reinstall(["v0.2.0"], home, repo, stdin="")
    assert result.returncode == 0 and "already the script of v0.2.0" in result.stdout
    assert not (installed(home).parent / "npt-copier.previous").exists()


needs_gpg = pytest.mark.skipif(shutil.which("gpg") is None, reason="gpg is not on PATH")


def throwaway_key(gnupg: Path) -> str:
    gnupg.mkdir(mode=0o700)
    env = {**os.environ, "GNUPGHOME": str(gnupg)}
    subprocess.run(
        ["gpg", "--batch", "--pinentry-mode", "loopback", "--passphrase", "", "--quick-gen-key",
         "Test Signer <t@example.invalid>", "rsa2048", "sign", "never"],
        env=env, check=True, capture_output=True,
    )
    listing = subprocess.run(["gpg", "--list-secret-keys", "--with-colons"], env=env, capture_output=True, text=True)
    return next(line.split(":")[4] for line in listing.stdout.splitlines() if line.startswith("sec"))


@needs_gpg
def test_i7_a_signed_tag_is_verified_and_an_unknown_key_is_a_warning(tmp_path):
    gnupg = tmp_path / "gnupg"
    key = throwaway_key(gnupg)
    env_signer = {**os.environ, "GNUPGHOME": str(gnupg)}
    try:
        old_env = os.environ.copy()
        os.environ["GNUPGHOME"] = str(gnupg)
        repo = reinstall_repo(tmp_path, sign_with=key)
        good = run_reinstall(["v0.2.0"], tmp_path / "home_good", repo, stdin="n\n", extra_env={"GNUPGHOME": str(gnupg)})
        assert "signature: good" in good.stdout, good.stdout + good.stderr
        empty = tmp_path / "empty_gnupg"
        empty.mkdir(mode=0o700)
        unknown = run_reinstall(["v0.2.0"], tmp_path / "home_unknown", repo, stdin="n\n", extra_env={"GNUPGHOME": str(empty)})
        assert "not in your keyring" in unknown.stderr and "signature: good" not in unknown.stdout
        unsigned = run_reinstall(["v0.1.0"], tmp_path / "home_unsigned", repo, stdin="n\n", extra_env={"GNUPGHOME": str(gnupg)})
        assert "is not signed" in unsigned.stderr
    finally:
        os.environ.clear()
        os.environ.update(old_env)
        subprocess.run(["gpgconf", "--kill", "gpg-agent"], env=env_signer, capture_output=True)


@needs_gpg
def test_i7_a_tag_with_a_bad_signature_installs_nothing(tmp_path):
    gnupg = tmp_path / "gnupg"
    key = throwaway_key(gnupg)
    env = {**os.environ, "GNUPGHOME": str(gnupg)}
    try:
        old_env = os.environ.copy()
        os.environ["GNUPGHOME"] = str(gnupg)
        repo = reinstall_repo(tmp_path, sign_with=key)
        home = tmp_path / "home"
        # Change the message of the signed tag object, and keep its signature block.
        body = git(repo, "cat-file", "tag", "v0.2.0").stdout
        forged = body.replace("\nv0.2.0\n-----BEGIN", "\nv0.2.0 (forged)\n-----BEGIN", 1)
        assert forged != body
        forged_id = subprocess.run(
            ["git", "hash-object", "-t", "tag", "-w", "--stdin"], cwd=repo, input=forged, capture_output=True, text=True, check=True
        ).stdout.strip()
        git(repo, "update-ref", "refs/tags/v0.2.0", forged_id)
        result = run_reinstall(["v0.2.0"], home, repo, stdin="y\n", extra_env={"GNUPGHOME": str(gnupg)})
        assert result.returncode == 1 and "signature of v0.2.0 is bad" in result.stderr, result.stdout + result.stderr
        assert not (home / ".local").exists()
    finally:
        os.environ.clear()
        os.environ.update(old_env)
        subprocess.run(["gpgconf", "--kill", "gpg-agent"], env=env, capture_output=True)


def test_i8_the_script_is_plain_bash_and_runnable():
    text = REINSTALL.read_text()
    assert_no_dangerous_calls(text)
    assert os.access(REINSTALL, os.X_OK)
    assert text.startswith("#!/usr/bin/env bash\n")


def test_i8_negative_control_a_planted_eval_is_caught():
    with pytest.raises(AssertionError):
        assert_no_dangerous_calls(REINSTALL.read_text() + '\neval "$1"\n')


@pytest.mark.skipif(shutil.which("uvx") is None, reason="uvx is not on PATH")
def test_i8_shellcheck_passes():
    result = run(["uvx", "--from", "shellcheck-py==0.10.0.1", "shellcheck", REINSTALL], check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def test_i8_readme_gives_the_command_and_the_permissions():
    readme = (REPO / "README.md").read_text()
    assert "bash scripts/reinstall-npt-copier.sh v" in readme
    assert "chmod 755 scripts/reinstall-npt-copier.sh" in readme
    assert "not meant to be put on your `PATH`" in readme


@needs_gpg
def test_i9_a_good_signature_gets_a_one_line_summary_and_no_diff(tmp_path):
    gnupg = tmp_path / "gnupg"
    key = throwaway_key(gnupg)
    env = {**os.environ, "GNUPGHOME": str(gnupg)}
    try:
        old_env = os.environ.copy()
        os.environ["GNUPGHOME"] = str(gnupg)
        repo, home = reinstall_repo(tmp_path, sign_with=key), tmp_path / "home"
        installed(home).parent.mkdir(parents=True)
        installed(home).write_text("old script\n")
        result = run_reinstall(["v0.2.0"], home, repo, stdin="n\n", extra_env={"GNUPGHOME": str(gnupg)})
        assert "signature: good" in result.stdout, result.stdout + result.stderr
        assert "changes the installed one by: 2 lines added, 1 removed" in result.stdout
        assert "@@" not in result.stdout and "+echo two" not in result.stdout
    finally:
        os.environ.clear()
        os.environ.update(old_env)
        subprocess.run(["gpgconf", "--kill", "gpg-agent"], env=env, capture_output=True)


def test_i9_an_unverified_tag_gets_the_full_change(tmp_path):
    repo, home = reinstall_repo(tmp_path), tmp_path / "home"
    installed(home).parent.mkdir(parents=True)
    installed(home).write_text("old script\n")
    changed = run_reinstall(["v0.2.0"], home, repo, stdin="n\n")
    assert "not verified, so read them" in changed.stdout
    assert "@@" in changed.stdout and "+echo two" in changed.stdout
    first = run_reinstall(["v0.1.0"], tmp_path / "home2", repo, stdin="n\n")
    assert "not verified, so read it" in first.stdout and SCRIPT_BODIES["v0.1.0"] in first.stdout


def test_i9_nothing_waits_for_a_key_and_no_pager_runs(tmp_path):
    text = REINSTALL.read_text()
    assert "less" not in text.replace("unless", "") and "PAGER" not in text
```

Also, in the test `assert_migration_is_documented` (plan 0012, test R3), replace the check of the
last line of `CHANGELOG.md`:

```diff
-    assert MIGRATION_COMMAND in changelog.strip().splitlines()[-1], "last CHANGELOG line does not give it"
+    major = [line for line in changelog.splitlines() if line.startswith("- Unreleased — MAJOR")]
+    assert major and MIGRATION_COMMAND in major[-1], "the MAJOR CHANGELOG line does not give it"
```

**Change 3.** `README.md`. A new section before "Use the script":

````markdown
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
````

One bullet at the end of the list in "Set up the script":
"To update it later, use `scripts/reinstall-npt-copier.sh` (next section)." One bullet in "Threat
model", after "Pin by commit SHA, not by tag. A tag can move.":

```markdown
- `scripts/reinstall-npt-copier.sh` reads a tag, so it turns the tag into a commit first, prints
  it, and checks that its clone is at that commit. It has no `eval`, no `curl` and no `sh -c`. Its
  only network use is `git ls-remote` and `git clone`. It checks the tag signature, shows the full
  diff when the tag is not verified, and asks before it writes. It never runs the script it installs.
```

**Change 4.** Add `I1 to I9` to the CI step name. Commit the script with its execute bit
(`git ls-files -s scripts/reinstall-npt-copier.sh` must show `100755`). One `CHANGELOG.md` line, after
the MAJOR line of plan 0012:

`- Unreleased — new `scripts/reinstall-npt-copier.sh <tag>`: replaces the installed `npt-copier` with the script of a semver tag (`v1.2.3`), checks the tag signature, shows a diff and asks first. Any other argument is skipped. Run it with `bash`; it is not put on `PATH`. Plan: [journal/0013_reinstall_npt_copier_script.md](journal/0013_reinstall_npt_copier_script.md)`

## Verification

| ID | Check | Negative control |
|---|---|---|
| V1 | The full suite passes. On `7d37f8e` the count is 136 on a git-free copy, and 179 with this plan. | Each row below. |
| V2 | **I1**: `valid_tag` accepts four tags (`v0.3.0`, `v1.0.0`, `v10.20.30`, `v0.0.0`) and refuses fourteen (no `v`, two parts, four parts, a pre-release, build metadata, capital `V`, a branch name, a leading zero, `v1..2`, spaces, empty, a shell fragment, a trailing newline). | A scratch script with the pattern `^v[0-9.]+$` accepts `v1..2`. Observed 2026-12-02. |
| V3 | **I2**: a bad argument, a second argument, or none exits 2, creates no `.local` directory, runs no command from the argument, and says "Skipped: nothing was installed". `--help` exits 0. | A valid tag in the same harness (I3) installs. |
| V4 | **I3**: the installed file is the script of the tag, not of `HEAD` (they differ in the test), has mode 755, the old script is `npt-copier.previous`, no `npt-copier.new` is left, and the diff is printed. A first install makes `~/.local/bin`. | The test asserts that the tag's text differs from the text of `HEAD`. |
| V5 | **I4**: `n`, an empty line, `yes please` and no input all install nothing and leave the old script and the directory as they were. **I5**: a missing tag exits 1. **I6**: an installed script equal to the tag is left alone, exit 0. | I3 shows the same harness installs on `y`. |
| V6 | **I7**: with a throwaway key, a signed tag prints `signature: good`. An unknown key and an unsigned tag print a warning and go on. A signed tag changed after signing is "bad", exits 1 and installs nothing. | The unforged tag in the same test is good. |
| V7 | **I8**: no `eval`, `curl`, `wget` or `sh -c` in the script, the file is executable, `shellcheck` passes, and the README holds the `bash scripts/reinstall-npt-copier.sh v` command, the `chmod 755` line and "not meant to be put on your `PATH`". | A planted `eval "$1"` fails the gate. |
| V8 | The scrub gate (`test_n10_scrub_gate_covers_scripts`) passes on the new file. | It already has its control (N10). |
| V10 | **I9**: with a good signature the output has a one-line summary ("changes the installed one by: 2 lines added, 1 removed") and no diff. With an unsigned tag the output has the whole diff, and a first install prints the whole script. The script has no pager. | The two cases in the same harness differ: the good one has no `@@`, the unsigned one has. Observed 2026-12-02. |
| V9 | By hand, once, after the tag `v0.3.0` is pushed: `bash scripts/reinstall-npt-copier.sh v0.3.0`, answer `y`. Then `diff ~/.local/bin/npt-copier <(git show v0.3.0:scripts/new-project.sh)` is empty, `~/.local/bin/npt-copier.previous` is the old script, and `npt-copier` makes a `language=other` project with no `pyproject.toml`. | Not run. It needs the tag. |

V1 to V8 ran in a scratch copy on 2026-12-02. On the real remote, a dry run (answering no to every
prompt) printed `signature: good` for `v0.1.0`, exited 1 for a missing tag, and exited 2 for `0.1.0`.
V9 has not been run.

## Blockers

### B1 — The file you read could differ from the file that gets installed [resolved]

Resolved 2026-12-02. The script resolves the tag to a commit, stops if the clone is not at it, stops on a bad signature, and installs the bytes of the file the diff showed. I3 and I7 pass, and a dry run on the real remote behaved as the tests do.

The script installs code that you will run, from a tag. A tag can move, and a second download after
you read the diff could return other bytes. Either way the file that you approve is not the file that
runs.

Three places where this can happen, and what the design does at each:

- **The tag moves between two reads.** `git ls-remote` resolves the tag to a commit, and `git clone`
  then fetches the tag. If the tag moved in between, the clone is at another commit. The script
  compares `git rev-parse HEAD` of the clone with the resolved commit, and stops if they differ.
- **A second download.** The diff is made from the file in the temp clone. The installed bytes are
  copied from that same file. There is no second fetch.
- **A forged tag.** `git verify-tag` checks the signature. A signature that does not match stops the
  run (I7 changes a signed tag after signing, and the run stops). An unsigned tag, or a key that is
  not in your keyring, only warns (Q4), and the diff and the prompt are still the check.

**Decision (owner, 2026-12-02).** Resolve the tag to a commit and print it. Clone the tag, and stop if the clone is
not at that commit. Verify the signature, and stop on a bad one. Install the bytes of the file that
the diff showed, from the same temp clone, and run nothing from it. Tests I3 and I7 hold this:
the installed text is the tag's and not `HEAD`'s, and a changed signed tag installs nothing. Tested
2026-12-02. The tag moving between two reads has no test, because the test would need two commands
inside one run. It is a plain comparison of two values.

## Questions

### Q1 — What "skip" means for a bad argument

The owner wants the reinstall skipped when the argument is not a semver tag. The script could print a
message and exit 0 (a quiet skip), or exit non-zero.

**Decision (owner, 2026-12-02).** Exit 2, print "Skipped: nothing was installed", and change nothing. `new-project.sh`
already exits 2 for a bad argument. A caller, a shell `&&` chain, or a person who misses the line then
sees that the install did not happen. Tests I2 hold it, including that nothing is created and that no
command in the argument runs.

### Q2 — How strict the tag format is

Full semver also allows a pre-release (`v1.0.0-rc.1`) and build metadata (`v1.0.0+5`). This repo's tag
is `v0.1.0`, and the new ones are `v0.2.0` and `v0.3.0`. The format is the only guard between the
argument and `git`.

**Decision (owner, 2026-12-02).** Accept only `v<major>.<minor>.<patch>`, with no leading zeros, and refuse the
rest, including a pre-release and build metadata, a missing `v`, and a capital `V`. The repo has no
pre-release tags. A wider format is a wider argument for `git`, and it can be widened with one line
and two tests when a release needs it.

### Q3 — How the script gets the file: `git` or `curl`

The README installs with `curl` of the raw file at a commit SHA. The script could do the same.

**Decision (owner, 2026-12-02).** Use `git`: `ls-remote` for the commit, then a shallow `clone` of the tag. A raw
file carries no signature, so `curl` could not check it. `git` also keeps the README's statement that
the scripts have no `curl`, it works with `NPT_REPO_URL` for a fork or a local clone, and the tests
can run without a network. The cost is that `git` is a required tool, and `new-project.sh` already
requires it.

### Q4 — What the script does with a tag that is not verified

`git verify-tag` has four outcomes. The signature is good, it is bad, the tag is unsigned, or the key
is not in your keyring. The script could stop unless the signature is good.

**Decision (owner, 2026-12-02).** Stop on a bad signature. Warn and go on for an unsigned tag or an unknown key,
because the diff and the `[y/N]` prompt follow, and a fork that does not sign tags can still use the
script. Print `signature: good` for a good one. This checks that the tag was signed by a key in your
keyring. It does not check which key. If you want that, the next step is to compare the key's
fingerprint with one you keep, and this plan does not add it.

### Q5 — The prompt, and the backup

The script takes one argument. A second argument such as `--yes` is not allowed, and a piped `yes`
would also answer the prompt.

**Decision (owner, 2026-12-02).** Ask `[y/N]` on standard input after the diff, and install only on `y` or `Y`. Any
other answer, or no input, installs nothing and exits 1. Keep the old script as
`~/.local/bin/npt-copier.previous` (one generation, replaced on each install), so that one `mv` goes
back. Tests I4 hold the prompt, and I3 holds the backup.

### Q6 — The name and where it lives

The existing script is `scripts/new-project.sh`, installed as `npt-copier`. The new one is not meant
to be installed on `PATH`.

**Decision (owner, 2026-12-02).** Name it `scripts/reinstall-npt-copier.sh`, with the `.sh` suffix, as
`new-project.sh` has. It sits outside `template/`, so Copier never copies it and its tests and the
scrub gate cover it with the other scripts. The README tells you to run it with `bash` from a
checkout and to set mode 755 only if you want to run it by its path.

## Recommendations

In priority order. Each entry is a copy of the solution in its item.

#### B1 — The file you read could differ from the file that gets installed [resolved]

**Decision (owner, 2026-12-02).** Resolve the tag to a commit and print it. Clone the tag, and stop if the clone is
not at that commit. Verify the signature, and stop on a bad one. Install the bytes of the file that
the diff showed, from the same temp clone, and run nothing from it. Tests I3 and I7 hold this:
the installed text is the tag's and not `HEAD`'s, and a changed signed tag installs nothing. Tested
2026-12-02. The tag moving between two reads has no test, because the test would need two commands
inside one run. It is a plain comparison of two values.

#### Q1 — What "skip" means for a bad argument

**Decision (owner, 2026-12-02).** Exit 2, print "Skipped: nothing was installed", and change nothing. `new-project.sh`
already exits 2 for a bad argument. A caller, a shell `&&` chain, or a person who misses the line then
sees that the install did not happen. Tests I2 hold it, including that nothing is created and that no
command in the argument runs.

#### Q3 — How the script gets the file: `git` or `curl`

**Decision (owner, 2026-12-02).** Use `git`: `ls-remote` for the commit, then a shallow `clone` of the tag. A raw
file carries no signature, so `curl` could not check it. `git` also keeps the README's statement that
the scripts have no `curl`, it works with `NPT_REPO_URL` for a fork or a local clone, and the tests
can run without a network. The cost is that `git` is a required tool, and `new-project.sh` already
requires it.

#### Q4 — What the script does with a tag that is not verified

**Decision (owner, 2026-12-02).** Stop on a bad signature. Warn and go on for an unsigned tag or an unknown key,
because the diff and the `[y/N]` prompt follow, and a fork that does not sign tags can still use the
script. Print `signature: good` for a good one. This checks that the tag was signed by a key in your
keyring. It does not check which key. If you want that, the next step is to compare the key's
fingerprint with one you keep, and this plan does not add it.

#### Q2 — How strict the tag format is

**Decision (owner, 2026-12-02).** Accept only `v<major>.<minor>.<patch>`, with no leading zeros, and refuse the
rest, including a pre-release and build metadata, a missing `v`, and a capital `V`. The repo has no
pre-release tags. A wider format is a wider argument for `git`, and it can be widened with one line
and two tests when a release needs it.

#### Q5 — The prompt, and the backup

**Decision (owner, 2026-12-02).** Ask `[y/N]` on standard input after the diff, and install only on `y` or `Y`. Any
other answer, or no input, installs nothing and exits 1. Keep the old script as
`~/.local/bin/npt-copier.previous` (one generation, replaced on each install), so that one `mv` goes
back. Tests I4 hold the prompt, and I3 holds the backup.

#### Q6 — The name and where it lives

**Decision (owner, 2026-12-02).** Name it `scripts/reinstall-npt-copier.sh`, with the `.sh` suffix, as
`new-project.sh` has. It sits outside `template/`, so Copier never copies it and its tests and the
scrub gate cover it with the other scripts. The README tells you to run it with `bash` from a
checkout and to set mode 755 only if you want to run it by its path.

## Sequencing

1. This plan can land at any time. It reads tags from the remote, not from the checkout, so a
   checkout of `dev` can reinstall any tag that is pushed.
2. To use it for the fix of plan 0005, the tag `v0.3.0` must be pushed first (the release commands
   given with plan 0012). Then V9 is the first real run.
3. Land the script, the tests, the change to R3, the README, the CI step name and `CHANGELOG.md` in
   one commit. The CHANGELOG line comes after the MAJOR line of plan 0012, and R3 must not look at the
   last line (Change 2).
4. Commit the script with mode 755. A copy without the bit still runs with `bash`.

## Implementation notes (2026-12-02)

- The script, tests I1 to I8 (I9 came later, see Corrections), the change to R3, the README section and two bullets, the CI step name
  and `CHANGELOG.md` are in the working tree, uncommitted. The script and the tests are
  byte-identical to the prototype that passed. The script has mode 100755 in the index.
- Suite on a git-free copy: 176 passed (136 plus 40). `shellcheck` passes (test I8). After the
  Corrections below it is 179.
- Dry run of the script from the repo against the real remote, answering no to every prompt:
  `--help` exits 0, `v0.1.0` printed `signature: good` and "already the script of v0.1.0", a missing
  tag exited 1, and `0.3.0`, `v0.3`, `v1.0.0-rc.1` and no argument exited 2. Running the file by its
  path (`./scripts/reinstall-npt-copier.sh`) works, so the execute bit is set. The installed
  `~/.local/bin/npt-copier` was unchanged, and no `npt-copier.*` file appeared.
- Two small corrections made while implementing. The block for the Threat model bullet in Change 3 of
  this plan was empty (I sliced the README between two markers in the wrong order), and it now holds
  the bullet. The bullet was also rewrapped to 100 columns in the README, so the README differs from
  the scratch prototype by those four lines only.
- V9, the first real install, has not been run. It needs the tag `v0.3.0` on the remote.

## Corrections (2026-12-02)

Found by the owner's first real run, `bash scripts/reinstall-npt-copier.sh v0.3.0` on a terminal.

- **The pager confused the owner, and was removed.** The first draft opened the diff in `less`. At the
  end `less` shows `(END)` and waits for `q`. The owner did not know that, pressed Ctrl-C and ended the
  run. That is safe (nothing is written before the prompt, and the temp clone is removed). The pager
  also cleared the screen when it closed, so the diff was not on screen at the `[y/N]` prompt. A first
  fix added a hint line and split `$PAGER` into words (a `PAGER` with arguments such as `less -R`
  failed with "command not found"). The owner then asked why the diff must be read at all.
- **Decision (owner, 2026-12-02): option (a).** The signature is the check when it is good, so:
  - a good signature prints one line, "the script of v0.3.0 changes the installed one by: N lines
    added, M removed", or the line count on a first install, and then the prompt;
  - an unsigned tag or an unknown key prints the whole diff (or the whole script on a first install)
    straight to the terminal, because nothing else verifies it;
  - a bad signature stops the run, as before.
  The pager, its hint, and the `PAGER` handling are gone. Tests I9 now hold the summary, the full
  change for an unverified tag, and that no pager code remains. The wording in B1 ("the bytes of the
  file that the diff showed") means, with a good signature, the bytes of the signed commit.
- **The owner's run installed the script of `v0.3.0`** (commit `7d37f8e`, signature good). The file is
  byte-identical to `scripts/new-project.sh` at that tag, `npt-copier.previous` is the old script, and
  a `language=other` project made with it has no Python files.
- **Dry runs on the real remote after the change** (every prompt answered no): a good signature
  against the old script printed "16 lines added, 1 removed", an empty keyring printed the whole diff,
  and a first install printed "has 201 lines". The installed script was unchanged.
- Five temp clones from my first draft (before the trap fix) were left in `/tmp`, and were removed.
