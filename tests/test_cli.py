import json
import subprocess
import sys
from pathlib import Path
from textwrap import dedent

from typer.testing import CliRunner

import arbol
from arbol.cli import app

runner = CliRunner()


def build_project(root: Path) -> Path:
    """A small tree with a hidden directory, to exercise the default rule."""
    project = root / "proj"
    (project / "src").mkdir(parents=True)
    (project / ".secret").mkdir(parents=True)

    (project / "README.md").write_text("# readme\n", encoding="utf-8")
    (project / "src" / "main.py").write_text("x = 1\n", encoding="utf-8")
    (project / ".secret" / "key.txt").write_text("shh\n", encoding="utf-8")

    return project


EXPECTED = """
.
├── src
│   └── main.py
└── README.md
"""

EXPECTED_ALL = """
.
├── .secret
│   └── key.txt
├── src
│   └── main.py
└── README.md
"""


def test_dot_renders_the_current_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(build_project(tmp_path))

    result = runner.invoke(app, ["."])

    assert result.exit_code == 0
    assert result.stdout.strip() == dedent(EXPECTED).strip()


def test_path_defaults_to_the_current_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(build_project(tmp_path))

    result = runner.invoke(app, [])

    assert result.exit_code == 0
    assert result.stdout.strip() == dedent(EXPECTED).strip()


def test_hidden_directories_are_skipped_by_default(tmp_path, monkeypatch):
    monkeypatch.chdir(build_project(tmp_path))

    result = runner.invoke(app, ["."])

    assert ".secret" not in result.stdout
    assert "key.txt" not in result.stdout


def test_all_shows_hidden_directories(tmp_path, monkeypatch):
    monkeypatch.chdir(build_project(tmp_path))

    result = runner.invoke(app, [".", "-a"])

    assert result.exit_code == 0
    assert result.stdout.strip() == dedent(EXPECTED_ALL).strip()


def test_all_has_a_long_form(tmp_path, monkeypatch):
    monkeypatch.chdir(build_project(tmp_path))

    result = runner.invoke(app, [".", "--all"])

    assert result.exit_code == 0
    assert ".secret" in result.stdout


def test_accepts_an_explicit_directory_path(tmp_path):
    project = build_project(tmp_path)

    result = runner.invoke(app, [str(project)])

    assert result.exit_code == 0
    # The root is labelled with the path as given, as `tree` does.
    assert result.stdout.splitlines()[0] == str(project)


def test_level_limits_depth(tmp_path, monkeypatch):
    monkeypatch.chdir(build_project(tmp_path))

    result = runner.invoke(app, [".", "-L", "1"])

    assert result.exit_code == 0
    assert "src" in result.stdout
    assert "main.py" not in result.stdout


def test_ignore_skips_named_folders(tmp_path, monkeypatch):
    monkeypatch.chdir(build_project(tmp_path))

    result = runner.invoke(app, [".", "-I", ".secret"])

    assert result.exit_code == 0
    assert ".secret" not in result.stdout
    assert "src" in result.stdout


def build_python_project(root: Path) -> Path:
    """The project plus the compiled artefacts a -I glob is meant to hide."""
    project = build_project(root)
    (project / "__pycache__").mkdir()
    (project / "src" / "__pycache__").mkdir()

    (project / "__pycache__" / "top.pyc").write_text("x\n", encoding="utf-8")
    (project / "src" / "__pycache__" / "main.pyc").write_text("x\n", encoding="utf-8")
    (project / "src" / "__init__.py").write_text("\n", encoding="utf-8")
    (project / "src" / "stale.pyc").write_text("x\n", encoding="utf-8")

    return project


def test_ignore_takes_a_glob(tmp_path, monkeypatch):
    monkeypatch.chdir(build_python_project(tmp_path))

    result = runner.invoke(app, [".", "-I", "*.pyc"])

    assert result.exit_code == 0
    assert "stale.pyc" not in result.stdout
    assert "main.py" in result.stdout


def test_ignore_is_repeatable_with_globs(tmp_path, monkeypatch):
    """The command from the request: two patterns, one folder-only."""
    monkeypatch.chdir(build_python_project(tmp_path))

    result = runner.invoke(app, [".", "-I", "__*__/", "-I", "*.pyc"])

    assert result.exit_code == 0
    # Both dunder directories go, and every .pyc with them.
    assert "__pycache__" not in result.stdout
    assert "top.pyc" not in result.stdout
    assert "stale.pyc" not in result.stdout
    # The trailing / spared the dunder file.
    assert "__init__.py" in result.stdout
    assert "main.py" in result.stdout


def test_the_default_needs_no_pattern_to_hide_noise(tmp_path, monkeypatch):
    """The point of the default: the common case takes no -I at all.

    This is what makes arbol usable on Windows, where the installed .exe
    mangles any argument containing a wildcard.
    """
    monkeypatch.chdir(build_python_project(tmp_path))

    result = runner.invoke(app, ["."])

    assert result.exit_code == 0
    assert ".secret" not in result.stdout
    assert "__pycache__" not in result.stdout
    assert "stale.pyc" in result.stdout
    assert "__init__.py" in result.stdout
    assert "main.py" in result.stdout


def test_python_m_arbol_runs(tmp_path):
    """``python -m arbol`` has to work, not just the console script.

    On Windows the installed ``arbol.exe`` expands wildcards in arguments
    before Python sees them, so ``-I '.*/'`` arrives as a list of matched
    directories and the command fails. Running the module through the
    interpreter bypasses that, and is the only invocation there that can take
    a glob.
    """
    project = build_project(tmp_path)

    result = subprocess.run(
        [sys.executable, "-m", "arbol", str(project), "-L", "1"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert "src" in result.stdout


def test_python_m_arbol_accepts_a_glob(tmp_path):
    """The pattern has to survive the module entry point intact."""
    project = build_project(tmp_path)

    result = subprocess.run(
        [sys.executable, "-m", "arbol", str(project), "-I", ".*/"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert ".secret" not in result.stdout
    assert "src" in result.stdout


def test_help_documents_the_default_and_the_escape_hatch():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "Hidden entries are skipped by default" in result.stdout
    assert "arbol . -a" in result.stdout


def test_the_example_from_the_help_actually_works(tmp_path, monkeypatch):
    """A documented command that errors is worse than no example at all."""
    monkeypatch.chdir(build_python_project(tmp_path))

    plain = runner.invoke(app, ["."])
    revealed = runner.invoke(app, [".", "-a"])
    with_pattern = runner.invoke(app, [".", "-I", "*.pyc"])

    assert plain.exit_code == 0
    assert revealed.exit_code == 0
    assert with_pattern.exit_code == 0
    assert "__pycache__" not in plain.stdout
    assert "__pycache__" in revealed.stdout
    assert "stale.pyc" not in with_pattern.stdout


def test_the_removed_dot_and_dunder_flags_are_gone(tmp_path, monkeypatch):
    """Superseded by -I '.*/' and -I '__*__/'; they must not linger."""
    monkeypatch.chdir(build_python_project(tmp_path))

    for flag in ("--ignore-dot-folders", "--ignore-dunder-folders"):
        result = runner.invoke(app, [".", flag])

        assert result.exit_code != 0, f"{flag} should no longer be accepted"


def test_output_saves_the_json_with_a_real_root_name(tmp_path, monkeypatch):
    project = build_project(tmp_path)
    monkeypatch.chdir(project)
    destination = tmp_path / "saved.json"

    result = runner.invoke(app, [".", "-o", str(destination)])

    assert result.exit_code == 0
    assert destination.is_file()
    # Displayed as ".", but the saved JSON names the real directory.
    assert json.loads(destination.read_text(encoding="utf-8"))["ROOT"] == "proj"


def test_missing_directory_exits_with_an_error(tmp_path):
    result = runner.invoke(app, [str(tmp_path / "nope")])

    assert result.exit_code != 0


def test_version_option_reports_the_version():
    result = runner.invoke(app, ["--version"])

    assert result.exit_code == 0
    assert arbol.__version__ in result.stdout


LHJ_JSON = Path(__file__).parent / "data" / "lhj_ddp.json"

EXPECTED_LHJ = """
LHJ_DDP
├── OB Record Type
│   ├── SYSTEM
│   │   └── OB_ALL
│   └── UDF
│       └── OB_[DISEASE]
└── DI Record Type
    ├── SYSTEM
    │   ├── SYSTEM_TAB_EXPORT
    │   ├── LAB_TAB_EXPORT
    │   ├── DRUG_SUSCEPTIBILITY_EXTRACT
    │   └── CONTACTS_ALL
    └── UDF
        ├── [DISEASE]
        ├── [DISEASE]_CONTACTS
        └── CUDF_[DISEASE]
"""


def test_renders_a_json_file_with_no_directory_structure():
    """The data is a logical tree, not a filesystem: dicts, strings and lists."""
    result = runner.invoke(app, [str(LHJ_JSON)])

    assert result.exit_code == 0
    assert result.stdout.strip() == dedent(EXPECTED_LHJ).strip()


def test_json_input_is_labelled_by_its_root_key_not_the_file_path():
    result = runner.invoke(app, [str(LHJ_JSON)])

    assert result.stdout.splitlines()[0] == "LHJ_DDP"


def test_json_written_by_arbol_itself_renders_back(tmp_path):
    project = build_project(tmp_path)
    saved = tmp_path / "saved.json"
    # -a so the round trip carries a hidden entry, which is the interesting case.
    runner.invoke(app, [str(project), "-a", "-o", str(saved)])

    result = runner.invoke(app, [str(saved)])

    assert result.exit_code == 0
    # Labelled by ROOT this time, since the JSON names its own root.
    assert result.stdout.splitlines()[0] == "proj"
    assert "key.txt" in result.stdout


def test_malformed_json_exits_with_an_error(tmp_path):
    broken = tmp_path / "broken.json"
    broken.write_text("{not valid json", encoding="utf-8")

    result = runner.invoke(app, [str(broken)])

    assert result.exit_code != 0


def test_json_array_exits_with_an_error(tmp_path):
    array = tmp_path / "array.json"
    array.write_text('["a", "b"]', encoding="utf-8")

    result = runner.invoke(app, [str(array)])

    assert result.exit_code != 0


def test_directory_only_options_are_rejected_for_json_input():
    """Every walk option is rejected for JSON input; a JSON file is never walked."""
    for option in (["-L", "1"], ["-I", "SYSTEM"], ["-o", "out.json"]):
        result = runner.invoke(app, [str(LHJ_JSON), *option])

        assert result.exit_code != 0, f"{option} should be rejected"
