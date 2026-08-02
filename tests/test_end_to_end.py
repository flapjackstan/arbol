"""End to end: a directory path in, a temp JSON out, a drawn tree at the end."""

import shutil
import tempfile
from pathlib import Path
from textwrap import dedent

import arbol


def build_project(root: Path) -> Path:
    """Create a small known directory tree and return its root."""
    project = root / "project"
    (project / "src" / "core").mkdir(parents=True)
    (project / "docs").mkdir(parents=True)

    (project / "README.md").write_text("# Project\n", encoding="utf-8")
    (project / "src" / "main.py").write_text("print('hi')\n", encoding="utf-8")
    engine = project / "src" / "core" / "engine.py"
    engine.write_text("def run(): ...\n", encoding="utf-8")
    (project / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")

    return project


def test_directory_path_to_temp_json_to_drawn_tree(tmp_path):
    project = build_project(tmp_path)

    # The model walks the directory and writes it out as JSON.
    builder = arbol.JsonBuilder()
    json_path = builder.write_directory(project)

    try:
        # 1. A temp JSON file exists, outside the directory that was walked.
        assert json_path.is_file()
        assert json_path.name == "project.json"
        assert Path(tempfile.gettempdir()) in json_path.parents
        assert project not in json_path.parents

        # 2. It describes the directory that was walked.
        data = arbol.JsonBuilder.load(json_path)
        assert data == {
            "ROOT": "project",
            "docs": ["guide.md"],
            "src": [{"core": ["engine.py"]}, "main.py"],
            "README.md": [],
        }

        # 3. The view draws that JSON as the directory's tree.
        expected_tree = """
        project
        ├── docs
        │   └── guide.md
        ├── src
        │   ├── core
        │   │   └── engine.py
        │   └── main.py
        └── README.md
        """
        view = arbol.ArbolTerminalView()
        assert view.render(data) == dedent(expected_tree).strip()
    finally:
        shutil.rmtree(json_path.parent, ignore_errors=True)
