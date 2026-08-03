"""What arbol hides by default, and how ``-a`` reveals it.

The default matches ``tree``: anything whose name starts with a dot is skipped
unless ``-a`` is given. Arbol adds one rule ``tree`` does not have — dunder
*folders* like ``__pycache__`` are skipped too, since they are build residue
rather than content. Dunder *files* such as ``__init__.py`` are source and stay.
"""

from pathlib import Path

import arbol


def build_project(root: Path) -> Path:
    """Every category the default rule has to sort out."""
    project = root / "proj"
    (project / ".git").mkdir(parents=True)
    (project / "__pycache__").mkdir(parents=True)
    (project / "src" / "__pycache__").mkdir(parents=True)
    (project / "src" / ".cache").mkdir(parents=True)

    (project / ".git" / "config").write_text("x\n", encoding="utf-8")
    (project / ".gitignore").write_text("x\n", encoding="utf-8")
    (project / "README.md").write_text("x\n", encoding="utf-8")
    (project / "__pycache__" / "top.pyc").write_text("x\n", encoding="utf-8")
    (project / "src" / "__init__.py").write_text("\n", encoding="utf-8")
    (project / "src" / "main.py").write_text("x = 1\n", encoding="utf-8")
    (project / "src" / ".env").write_text("K=1\n", encoding="utf-8")

    return project


def test_dot_folders_are_hidden_by_default(tmp_path):
    data = arbol.walk_directory(build_project(tmp_path))

    assert ".git" not in data
    assert "config" not in str(data)
    assert not any(isinstance(entry, dict) and ".cache" in entry for entry in data["src"])


def test_dot_files_are_hidden_by_default(tmp_path):
    """Full ``tree`` parity: the rule is about a leading dot, not about type."""
    data = arbol.walk_directory(build_project(tmp_path))

    assert ".gitignore" not in data
    assert ".env" not in data["src"]


def test_dunder_folders_are_hidden_by_default(tmp_path):
    data = arbol.walk_directory(build_project(tmp_path))

    assert "__pycache__" not in data
    assert "top.pyc" not in str(data)
    assert not any(
        isinstance(entry, dict) and "__pycache__" in entry for entry in data["src"]
    )


def test_dunder_files_are_not_hidden(tmp_path):
    """``__init__.py`` is source, not residue. The rule is folders only."""
    data = arbol.walk_directory(build_project(tmp_path))

    assert "__init__.py" in data["src"]


def test_ordinary_entries_are_untouched(tmp_path):
    data = arbol.walk_directory(build_project(tmp_path))

    assert "README.md" in data
    assert "src" in data
    assert "main.py" in data["src"]


def test_show_all_reveals_everything(tmp_path):
    data = arbol.walk_directory(build_project(tmp_path), show_all=True)

    assert ".git" in data
    assert ".gitignore" in data
    assert "__pycache__" in data
    assert ".env" in data["src"]
    assert any(
        isinstance(entry, dict) and "__pycache__" in entry for entry in data["src"]
    )


def test_ignore_patterns_still_apply_on_top_of_show_all(tmp_path):
    """``-a`` reveals the hidden ones; ``-I`` can still remove any of them."""
    data = arbol.walk_directory(
        build_project(tmp_path), show_all=True, ignore_patterns=[".git"]
    )

    assert ".git" not in data
    assert ".gitignore" in data


def test_a_bare_dunder_folder_is_not_hidden(tmp_path):
    """A dunder name needs something between the wrappers; ``__`` is not one."""
    (tmp_path / "__").mkdir()
    (tmp_path / "__pycache__").mkdir()

    data = arbol.walk_directory(tmp_path)

    assert "__" in data
    assert "__pycache__" not in data
