"""Generation tests for the npt Copier template.

Each test generates a project into a temp directory and checks it. Tests that have a negative
control run the same check against a deliberately broken scratch copy of the template and
require the check to fail.

Run: uv run --with copier==9.19.1 --with pytest pytest -q tests
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"

ANSWERS = {
    "project_name": "Demo Project",
    "one_line_description": "A demo project for the template tests.",
    "language": "python",
    "source_dir": "src",
}

REQUIRED = [
    "CLAUDE.md",
    "README.md",
    ".gitignore",
    ".copier-answers.yml",
    ".claude/conventions.md",
    ".claude/security_privacy.md",
    ".claude/bqrs.md",
    ".claude/architecture_map.md",
    ".claude/docs/environment.md",
    ".claude/docs/known_gaps.md",
    ".claude/docs/bqrs_plan_settings.md",
    ".claude/bqrs_plan_numbering.md",
    "journal/CHANGELOG.md",
    "journal/misc/.gitkeep",
    "journal/private/.gitkeep",
]
FORBIDDEN = [".claude/hooks", ".claude/settings.json"]


# --- helpers ---------------------------------------------------------------------------------


def run(cmd, cwd=None, check=True):
    result = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True)
    if check and result.returncode != 0:
        raise RuntimeError(
            f"{' '.join(str(c) for c in cmd)} exited {result.returncode}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result


def copier(*args, check=True):
    return run([sys.executable, "-m", "copier", *args], check=check)


def data_args(**overrides):
    answers = {**ANSWERS, **overrides}
    out = []
    for key, value in answers.items():
        if value is None:
            continue
        out += ["--data", f"{key}={value}"]
    return out


def generate(template: Path, dst: Path, vcs_ref=None, **overrides):
    dst.mkdir(parents=True, exist_ok=True)
    args = ["copy", "--defaults", "--overwrite", "--quiet", *data_args(**overrides)]
    if vcs_ref:
        args += ["--vcs-ref", vcs_ref]
    copier(*args, template, dst)
    return dst


def scratch_template(tmp_path: Path, name="tpl") -> Path:
    """A copy of the template repo (working files only) that a test may break."""
    dst = tmp_path / name
    skip_everywhere = shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache")

    def ignore(dirpath, names):
        ignored = set(skip_everywhere(dirpath, names))
        if Path(dirpath) == REPO:
            ignored |= {"journal"} & set(names)  # the repo journal, not template/journal
        return ignored

    shutil.copytree(REPO, dst, ignore=ignore)
    return dst


def git(cwd: Path, *args):
    return run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd)


def tree_checksums(root: Path) -> dict:
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file() and ".git" not in p.relative_to(root).parts
    }


# --- checks (each is reused by its negative control) -----------------------------------------


BQRS_PLAN_FILES = [".claude/bqrs.md", ".claude/bqrs_plan_numbering.md", ".claude/docs/bqrs_plan_settings.md"]


def assert_layout(project: Path, use_bqrs_plans=True):
    for rel in REQUIRED:
        if rel in BQRS_PLAN_FILES and not use_bqrs_plans:
            assert not (project / rel).exists(), f"must not exist: {rel}"
        else:
            assert (project / rel).exists(), f"missing {rel}"
    for rel in FORBIDDEN:
        assert not (project / rel).exists(), f"must not exist: {rel}"


SCRUB = [
    r"/home/",
    r"@gmail",
    r"perry",
    r"terrastep",
    r"AKIA[0-9A-Z]{8,}",
    r"BEGIN [A-Z ]*PRIVATE KEY",
    r"s3://",
    r"\.s3\.amazonaws\.com",
]


def assert_scrubbed(template_dir: Path):
    hits = []
    for p in template_dir.rglob("*"):
        if not p.is_file():
            continue
        text = p.read_text(errors="replace")
        for pat in SCRUB:
            if re.search(pat, text, re.IGNORECASE):
                hits.append(f"{p.relative_to(template_dir)}: {pat}")
    assert not hits, hits


def assert_no_jinja_leftovers(project: Path):
    hits = [
        str(p.relative_to(project))
        for p in project.rglob("*")
        if p.is_file()
        and ".git" not in p.relative_to(project).parts
        and re.search(r"\{\{|\{%", p.read_text(errors="replace"))
    ]
    assert not hits, hits


def assert_bqrs_linked_not_imported(project: Path):
    claude = (project / "CLAUDE.md").read_text()
    assert ".claude/bqrs.md" in claude, "CLAUDE.md does not link bqrs.md"
    assert not re.search(r"^@\.claude/bqrs\.md", claude, re.MULTILINE), "bqrs.md is imported"
    assert "Blockers" not in (project / ".claude/conventions.md").read_text()


def assert_paths_resolve(project: Path):
    claude = (project / "CLAUDE.md").read_text()
    paths = re.findall(r"^@(\S+)", claude, re.MULTILINE)
    section = claude.split("## How this file is organized", 1)[1].split("\n## ", 1)[0]
    for token in re.findall(r"`([^`\s]+)`", section):
        if "/" in token or token.endswith(".md"):
            paths.append(token)
    assert paths, "no paths found: the check proves nothing"
    missing = [p for p in paths if not (project / p).exists()]
    assert not missing, missing


# --- T1 ------------------------------------------------------------------------------------


def test_t1_layout(tmp_path):
    assert_layout(generate(REPO, tmp_path / "p"))


def test_t1_negative_control(tmp_path):
    tpl = scratch_template(tmp_path)
    (tpl / "template/.claude/settings.json").write_text("{}\n")
    project = generate(tpl, tmp_path / "p")
    with pytest.raises(AssertionError):
        assert_layout(project)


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


# --- T2: update changes template-owned files only ----------------------------------------


def _git_template(tmp_path: Path) -> Path:
    tpl = scratch_template(tmp_path, "gittpl")
    git(tpl, "init", "-q", "-b", "main")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.0")
    git(tpl, "tag", "v0.1.0")
    return tpl


def _generated_repo(tpl: Path, dst: Path) -> Path:
    generate(tpl, dst, vcs_ref="v0.1.0")
    git(dst, "init", "-q", "-b", "main")
    claude = dst / "CLAUDE.md"
    claude.write_text(claude.read_text() + "\nProject-specific rule: use tabs.\n")
    git(dst, "add", "-A")
    git(dst, "commit", "-q", "-m", "project")
    return dst


def _update(project: Path, ref: str):
    run(
        [sys.executable, "-m", "copier", "update", "--defaults", "--quiet",
         "--vcs-ref", ref],
        cwd=project,
    )


def test_t2_update_changes_conventions_and_keeps_claude_md(tmp_path):
    tpl = _git_template(tmp_path)
    project = _generated_repo(tpl, tmp_path / "p")
    before = (project / "CLAUDE.md").read_bytes()

    conv = tpl / "template/.claude/conventions.md"
    conv.write_text(conv.read_text() + "\n## A new rule (standing preference)\n\nIt is new.\n")
    git(tpl, "commit", "-q", "-am", "v0.1.1")
    git(tpl, "tag", "v0.1.1")

    _update(project, "v0.1.1")
    assert "A new rule" in (project / ".claude/conventions.md").read_text()
    assert (project / "CLAUDE.md").read_bytes() == before


def test_t2_negative_control_skip_if_exists_file_changed_in_template(tmp_path):
    tpl = _git_template(tmp_path)
    project = _generated_repo(tpl, tmp_path / "p")
    before = (project / "CLAUDE.md").read_bytes()

    claude_tpl = tpl / "template/CLAUDE.md.jinja"
    claude_tpl.write_text(claude_tpl.read_text() + "\nTemplate-side change that must not land.\n")
    git(tpl, "commit", "-q", "-am", "v0.1.1")
    git(tpl, "tag", "v0.1.1")

    _update(project, "v0.1.1")
    assert (project / "CLAUDE.md").read_bytes() == before


# --- T3: an existing README.md and CLAUDE.md are not overwritten --------------------------
# ADOPT.md is part of the adoption mode, which ships in v0.2 (see B3 in the plan).


def test_t3_existing_files_are_kept(tmp_path):
    project = tmp_path / "legacy"
    shutil.copytree(FIXTURES / "legacy_project", project)
    before = tree_checksums(project)
    generate(REPO, project)
    after = tree_checksums(project)
    for rel in ("README.md", "CLAUDE.md"):
        assert after[rel] == before[rel], f"{rel} was overwritten"
    assert ".claude/conventions.md" in after


# --- T4 / T7: no trust needed -------------------------------------------------------------


def test_t4_copy_without_trust_succeeds(tmp_path):
    generate(REPO, tmp_path / "p")  # copier refuses an unsafe template without --trust


def test_t4_copier_yml_has_no_unsafe_keys():
    config = yaml.safe_load((REPO / "copier.yml").read_text())
    for key in ("_tasks", "_migrations", "_jinja_extensions"):
        assert key not in config, key


@pytest.mark.parametrize(
    "extra", ["_tasks:\n  - echo hello\n", "_jinja_extensions:\n  - jinja2_time.TimeExtension\n"]
)
def test_t7_unsafe_feature_is_refused_without_trust(tmp_path, extra):
    tpl = scratch_template(tmp_path)
    with (tpl / "copier.yml").open("a") as f:
        f.write("\n" + extra)
    dst = tmp_path / "p"
    dst.mkdir()
    result = copier(
        "copy", "--defaults", "--quiet", *data_args(), tpl, dst, check=False
    )
    assert result.returncode != 0, "copier ran an unsafe template without --trust"
    assert not (dst / "CLAUDE.md").exists()


# --- T5 ---------------------------------------------------------------------------------


def test_t5_scrub_gate_passes_on_the_template():
    assert_scrubbed(REPO / "template")


def test_t5_negative_control(tmp_path):
    tpl = scratch_template(tmp_path)
    (tpl / "template/.claude/docs/environment.md").write_text("see /home/x/notes\n")
    with pytest.raises(AssertionError):
        assert_scrubbed(tpl / "template")


# --- T6 ---------------------------------------------------------------------------------


def test_t6_no_jinja_in_generated_files(tmp_path):
    assert_no_jinja_leftovers(generate(REPO, tmp_path / "p"))


def test_t6_negative_control(tmp_path):
    tpl = scratch_template(tmp_path)
    arch = tpl / "template/.claude/architecture_map.md.jinja"
    arch.write_text(arch.read_text() + "{{ '{{' }} planted\n")
    project = generate(tpl, tmp_path / "p")
    with pytest.raises(AssertionError):
        assert_no_jinja_leftovers(project)


# --- T8 ---------------------------------------------------------------------------------


def test_t8_bqrs_is_linked_not_imported(tmp_path):
    assert_bqrs_linked_not_imported(generate(REPO, tmp_path / "p"))


def test_t8_negative_control(tmp_path):
    project = generate(REPO, tmp_path / "p")
    claude = project / "CLAUDE.md"
    claude.write_text(claude.read_text() + "@.claude/bqrs.md\n")
    with pytest.raises(AssertionError):
        assert_bqrs_linked_not_imported(project)


# --- T9 ---------------------------------------------------------------------------------


def test_t9_claude_md_paths_resolve(tmp_path):
    assert_paths_resolve(generate(REPO, tmp_path / "p"))


def test_t9_negative_control(tmp_path):
    tpl = scratch_template(tmp_path)
    (tpl / "template/.claude/bqrs.md").unlink()
    project = generate(tpl, tmp_path / "p")
    with pytest.raises(AssertionError):
        assert_paths_resolve(project)


# --- T10: SpecKit init does not overwrite template files ------------------------------------


@pytest.mark.skipif(shutil.which("specify") is None, reason="specify CLI is not on PATH")
def test_t10_speckit_init_does_not_overwrite_template_files(tmp_path):
    project = generate(REPO, tmp_path / "p")
    git(project, "init", "-q", "-b", "main")
    before = tree_checksums(project)

    run(
        ["specify", "init", "--here", "--force", "--non-interactive", "--ignore-agent-tools",
         "--integration", "claude"],
        cwd=project,
    )

    after = tree_checksums(project)
    # control: SpecKit must have written its own files, or the comparison proves nothing
    assert (project / ".specify").is_dir(), "specify init did not run"
    changed = sorted(p for p in before if after.get(p) != before[p])
    assert not changed, f"specify init changed template files: {changed}"


# --- scripts/new-project.sh (plan 0002, tests N1 to N11) -----------------------------------------

SCRIPT = REPO / "scripts" / "new-project.sh"
needs_uv = pytest.mark.skipif(
    shutil.which("uv") is None or shutil.which("uvx") is None, reason="uv is not on PATH"
)
PASS_THROUGH = ["--", "--defaults", "--data", "one_line_description=A demo"]
SECRET_LINES = [".env", ".env.*", ".claude/settings.local.json", "journal/private/*", "!journal/private/.gitkeep"]


def npt_repo(tmp_path: Path, branch="main", commits=2):
    """A local template repo for NPT_REPO_URL. Returns (path, [sha of each commit, oldest first])."""
    repo = scratch_template(tmp_path, "npt_repo")
    git(repo, "init", "-q", "-b", branch)
    shas = []
    for n in range(commits):
        if n:
            note = repo / "template/.claude/docs/known_gaps.md"
            note.write_text(note.read_text() + f"\nrevision {n}\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", f"commit {n}")
        shas.append(git(repo, "rev-parse", "HEAD").stdout.strip())
    return repo, shas


def script(args, cwd: Path, repo: Path, check=False, extra_env=None):
    env = {**os.environ, "NPT_REPO_URL": str(repo), **(extra_env or {})}
    result = subprocess.run(
        ["bash", str(SCRIPT), *args], cwd=cwd, env=env, capture_output=True, text=True
    )
    if check and result.returncode != 0:
        raise RuntimeError(f"script exited {result.returncode}\n{result.stdout}\n{result.stderr}")
    return result


def answers(project: Path) -> dict:
    return yaml.safe_load((project / ".copier-answers.yml").read_text())


def uv_init(directory: Path):
    run(["uv", "init", "--no-workspace", "."], cwd=directory)


# --- N1: a new project ----------------------------------------------------------------------


@needs_uv
def test_n1_new_project(tmp_path):
    repo, shas = npt_repo(tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    script(["myproj", shas[0], *PASS_THROUGH], work, repo, check=True)
    project = work / "myproj"
    assert_layout(project)
    assert (project / "pyproject.toml").is_file()
    assert (project / "README.md").read_text().startswith("# myproj")
    gitignore_text = (project / ".gitignore").read_text()
    assert all(line in gitignore_text.splitlines() for line in SECRET_LINES)
    # the template .gitignore was written, so the script appended nothing
    assert "added by npt-copier" not in gitignore_text
    assert "# Secrets and local Claude Code settings\n" in gitignore_text
    assert answers(project)["_commit"] == shas[0][:7]


@needs_uv
def test_n1_negative_control_old_order_loses_readme_and_gitignore(tmp_path):
    repo, _ = npt_repo(tmp_path)
    project = tmp_path / "old_order"
    project.mkdir()
    uv_init(project)  # the order the README used to document
    generate(repo, project)
    assert (project / "README.md").read_text() == ""
    assert ".env" not in (project / ".gitignore").read_text().splitlines()


# --- N2: a bare directory with content ------------------------------------------------------


@needs_uv
def test_n2_existing_directory_with_content(tmp_path):
    repo, shas = npt_repo(tmp_path)
    work = tmp_path / "work"
    project = work / "bare"
    project.mkdir(parents=True)
    (project / "notes.txt").write_text("my notes\n")
    (project / ".gitignore").write_text("mine.log\n")
    (project / "README.md").write_text("")
    script(["bare", shas[1], *PASS_THROUGH], work, repo, check=True)
    assert (project / "notes.txt").read_text() == "my notes\n"
    assert (project / "README.md").read_text().startswith("# bare")
    lines = (project / ".gitignore").read_text().splitlines()
    assert lines[0] == "mine.log"
    assert all(line in lines for line in SECRET_LINES)
    assert (project / "pyproject.toml").is_file()


@needs_uv
def test_n2_negative_control_readme_with_content_is_kept(tmp_path):
    repo, shas = npt_repo(tmp_path)
    work = tmp_path / "work"
    project = work / "bare"
    project.mkdir(parents=True)
    (project / "README.md").write_text("# mine\n\nreal content\n")
    script(["bare", shas[1], *PASS_THROUGH], work, repo, check=True)
    assert (project / "README.md").read_text() == "# mine\n\nreal content\n"


@needs_uv
def test_n2_gitignore_without_trailing_newline_is_appended_safely(tmp_path):
    repo, shas = npt_repo(tmp_path)
    work = tmp_path / "work"
    project = work / "bare"
    project.mkdir(parents=True)
    (project / ".gitignore").write_text("mine.log")  # no newline at the end
    script(["bare", shas[1], *PASS_THROUGH], work, repo, check=True)
    lines = (project / ".gitignore").read_text().splitlines()
    assert lines[0] == "mine.log"
    assert all(line in lines for line in SECRET_LINES)


# --- N3: another README file with content ---------------------------------------------------


@needs_uv
def test_n3_lowercase_readme_with_content_is_kept_and_warned(tmp_path):
    repo, shas = npt_repo(tmp_path)
    work = tmp_path / "work"
    project = work / "legacy"
    project.mkdir(parents=True)
    (project / "readme.md").write_text("# legacy\n")
    result = script(["legacy", shas[1], *PASS_THROUGH], work, repo, check=True)
    assert (project / "readme.md").read_text() == "# legacy\n"
    assert (project / "README.md").is_file()
    assert "readme.md exists and is kept" in result.stderr


# --- N4: the default is the latest commit on main --------------------------------------------


@needs_uv
def test_n4_default_sha_is_tip_of_main(tmp_path):
    repo, shas = npt_repo(tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    result = script(["latest", *PASS_THROUGH], work, repo, check=True)
    assert answers(work / "latest")["_commit"] == shas[1][:7]
    assert shas[1] in result.stdout, "the full SHA must be printed"


@needs_uv
def test_n4_negative_control_explicit_older_sha_is_used(tmp_path):
    repo, shas = npt_repo(tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    script(["older", shas[0], *PASS_THROUGH], work, repo, check=True)
    assert answers(work / "older")["_commit"] == shas[0][:7]


# --- N5: bad arguments change nothing -------------------------------------------------------


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["../x"],
        ["a b"],
        ["-x"],
        ["a" * 81],
        ["ok", "zzzzzzz"],
        ["ok", "abc"],
        ["ok", "ABCDEF1"],
        ["ok", "abcdef1", "stray"],
        ["afile"],
    ],
    ids=lambda a: " ".join(a)[:20] or "no-args",
)
def test_n5_bad_arguments_exit_2_and_create_nothing(tmp_path, args):
    work = tmp_path / "work"
    work.mkdir()
    (work / "afile").write_text("i am a file\n")
    before = sorted(p.name for p in tmp_path.rglob("*"))
    result = script(args, work, repo=tmp_path / "no_such_repo")
    assert result.returncode == 2, result.stderr
    assert sorted(p.name for p in tmp_path.rglob("*")) == before


# --- N6: an existing pyproject.toml ---------------------------------------------------------


@needs_uv
def test_n6_existing_pyproject_skips_uv_init(tmp_path):
    repo, shas = npt_repo(tmp_path)
    work = tmp_path / "work"
    project = work / "haspy"
    project.mkdir(parents=True)
    pyproject = '[project]\nname = "haspy"\nversion = "0"\n'
    (project / "pyproject.toml").write_text(pyproject)
    result = script(["haspy", shas[1], *PASS_THROUGH], work, repo, check=True)
    assert (project / "pyproject.toml").read_text() == pyproject
    assert "skipped uv init" in result.stdout


@needs_uv
def test_n6_negative_control_plain_uv_init_fails_on_existing_pyproject(tmp_path):
    project = tmp_path / "haspy"
    project.mkdir()
    (project / "pyproject.toml").write_text('[project]\nname = "x"\nversion = "0"\n')
    assert run(["uv", "init", "--no-workspace", "."], cwd=project, check=False).returncode != 0


# --- N7: no main branch ---------------------------------------------------------------------


def test_n7_missing_main_branch_stops_before_creating_anything(tmp_path):
    repo, _ = npt_repo(tmp_path, branch="trunk")
    work = tmp_path / "work"
    work.mkdir()
    result = script(["proj"], work, repo)
    assert result.returncode != 0
    assert "no refs/heads/main" in result.stderr
    assert list(work.iterdir()) == []


# --- N8: a well-formed SHA that does not exist ----------------------------------------------


@needs_uv
def test_n8_unknown_sha_removes_the_directory_it_created(tmp_path):
    repo, _ = npt_repo(tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    result = script(["proj", "deadbeefdeadbeef", *PASS_THROUGH], work, repo)
    assert result.returncode != 0
    assert not (work / "proj").exists()


@needs_uv
def test_n8_negative_control_existing_directory_is_left_alone(tmp_path):
    repo, _ = npt_repo(tmp_path)
    work = tmp_path / "work"
    (work / "proj").mkdir(parents=True)
    (work / "proj" / "keep.txt").write_text("keep\n")
    result = script(["proj", "deadbeefdeadbeef", *PASS_THROUGH], work, repo)
    assert result.returncode != 0
    assert (work / "proj" / "keep.txt").read_text() == "keep\n"


# --- N9: the empty-README step, called directly ---------------------------------------------

EMPTY_README_CASES = {
    # name: (files {name: bytes or "dir" or "link"}, expected remaining names)
    "zero bytes": ({"README.md": b""}, set()),
    "whitespace only": ({"README.md": b"\n  \t\n"}, set()),
    "lowercase empty": ({"readme.md": b""}, set()),
    "mixed case empty": ({"Readme.md": b""}, set()),
    "empty lowercase beside content": (
        {"readme.md": b"", "README.md": b"keep\n"},
        {"README.md"},
    ),
    "content": ({"README.md": b"# mine\n"}, {"README.md"}),
    "one character": ({"README.md": b"x"}, {"README.md"}),
    "comment only": ({"README.md": b"<!-- todo -->\n"}, {"README.md"}),
    "binary": ({"README.md": b"\x00\x01\x02"}, {"README.md"}),
    "byte-order mark only": ({"README.md": b"\xef\xbb\xbf"}, {"README.md"}),
    "symlink": ({"README.md": "link"}, {"README.md"}),
    "directory": ({"README.md": "dir"}, {"README.md"}),
    "no file": ({}, set()),
}


def run_remove_empty_readmes(script_path: Path, directory: Path):
    return subprocess.run(
        ["bash", "-c", 'source "$1" && remove_empty_readmes', "bash", str(script_path)],
        cwd=directory,
        capture_output=True,
        text=True,
    )


def build_readme_case(directory: Path, files: dict):
    for name, content in files.items():
        if content == "dir":
            (directory / name).mkdir()
        elif content == "link":
            (directory.parent / "elsewhere_empty").write_bytes(b"")
            (directory / name).symlink_to(directory.parent / "elsewhere_empty")
        else:
            (directory / name).write_bytes(content)


def assert_empty_readme_cases(script_path: Path, tmp_path: Path):
    for label, (files, expected) in EMPTY_README_CASES.items():
        directory = tmp_path / label.replace(" ", "_")
        directory.mkdir()
        build_readme_case(directory, files)
        result = run_remove_empty_readmes(script_path, directory)
        assert result.returncode == 0, (label, result.stderr)
        assert {p.name for p in directory.iterdir()} == expected, label


def test_n9_empty_readme_cases(tmp_path):
    assert_empty_readme_cases(SCRIPT, tmp_path)


@pytest.mark.skipif(os.geteuid() == 0, reason="root can read a mode 000 file")
def test_n9_unreadable_file_is_kept(tmp_path):
    (tmp_path / "README.md").write_bytes(b"")
    (tmp_path / "README.md").chmod(0)
    try:
        assert run_remove_empty_readmes(SCRIPT, tmp_path).returncode == 0
        assert (tmp_path / "README.md").exists()
    finally:
        (tmp_path / "README.md").chmod(0o644)


def test_n9_negative_control_broken_condition_loses_content(tmp_path):
    text = SCRIPT.read_text()
    condition = "! LC_ALL=C grep -q '[^[:space:]]' \"$f\""
    assert text.count(condition) == 1, "the control must find the condition it breaks"
    broken = tmp_path / "broken.sh"
    broken.write_text(text.replace(condition, "true"))
    cases = tmp_path / "cases"
    cases.mkdir()
    with pytest.raises(AssertionError) as failure:
        assert_empty_readme_cases(broken, cases)
    # it must fail on a file with content, not for some other reason
    assert any(
        label in str(failure.value)
        for label in ("content", "one character", "comment only", "binary", "byte-order mark only")
    ), failure.value


# --- N10: shellcheck and the grep gate ------------------------------------------------------

DANGEROUS = re.compile(r"\beval\b|\bcurl\b|\bwget\b|\bsh\s+-c\b")


def assert_no_dangerous_calls(text: str):
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    assert not DANGEROUS.search(code), DANGEROUS.search(code).group(0)


def test_n10_grep_gate_passes_on_the_script():
    assert_no_dangerous_calls(SCRIPT.read_text())


def test_n10_negative_control(tmp_path):
    with pytest.raises(AssertionError):
        assert_no_dangerous_calls(SCRIPT.read_text() + '\neval "$1"\n')


def test_n10_scrub_gate_covers_scripts():
    assert_scrubbed(REPO / "scripts")


@pytest.mark.skipif(shutil.which("uvx") is None, reason="uvx is not on PATH")
def test_n10_shellcheck_passes():
    result = run(
        ["uvx", "--from", "shellcheck-py==0.10.0.1", "shellcheck", SCRIPT], check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr


# --- N11: the README names the real command and files ---------------------------------------


def test_n11_readme_names_the_script_and_the_command():
    readme = (REPO / "README.md").read_text()
    assert "scripts/new-project.sh" in readme
    assert "npt-copier" in readme
    assert "npt-new" not in readme
    assert SCRIPT.is_file() and os.access(SCRIPT, os.X_OK)


# --- plan 0004: BQRS plan numbering files, tests P1 to P3 ------------------------------------------

SETTINGS_PATH = ".claude/docs/bqrs_plan_settings.md"
NUMBERING_PATH = ".claude/bqrs_plan_numbering.md"
SETTINGS_SECTIONS = [
    "When these settings apply",
    "Location",
    "Numbering",
    "Digits",
    "File name",
]


def assert_bqrs_plan_files(project: Path):
    for rel in (SETTINGS_PATH, NUMBERING_PATH):
        assert (project / rel).is_file(), f"missing {rel}"
    settings = (project / SETTINGS_PATH).read_text()
    headings = re.findall(r"^## (.+)$", settings, re.M)
    assert headings == SETTINGS_SECTIONS, headings
    assert "BQRS plans live in `journal/`." in settings
    digits = settings.split("## Digits", 1)[1].split("## ", 1)[0]
    assert re.search(r"^3\. ", digits, re.M), "the default width is 3"
    bqrs = (project / ".claude/bqrs.md").read_text()
    assert SETTINGS_PATH in bqrs and NUMBERING_PATH in bqrs, "bqrs.md must name both files"
    assert len(bqrs.splitlines()) <= 120, f"bqrs.md has {len(bqrs.splitlines())} lines"
    claude = (project / "CLAUDE.md").read_text()
    assert SETTINGS_PATH in claude, "CLAUDE.md must link the settings file"
    assert_paths_resolve(project)


# P1: the files exist, with their sections and defaults --------------------------------------


def test_p1_bqrs_plan_files(tmp_path):
    assert_bqrs_plan_files(generate(REPO, tmp_path / "p"))


@pytest.mark.parametrize("missing", [SETTINGS_PATH, NUMBERING_PATH])
def test_p1_negative_control_a_missing_file_is_caught(tmp_path, missing):
    tpl = scratch_template(tmp_path)
    (tpl / "template" / missing).unlink()
    project = generate(tpl, tmp_path / "p")
    with pytest.raises(AssertionError):
        assert_bqrs_plan_files(project)


# P2: a repo's edit to the settings file survives copier update ------------------------------

TEMPLATE_ADDITION = "\n## Added by the template later\n\nThis text must not reach a repo that owns the file.\n"


def run_p2(tmp_path: Path, drop_skip_entry=False):
    tpl = scratch_template(tmp_path, "gittpl")
    if drop_skip_entry:
        config = tpl / "copier.yml"
        text = config.read_text()
        line = f"  - {SETTINGS_PATH}\n"
        assert line in text, "the control must find the entry it removes"
        config.write_text(text.replace(line, ""))
    git(tpl, "init", "-q", "-b", "main")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.0")
    git(tpl, "tag", "v0.1.0")

    project = tmp_path / "p"
    generate(tpl, project, vcs_ref="v0.1.0")
    git(project, "init", "-q", "-b", "main")
    settings = project / SETTINGS_PATH
    settings.write_text(settings.read_text().replace("\n3. Write", "\n4. Write"))
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "repo sets four digits")

    in_template = tpl / "template" / SETTINGS_PATH
    in_template.write_text(in_template.read_text() + TEMPLATE_ADDITION)
    git(tpl, "commit", "-q", "-am", "v0.1.1")
    git(tpl, "tag", "v0.1.1")
    _update(project, "v0.1.1")

    text = settings.read_text()
    markers = [
        str(f.relative_to(project))
        for f in project.rglob("*")
        if f.is_file() and ".git" not in f.relative_to(project).parts
        and "<<<<<<<" in f.read_text(errors="replace")
    ]
    return text, markers


def assert_p2(text: str, markers: list):
    digits = text.split("## Digits", 1)[1].split("## ", 1)[0]
    assert re.search(r"^4\. ", digits, re.M), "the repo's edit was lost"
    assert not markers, f"conflict markers in {markers}"
    assert "Added by the template later" not in text, "the template changed a project-owned file"


def test_p2_edit_survives_update(tmp_path):
    assert_p2(*run_p2(tmp_path))


def test_p2_negative_control_without_the_skip_entry_the_check_fails(tmp_path):
    text, markers = run_p2(tmp_path, drop_skip_entry=True)
    with pytest.raises(AssertionError):
        assert_p2(text, markers)


# P3: an older project gains the settings file on update -------------------------------------


def run_p3(tmp_path: Path, add_in_new_version=True):
    tpl = scratch_template(tmp_path, "gittpl")
    # an older template: no BQRS plan files, no skip entry
    for rel in (SETTINGS_PATH, NUMBERING_PATH):
        (tpl / "template" / rel).unlink()
    config = tpl / "copier.yml"
    config.write_text(config.read_text().replace(f"  - {SETTINGS_PATH}\n", ""))
    git(tpl, "init", "-q", "-b", "main")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.0")
    git(tpl, "tag", "v0.1.0")

    project = _generated_repo(tpl, tmp_path / "p")
    assert not (project / SETTINGS_PATH).exists()
    claude_before = (project / "CLAUDE.md").read_bytes()

    if add_in_new_version:
        for rel in (SETTINGS_PATH, NUMBERING_PATH):
            shutil.copy(REPO / "template" / rel, tpl / "template" / rel)
        config.write_text(config.read_text().replace(
            "  - .claude/docs/known_gaps.md\n", f"  - .claude/docs/known_gaps.md\n  - {SETTINGS_PATH}\n"))
    else:
        (tpl / "template/.claude/docs/known_gaps.md").write_text("changed so the commit is not empty\n")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.1")
    git(tpl, "tag", "v0.1.1")
    _update(project, "v0.1.1")
    return project, claude_before


def assert_p3(project: Path, claude_before: bytes):
    for rel in (SETTINGS_PATH, NUMBERING_PATH):
        assert (project / rel).is_file(), f"the update did not add {rel}"
    assert (project / SETTINGS_PATH).read_text() == (REPO / "template" / SETTINGS_PATH).read_text()
    assert (project / "CLAUDE.md").read_bytes() == claude_before


def test_p3_older_project_gains_the_files(tmp_path):
    assert_p3(*run_p3(tmp_path))


def test_p3_negative_control_a_template_without_the_files_adds_nothing(tmp_path):
    project, claude_before = run_p3(tmp_path, add_in_new_version=False)
    with pytest.raises(AssertionError):
        assert_p3(project, claude_before)


# --- plan 0005: uv init only for Python answers, tests U1 to U4 -------------------------------

PYTHON_FILES = ["pyproject.toml", ".python-version", "src"]
RUNS_UV_INIT = {
    "python": True,
    "python+typescript": True,
    "typescript": False,
    "other": False,
    "bash": False,
    "ansible": False,
}


def assert_uv_init_result(project: Path, ran: bool):
    for name in PYTHON_FILES:
        assert (project / name).exists() == ran, f"{name}: expected exists={ran}"
    assert (project / ".git").is_dir(), "no git repository"


def run_for_language(tmp_path: Path, language: str) -> Path:
    repo, shas = npt_repo(tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    args = ["proj", shas[1], "--", "--defaults", "--data", "one_line_description=A demo",
            "--data", f"language={language}"]
    script(args, work, repo, check=True)
    return work / "proj"


@needs_uv
@pytest.mark.parametrize("language", sorted(RUNS_UV_INIT))
def test_u1_uv_init_runs_only_for_python_answers(tmp_path, language):
    assert_uv_init_result(run_for_language(tmp_path, language), RUNS_UV_INIT[language])


@needs_uv
def test_u1_negative_control_uv_init_on_a_non_python_project_is_caught(tmp_path):
    project = run_for_language(tmp_path, "other")
    uv_init(project)
    with pytest.raises(AssertionError):
        assert_uv_init_result(project, False)


def language_choices(copier_yml: Path) -> set:
    return set(yaml.safe_load(copier_yml.read_text())["language"]["choices"])


def test_u2_every_language_choice_is_classified():
    assert language_choices(REPO / "copier.yml") == set(RUNS_UV_INIT)


def test_u2_negative_control_an_unclassified_choice_is_caught(tmp_path):
    scratch = tmp_path / "copier.yml"
    scratch.write_text((REPO / "copier.yml").read_text().replace("ansible]", "ansible, rust]"))
    assert language_choices(scratch) != set(RUNS_UV_INIT)


def run_answered_language(directory: Path):
    return subprocess.run(
        ["bash", "-c", 'source "$1" && answered_language', "bash", str(SCRIPT)],
        cwd=directory, capture_output=True, text=True,
    )


@pytest.mark.parametrize("content", [None, "_commit: abc1234\nproject_name: x\n"])
def test_u3_missing_answer_prints_nothing_and_exits_0(tmp_path, content):
    if content is not None:
        (tmp_path / ".copier-answers.yml").write_text(content)
    result = run_answered_language(tmp_path)
    assert (result.returncode, result.stdout) == (0, "")


def test_u3_negative_control_the_function_reads_the_answer(tmp_path):
    (tmp_path / ".copier-answers.yml").write_text("language: other\n")
    assert run_answered_language(tmp_path).stdout == "other\n"


@needs_uv
def test_u4_inside_an_existing_work_tree_no_second_repository_is_made(tmp_path):
    outer = tmp_path / "outer"
    outer.mkdir()
    git(outer, "init", "-q", "-b", "main")
    repo, shas = npt_repo(tmp_path)
    args = ["proj", shas[1], "--", "--defaults", "--data", "one_line_description=A demo",
            "--data", "language=other"]
    script(args, outer, repo, check=True)
    assert not (outer / "proj" / ".git").exists()
    assert not (outer / "proj" / "pyproject.toml").exists()


# --- plan 0006: the tests ignore the developer's git config, test G1 --------------------------

HOSTILE_GIT_CONFIG = "[tag]\n\tgpgsign = true\n[commit]\n\tgpgsign = true\n"


def effective_git_config(cwd: Path, env=None):
    """The git settings a subprocess sees, outside any repository."""
    return subprocess.run(
        ["git", "config", "--list", "--show-origin"],
        cwd=cwd, env=env, capture_output=True, text=True,
    )


def test_g1_subprocesses_see_no_global_or_system_git_config(tmp_path):
    result = effective_git_config(tmp_path)
    assert (result.returncode, result.stdout) == (0, "")


def test_g1_negative_control_a_global_config_is_seen_when_isolation_is_off(tmp_path):
    hostile = tmp_path / "hostile.gitconfig"
    hostile.write_text(HOSTILE_GIT_CONFIG)
    env = {**os.environ, "GIT_CONFIG_GLOBAL": str(hostile)}
    assert "tag.gpgsign=true" in effective_git_config(tmp_path, env).stdout


# --- plan 0007: bash and ansible answers, tests L1 to L3 ---------------------------------------

LANGUAGE_COMMANDS = {
    "bash": ["bash -n <file>", "shellcheck <file>"],
    "ansible": ["ansible-playbook --syntax-check <playbook>", "ansible-lint"],
}
ANSIBLE_IGNORED = ["site.retry", ".vault_pass.txt", "collections/ansible_collections/a/b/x.yml", ".ansible/x",
                   "inventory/hosts.yml", "reports/run.json"]
ANSIBLE_TRACKED = ["collections/requirements.yml", "group_vars/all/vault.yml", "site.yml",
                   "inventory/hosts.yml.example", "roles/web/files/reports/x.txt"]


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


# --- plan 0008: optional BQRS plan files, tests O1 to O4 --------------------------------------------

BQRS_REFERENCES = re.compile(r"bqrs|plan_settings|plan_numbering", re.IGNORECASE)


def assert_bqrs_free_project(project: Path):
    assert_layout(project, use_bqrs_plans=False)
    assert_paths_resolve(project)
    for name in ["CLAUDE.md", "README.md"]:
        hits = BQRS_REFERENCES.findall((project / name).read_text())
        assert not hits, f"{name} names BQRS plan files: {hits}"
    assert yaml.safe_load((project / ".copier-answers.yml").read_text())["use_bqrs_plans"] is False


def remove_use_bqrs_plans_tags(rel: str, text: str) -> str:
    """The template text as it was before the use_bqrs_plans question: tags gone, content kept."""
    if rel.endswith("README.md.jinja"):
        return text.replace("{% if use_bqrs_plans %}", "").replace("{% endif %}", "")
    text = text.replace("{% if use_bqrs_plans -%}\n", "")
    return text.replace("{% endif -%}\n- **`.claude/docs/environment.md`**", "- **`.claude/docs/environment.md`**")


def test_o1_without_bqrs_plans_the_files_and_the_references_are_gone(tmp_path):
    assert_bqrs_free_project(generate(REPO, tmp_path / "p", use_bqrs_plans="false"))


def test_o1_negative_control_unwrapped_references_are_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    for rel in ["template/CLAUDE.md.jinja", "template/README.md.jinja"]:
        path = tpl / rel
        path.write_text(remove_use_bqrs_plans_tags(rel, path.read_text()))
    project = generate(tpl, tmp_path / "p", use_bqrs_plans="false")
    with pytest.raises(AssertionError):
        assert_bqrs_free_project(project)


@pytest.mark.parametrize("name", BQRS_PLAN_FILES)
def test_o1_negative_control_a_file_missing_from_exclude_is_caught(tmp_path, name):
    tpl = scratch_template(tmp_path)
    yml = tpl / "copier.yml"
    yml.write_text("\n".join(l for l in yml.read_text().splitlines() if name not in l) + "\n")
    project = generate(tpl, tmp_path / "p", use_bqrs_plans="false")
    with pytest.raises(AssertionError):
        assert_bqrs_free_project(project)


def test_o2_default_and_explicit_true_give_the_bqrs_plan_files(tmp_path):
    for label, overrides in {"default": {}, "true": {"use_bqrs_plans": "true"}}.items():
        project = generate(REPO, tmp_path / label, **overrides)
        assert_layout(project)
        assert yaml.safe_load((project / ".copier-answers.yml").read_text())["use_bqrs_plans"] is True


def template_before_the_question(tmp_path: Path) -> Path:
    """A git template with no use_bqrs_plans question, tagged v0.1.0. v0.1.1 is the current template."""
    tpl = scratch_template(tmp_path, "gittpl")
    current = {rel: (tpl / rel).read_text() for rel in ["copier.yml", "template/CLAUDE.md.jinja", "template/README.md.jinja"]}
    yml = current["copier.yml"]
    yml = re.sub(r"_exclude:.*?\n\n(?=_message_after_copy)", "", yml, flags=re.S)
    yml = re.sub(r"\nuse_bqrs_plans:.*\Z", "\n", yml, flags=re.S)
    old = {"copier.yml": yml}
    for rel in ["template/CLAUDE.md.jinja", "template/README.md.jinja"]:
        old[rel] = remove_use_bqrs_plans_tags(rel, current[rel])
    for rel, text in old.items():
        (tpl / rel).write_text(text)
    git(tpl, "init", "-q", "-b", "main")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.0")
    git(tpl, "tag", "v0.1.0")
    for rel, text in current.items():
        (tpl / rel).write_text(text)
    return tpl


def tag_v011(tpl: Path, also_change_bqrs=False):
    if also_change_bqrs:
        bqrs = tpl / "template/.claude/bqrs.md"
        bqrs.write_text(bqrs.read_text() + "\nA later template change.\n")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.1")
    git(tpl, "tag", "v0.1.1")


def porcelain(project: Path) -> list:
    return git(project, "status", "--porcelain").stdout.splitlines()


def test_o3_an_older_project_updates_with_only_its_answers_file_changed(tmp_path):
    tpl = template_before_the_question(tmp_path)
    tag_v011(tpl)
    project = _generated_repo(tpl, tmp_path / "proj")
    _update(project, "v0.1.1")
    assert porcelain(project) == [" M .copier-answers.yml"]
    assert "use_bqrs_plans: true" in (project / ".copier-answers.yml").read_text()


def test_o3_negative_control_a_template_change_shows_in_the_status(tmp_path):
    tpl = template_before_the_question(tmp_path)
    tag_v011(tpl, also_change_bqrs=True)
    project = _generated_repo(tpl, tmp_path / "proj")
    _update(project, "v0.1.1")
    assert porcelain(project) != [" M .copier-answers.yml"]


def update_with(project: Path, ref: str, **data):
    args = [sys.executable, "-m", "copier", "update", "--defaults", "--quiet", "--vcs-ref", ref]
    for key, value in data.items():
        args += ["--data", f"{key}={value}"]
    run(args, cwd=project)


def test_o4_changing_the_answer_at_update_adds_or_deletes_the_files(tmp_path):
    tpl = template_before_the_question(tmp_path)
    tag_v011(tpl)
    (tpl / "template/.claude/docs/known_gaps.md").write_text("changed so the commit is not empty\n")
    git(tpl, "commit", "-q", "-am", "v0.1.2")
    git(tpl, "tag", "v0.1.2")
    # true -> false, answer not yet recorded (a project from before the question): the files go.
    old = _generated_repo(tpl, tmp_path / "old")
    claude_before = (old / "CLAUDE.md").read_bytes()
    update_with(old, "v0.1.1", use_bqrs_plans="false")
    assert_layout(old, use_bqrs_plans=False)
    assert (old / "CLAUDE.md").read_bytes() == claude_before
    # true -> false, answer recorded: the files go, and so does an edit to the settings file.
    recorded = generate(tpl, tmp_path / "recorded", vcs_ref="v0.1.1")
    git(recorded, "init", "-q", "-b", "main")
    settings = recorded / SETTINGS_PATH
    settings.write_text(settings.read_text() + "\nProject setting.\n")
    git(recorded, "add", "-A")
    git(recorded, "commit", "-q", "-m", "project")
    update_with(recorded, "v0.1.2", use_bqrs_plans="false")
    assert_layout(recorded, use_bqrs_plans=False)
    # false -> true: the files appear, CLAUDE.md still does not name them.
    plain = generate(tpl, tmp_path / "plain", vcs_ref="v0.1.1", use_bqrs_plans="false")
    git(plain, "init", "-q", "-b", "main")
    git(plain, "add", "-A")
    git(plain, "commit", "-q", "-m", "project")
    update_with(plain, "v0.1.1", use_bqrs_plans="true")
    assert_layout(plain)
    assert "bqrs" not in (plain / "CLAUDE.md").read_text()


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


# --- plan 0010: the conventions rule names no placeholder, tests C1 and C2 ---------------------

PLACEHOLDER = re.compile(r"\{[A-Za-z_]+\}")
CONVENTIONS_PATH = ".claude/conventions.md"


def placeholder_hits(project: Path) -> list:
    return [
        f"{p.relative_to(project)}: {m}"
        for p in project.rglob("*")
        if p.is_file() and ".git" not in p.relative_to(project).parts
        for m in PLACEHOLDER.findall(p.read_text(errors="replace"))
    ]


@pytest.mark.parametrize("source_dir", ["src", ".", "./"])
def test_c1_no_generated_file_holds_a_single_brace_placeholder(tmp_path, source_dir):
    assert placeholder_hits(generate(REPO, tmp_path / "p", source_dir=source_dir)) == []


def test_c1_negative_control_the_old_rule_text_is_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    rule = tpl / "template" / CONVENTIONS_PATH
    rule.write_text(rule.read_text().replace("under the source directory,", "under `{source_dir}`,"))
    assert placeholder_hits(generate(tpl, tmp_path / "p")) != []


def conventions_update(tmp_path: Path, project_edit=None):
    """A project made from the conventions text before plan 0010, updated to the current template."""
    tpl = scratch_template(tmp_path, "gittpl")
    current = (tpl / "template" / CONVENTIONS_PATH).read_bytes()
    shutil.copy(FIXTURES / "conventions_before_0010.md", tpl / "template" / CONVENTIONS_PATH)
    git(tpl, "init", "-q", "-b", "main")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.0")
    git(tpl, "tag", "v0.1.0")
    (tpl / "template" / CONVENTIONS_PATH).write_bytes(current)
    git(tpl, "commit", "-q", "-am", "v0.1.1")
    git(tpl, "tag", "v0.1.1")
    project = _generated_repo(tpl, tmp_path / "proj")
    if project_edit:
        path = project / CONVENTIONS_PATH
        path.write_text(project_edit(path.read_text()))
        git(project, "commit", "-q", "-am", "project edit")
    _update(project, "v0.1.1")
    return project


def assert_clean_conventions_update(project: Path):
    assert (project / CONVENTIONS_PATH).read_bytes() == (REPO / "template" / CONVENTIONS_PATH).read_bytes()
    assert "<<<<<<<" not in (project / CONVENTIONS_PATH).read_text()


def test_c2_an_unedited_project_updates_to_the_new_rule(tmp_path):
    assert_clean_conventions_update(conventions_update(tmp_path))


def test_c2_negative_control_an_edit_of_the_rule_leaves_conflict_markers(tmp_path):
    edit = lambda text: text.replace("update the map in that same task,", "ALWAYS update the map in that same task,")
    project = conventions_update(tmp_path, project_edit=edit)
    with pytest.raises(AssertionError):
        assert_clean_conventions_update(project)


# --- plan 0011: the closing message follows the answers, tests M1 to M3 ------------------------

SPECKIT_COMMAND = "specify init --here --force --integration claude"
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def closing_message(template: Path, dst: Path, **overrides) -> str:
    """The text Copier prints after a copy. `generate` passes --quiet, which hides it."""
    dst.mkdir(parents=True, exist_ok=True)
    result = copier("copy", "--defaults", "--overwrite", *data_args(**overrides), template, dst)
    return ANSI.sub("", result.stdout + result.stderr).split("Next steps", 1)[1]


def test_m1_the_speckit_line_follows_the_answer(tmp_path):
    assert SPECKIT_COMMAND not in closing_message(REPO, tmp_path / "a")
    assert SPECKIT_COMMAND not in closing_message(REPO, tmp_path / "b", use_speckit="false")
    assert SPECKIT_COMMAND in closing_message(REPO, tmp_path / "c", use_speckit="true")


def test_m1_negative_control_an_unconditional_line_is_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    yml = tpl / "copier.yml"
    yml.write_text(yml.read_text().replace("{%- if use_speckit %}\n", "").replace("  {%- endif %}\n", ""))
    assert SPECKIT_COMMAND in closing_message(tpl, tmp_path / "p")


def recorded_use_speckit(project: Path):
    return yaml.safe_load((project / ".copier-answers.yml").read_text()).get("use_speckit")


def test_m1_the_question_exists_and_defaults_to_false(tmp_path):
    assert recorded_use_speckit(generate(REPO, tmp_path / "p")) is False


def test_m1_negative_control_a_message_with_no_question_is_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    yml = tpl / "copier.yml"
    yml.write_text(re.sub(r"\nuse_speckit:.*\Z", "\n", yml.read_text(), flags=re.S))
    project = generate(tpl, tmp_path / "p")
    assert recorded_use_speckit(project) is not False


@pytest.mark.parametrize("use_speckit", ["false", "true"])
def test_m2_the_message_makes_no_claim_that_the_script_contradicts(tmp_path, use_speckit):
    message = closing_message(REPO, tmp_path / "p", use_speckit=use_speckit)
    assert "nothing was run" not in message
    assert "if this is a new directory" not in message
    for line in ["only if this directory is not yet a git repository", ".claude/docs/environment.md", "Fill out README.md and CLAUDE.md"]:
        assert line in message


def test_m2_negative_control_the_old_message_is_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    yml = tpl / "copier.yml"
    yml.write_text(yml.read_text().replace("Next steps:", "Next steps (nothing was run for you):"))
    assert "nothing was run" in closing_message(tpl, tmp_path / "p")


def speckit_update(tmp_path: Path, also_change_bqrs=False) -> tuple:
    """A project made before the use_speckit question, updated to the current template."""
    tpl = scratch_template(tmp_path, "gittpl")
    current = (tpl / "copier.yml").read_text()
    old = re.sub(r"_message_after_copy: \|.*?\n\n", "_message_after_copy: |\n  Next steps\n\n", current, flags=re.S)
    (tpl / "copier.yml").write_text(re.sub(r"\nuse_speckit:.*\Z", "\n", old, flags=re.S))
    git(tpl, "init", "-q", "-b", "main")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.0")
    git(tpl, "tag", "v0.1.0")
    (tpl / "copier.yml").write_text(current)
    if also_change_bqrs:
        bqrs = tpl / "template/.claude/bqrs.md"
        bqrs.write_text(bqrs.read_text() + "\nA later template change.\n")
    git(tpl, "commit", "-q", "-am", "v0.1.1")
    git(tpl, "tag", "v0.1.1")
    project = _generated_repo(tpl, tmp_path / "proj")
    result = run([sys.executable, "-m", "copier", "update", "--defaults", "--vcs-ref", "v0.1.1"], cwd=project)
    printed = ANSI.sub("", result.stdout + result.stderr)
    return project, printed


def test_m3_an_older_project_updates_with_only_its_answers_file_changed(tmp_path):
    project, printed = speckit_update(tmp_path)
    assert "Next steps" not in printed
    assert git(project, "status", "--porcelain").stdout.splitlines() == [" M .copier-answers.yml"]
    assert "use_speckit: false" in (project / ".copier-answers.yml").read_text()


def test_m3_negative_control_a_template_change_shows_in_the_status(tmp_path):
    project, _ = speckit_update(tmp_path, also_change_bqrs=True)
    assert git(project, "status", "--porcelain").stdout.splitlines() != [" M .copier-answers.yml"]


# --- plan 0012: "plan" means "BQRS plan" in the BQRS files, tests R1 to R4 ---------------------

GENERIC_PLAN_PHRASES = [
    "other plan tool",
    "plans come from another tool",
    "writes the plans",
    "writes its plans with another tool",
    "plan or spec",
    "Plan before building",
    "the plan document",
]
VOCABULARY_FILES = [
    "CLAUDE.md",
    "README.md",
    ".claude/conventions.md",
    ".claude/security_privacy.md",
    ".claude/docs/known_gaps.md",
    ".claude/bqrs.md",
    ".claude/bqrs_plan_numbering.md",
    ".claude/docs/bqrs_plan_settings.md",
]


def bare_plan_words(project: Path) -> list:
    """Uses of "plan" that neither follow "BQRS" nor sit in a phrase about plans in general."""
    hits = []
    for rel in VOCABULARY_FILES:
        path = project / rel
        if not path.exists():
            continue
        flat = " ".join(path.read_text().split())
        allowed = [m.span() for p in GENERIC_PLAN_PHRASES for m in re.finditer(re.escape(p), flat, re.IGNORECASE)]
        for m in re.finditer(r"\bplans?\b", flat, re.IGNORECASE):
            if flat[: m.start()].endswith("BQRS "):
                continue
            if any(a <= m.start() and m.end() <= b for a, b in allowed):
                continue
            hits.append(f"{rel}: ...{flat[max(0, m.start() - 30):m.end() + 20]}...")
    return hits


@pytest.mark.parametrize("use_bqrs_plans", ["true", "false"])
def test_r1_plan_means_bqrs_plan_in_the_generated_files(tmp_path, use_bqrs_plans):
    assert bare_plan_words(generate(REPO, tmp_path / "p", use_bqrs_plans=use_bqrs_plans)) == []


def test_r1_negative_control_a_bare_plans_is_caught(tmp_path):
    tpl = scratch_template(tmp_path)
    settings = tpl / "template" / SETTINGS_PATH
    settings.write_text(settings.read_text().replace("BQRS plans live in", "Plans live in"))
    assert bare_plan_words(generate(tpl, tmp_path / "p")) != []


RENAMES = [
    (".claude/plan_numbering.md", ".claude/bqrs_plan_numbering.md"),
    (".claude/docs/plan_settings.md", ".claude/docs/bqrs_plan_settings.md"),
]


def swap_names(tpl: Path, to_old: bool):
    """Move the two renamed files and rewrite the paths that name them."""
    for old, new in RENAMES:
        src, dst = (new, old) if to_old else (old, new)
        (tpl / "template" / src).rename(tpl / "template" / dst)
    for path in [tpl / "copier.yml", *(tpl / "template").rglob("*")]:
        if not path.is_file():
            continue
        text = path.read_text()
        for old, new in RENAMES:
            text = text.replace(new, old) if to_old else text.replace(old, new)
        path.write_text(text)


def renamed_files_update(tmp_path: Path, migrate: bool):
    """A project made with the old file names, updated to the current template."""
    tpl = scratch_template(tmp_path, "gittpl")
    swap_names(tpl, to_old=True)
    git(tpl, "init", "-q", "-b", "main")
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.0")
    git(tpl, "tag", "v0.1.0")
    swap_names(tpl, to_old=False)
    git(tpl, "add", "-A")
    git(tpl, "commit", "-q", "-m", "v0.1.1")
    git(tpl, "tag", "v0.1.1")
    project = _generated_repo(tpl, tmp_path / "proj")
    settings = project / ".claude/docs/plan_settings.md"
    settings.write_text(settings.read_text() + "\nProject setting: four digits.\n")
    git(project, "commit", "-q", "-am", "project settings")
    if migrate:
        git(project, "mv", ".claude/docs/plan_settings.md", ".claude/docs/bqrs_plan_settings.md")
        claude = project / "CLAUDE.md"
        text = claude.read_text()
        for old, new in RENAMES:
            text = text.replace(old, new)
        claude.write_text(text)
        git(project, "commit", "-q", "-am", "Rename the BQRS plan settings file")
    _update(project, "v0.1.1")
    return project


def assert_settings_survive_rename(project: Path):
    settings = project / ".claude/docs/bqrs_plan_settings.md"
    assert "Project setting: four digits." in settings.read_text()
    assert not [p for p in project.rglob("*.md") if "<<<<<<<" in p.read_text()]
    assert_paths_resolve(project)


def test_r2_a_project_that_renames_its_settings_file_first_keeps_its_settings(tmp_path):
    assert_settings_survive_rename(renamed_files_update(tmp_path, migrate=True))


def test_r2_negative_control_without_the_rename_the_settings_are_lost(tmp_path):
    project = renamed_files_update(tmp_path, migrate=False)
    with pytest.raises(AssertionError):
        assert_settings_survive_rename(project)


MIGRATION_COMMAND = "git mv .claude/docs/plan_settings.md .claude/docs/bqrs_plan_settings.md"


def assert_migration_is_documented(readme: str, changelog: str):
    assert MIGRATION_COMMAND in readme, "README does not give the rename command"
    major = [line for line in changelog.splitlines() if line.startswith("- Unreleased — MAJOR")]
    assert major and MIGRATION_COMMAND in major[-1], "the MAJOR CHANGELOG line does not give it"


def test_r3_the_rename_command_is_in_the_readme_and_the_changelog():
    assert_migration_is_documented((REPO / "README.md").read_text(), (REPO / "CHANGELOG.md").read_text())


def test_r3_negative_control_a_missing_command_is_caught():
    with pytest.raises(AssertionError):
        assert_migration_is_documented("no command here", "- a line")


def test_r4_an_update_from_before_the_question_merges_a_changed_bqrs_file_cleanly(tmp_path):
    tpl = template_before_the_question(tmp_path)
    tag_v011(tpl, also_change_bqrs=True)
    project = _generated_repo(tpl, tmp_path / "proj")
    _update(project, "v0.1.1")
    text = (project / ".claude/bqrs.md").read_text()
    assert "<<<<<<<" not in text
    assert text.endswith("A later template change.\n")


def test_r4_negative_control_an_exclude_without_a_default_conflicts(tmp_path):
    tpl = template_before_the_question(tmp_path)
    config = tpl / "copier.yml"
    config.write_text(config.read_text().replace("(use_bqrs_plans | default(true))", "use_bqrs_plans"))
    tag_v011(tpl, also_change_bqrs=True)
    project = _generated_repo(tpl, tmp_path / "proj")
    _update(project, "v0.1.1")
    assert "<<<<<<<" in (project / ".claude/bqrs.md").read_text()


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
