"""The semantics of ``-I`` / ``ignore_patterns``, modelled on GNU ``tree``.

Verified against ``tree`` v2.2.1: a pattern is a wildcard glob matched against
an entry's own name — never its path — and a trailing ``/`` restricts the match
to directories. Patterns are repeatable, and ``|`` separates alternates within
one pattern.
"""

from pathlib import Path

import arbol


def build_project(root: Path) -> Path:
    """A tree with dot names, dunder names and compiled files, at two depths."""
    project = root / "proj"
    (project / ".git").mkdir(parents=True)
    (project / "__pycache__").mkdir(parents=True)
    (project / "src" / "__pycache__").mkdir(parents=True)
    (project / "node_modules").mkdir(parents=True)

    (project / ".git" / "config").write_text("x\n", encoding="utf-8")
    (project / ".gitignore").write_text("x\n", encoding="utf-8")
    (project / "README.md").write_text("x\n", encoding="utf-8")
    (project / "__pycache__" / "top.pyc").write_text("x\n", encoding="utf-8")
    (project / "src" / "__init__.py").write_text("\n", encoding="utf-8")
    (project / "src" / "main.py").write_text("x = 1\n", encoding="utf-8")
    (project / "src" / "main.pyc").write_text("x\n", encoding="utf-8")
    (project / "src" / "__pycache__" / "main.pyc").write_text("x\n", encoding="utf-8")

    return project


def walk(project: Path, *patterns: str) -> dict:
    """Walk with ``show_all``, so only ``-I`` decides what is missing.

    Dot and dunder entries are hidden by default now, which would mask what
    these tests are actually checking — a pattern would appear to work even if
    ``_matches`` did nothing. ``tests/test_hidden.py`` covers the default rule.
    """
    return arbol.walk_directory(project, ignore_patterns=list(patterns), show_all=True)


def test_a_glob_matches_files_at_any_depth(tmp_path):
    """The headline change: patterns are no longer folder-only."""
    data = walk(build_project(tmp_path), "*.pyc")

    assert "main.pyc" not in data["src"]
    assert "main.py" in data["src"]
    # The directory itself is untouched, only its matching contents go.
    assert {"__pycache__": []} in data["src"]


def test_trailing_slash_restricts_a_pattern_to_directories(tmp_path):
    data = walk(build_project(tmp_path), "__*__/")

    # The dunder directory is gone at both depths.
    assert "__pycache__" not in data
    assert not any(
        isinstance(entry, dict) and "__pycache__" in entry for entry in data["src"]
    )
    # The dunder file is not a directory, so it stays.
    assert "__init__.py" in data["src"]


def test_without_a_trailing_slash_a_pattern_matches_both(tmp_path):
    data = walk(build_project(tmp_path), ".*")

    assert ".git" not in data
    assert ".gitignore" not in data
    assert "README.md" in data


def test_a_trailing_slash_spares_the_matching_file(tmp_path):
    """``.*/`` is the dot-folder rule the removed flag used to provide."""
    data = walk(build_project(tmp_path), ".*/")

    assert ".git" not in data
    assert ".gitignore" in data


def test_patterns_are_repeatable(tmp_path):
    data = walk(build_project(tmp_path), "__*__/", "*.pyc")

    assert "__pycache__" not in data
    assert "main.pyc" not in data["src"]
    assert "main.py" in data["src"]


def test_alternates_are_separated_by_a_pipe(tmp_path):
    """One pattern with ``|`` does the same as two separate ones."""
    project = build_project(tmp_path)

    combined = walk(project, "__*__/|*.pyc")

    assert combined == walk(project, "__*__/", "*.pyc")


def test_an_exact_name_still_matches(tmp_path):
    """A pattern with no wildcards is just a name, as it was before globs."""
    data = walk(build_project(tmp_path), "node_modules")

    assert "node_modules" not in data
    assert "src" in data


def test_ignoring_a_directory_takes_its_contents_with_it(tmp_path):
    data = walk(build_project(tmp_path), ".git")

    assert ".git" not in data
    assert "config" not in str(data)


def test_a_question_mark_matches_one_character(tmp_path):
    project = build_project(tmp_path)
    (project / "a.txt").write_text("x\n", encoding="utf-8")
    (project / "ab.txt").write_text("x\n", encoding="utf-8")

    data = walk(project, "?.txt")

    assert "a.txt" not in data
    assert "ab.txt" in data


def test_a_character_class_matches_one_of_its_members(tmp_path):
    project = build_project(tmp_path)
    (project / "a.log").write_text("x\n", encoding="utf-8")
    (project / "c.log").write_text("x\n", encoding="utf-8")

    data = walk(project, "[ab].log")

    assert "a.log" not in data
    assert "c.log" in data


def test_a_negated_character_class_uses_a_caret(tmp_path):
    """``tree`` spells negation ``[^...]``; Python's fnmatch spells it ``[!...]``."""
    project = build_project(tmp_path)
    (project / "a.log").write_text("x\n", encoding="utf-8")
    (project / "c.log").write_text("x\n", encoding="utf-8")

    data = walk(project, "[^ab].log")

    assert "c.log" not in data
    assert "a.log" in data


def test_matching_is_case_sensitive(tmp_path):
    """``tree`` needs --ignore-case to match across case, so plain -I does not."""
    project = build_project(tmp_path)
    (project / "UPPER").mkdir()

    data = walk(project, "upper")

    assert "UPPER" in data


def test_a_pattern_matches_a_name_not_a_path(tmp_path):
    """Verified against `tree -I 'src/__pycache__'`, which also matches nothing."""
    data = walk(build_project(tmp_path), "src/__pycache__")

    assert any(
        isinstance(entry, dict) and "__pycache__" in entry for entry in data["src"]
    )


def test_no_patterns_removes_nothing(tmp_path):
    """With no pattern, ``-I`` takes nothing out of its own accord."""
    data = walk(build_project(tmp_path))

    assert ".git" in data
    assert "__pycache__" in data
    assert ".gitignore" in data
