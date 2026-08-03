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


def test_all_shows_hidden_directories(tmp_path, monkeypatch):
    monkeypatch.chdir(build_project(tmp_path))

    result = runner.invoke(app, [".", "-a"])

    assert result.exit_code == 0
    assert result.stdout.strip() == dedent(EXPECTED_ALL).strip()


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
        [sys.executable, "-m", "arbol", str(project), "-I", ".*/"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert "src" in result.stdout
    # The glob survived the module entry point intact.
    assert ".secret" not in result.stdout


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
