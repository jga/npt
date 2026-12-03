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
