import json
import shutil
import tempfile
from pathlib import Path

import arbol

SAMPLE_DIR = Path(__file__).parent / "data" / "sample_tree"


def test_write_directory_json_writes_valid_json_to_a_temp_file():
    json_path = arbol.write_directory_json(SAMPLE_DIR)

    try:
        assert json_path.is_file()
        assert json_path.suffix == ".json"

        # Written somewhere temporary, not into the directory being walked.
        assert Path(tempfile.gettempdir()) in json_path.parents
        assert SAMPLE_DIR not in json_path.parents

        # Valid JSON, and readable by the existing loader.
        data = json.loads(json_path.read_text(encoding="utf-8"))
        assert isinstance(data, dict)
        assert data["ROOT"] == "sample_tree"
        assert arbol.load_json(json_path) == data

        # Contents reflect the walked tree.
        text = json_path.read_text(encoding="utf-8")
        assert "legacy.js" in text
        assert "2024.csv" in text
    finally:
        shutil.rmtree(json_path.parent, ignore_errors=True)


def test_write_directory_json_stops_at_level_one():
    """``level`` counts levels below the root, so 1 is the root's own entries.

    A directory cut off at the limit is written as an empty list, which the
    view draws as a leaf — the same shape a file gets.
    """
    json_path = arbol.write_directory_json(SAMPLE_DIR, level=1)

    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
        assert data["ROOT"] == "sample_tree"

        # Every top-level entry is present.
        assert "docs" in data
        assert "vendor" in data
        assert "README.md" in data

        # Truncated directories and files are indistinguishable at the cut.
        assert data["docs"] == []
        assert data["README.md"] == []

        # Nothing from level 2 or deeper was written.
        text = json_path.read_text(encoding="utf-8")
        assert "guide.md" not in text
        assert "images" not in text
        assert "legacy.js" not in text
    finally:
        shutil.rmtree(json_path.parent, ignore_errors=True)


def test_write_directory_json_stops_at_level_two():
    json_path = arbol.write_directory_json(SAMPLE_DIR, level=2)

    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))

        # Level 2 files are listed by name.
        assert "guide.md" in data["docs"]
        assert "legacy.js" in data["vendor"]

        # A level 2 directory is present but its contents are cut.
        assert {"images": []} in data["docs"]

        # Nothing from level 3 or deeper was written.
        text = json_path.read_text(encoding="utf-8")
        assert "logo.png" not in text
        assert "Thumbs.db" not in text
    finally:
        shutil.rmtree(json_path.parent, ignore_errors=True)


def test_write_directory_json_saves_to_an_explicit_path(tmp_path):
    destination = tmp_path / "out" / "sample.json"

    result = arbol.write_directory_json(SAMPLE_DIR, output_path=destination)

    assert result == destination
    assert destination.is_file()
    assert json.loads(destination.read_text(encoding="utf-8"))["ROOT"] == "sample_tree"


def test_write_directory_json_rejects_a_level_below_one():
    """`tree -L 0` errors with "Invalid level, must be greater than 0"."""
    import pytest

    with pytest.raises(ValueError, match="greater than 0"):
        arbol.write_directory_json(SAMPLE_DIR, level=0)


def test_write_directory_json_applies_patterns_on_the_write_path():
    """The glob has to survive the walk-to-JSON step, not just ``walk_directory``.

    ``show_all`` so the pattern is the only thing removing anything; ``.*/`` is
    folder-only, so the ``.env.example`` dotfile stays behind.
    """
    json_path = arbol.write_directory_json(
        SAMPLE_DIR, ignore_patterns=[".*/"], show_all=True
    )

    try:
        text = json_path.read_text(encoding="utf-8")

        assert ".hidden" not in text
        assert "Thumbs.db" not in text
        assert ".env.example" in text
        assert "legacy.js" in text
    finally:
        shutil.rmtree(json_path.parent, ignore_errors=True)


def test_walk_directory_hides_dot_entries_by_default():
    data = arbol.walk_directory(SAMPLE_DIR)

    assert not any(
        isinstance(entry, dict) and ".hidden" in entry for entry in data["vendor"]
    )
    assert ".env.example" not in data
    assert "legacy.js" in data["vendor"]


def test_show_all_restores_them():
    data = arbol.walk_directory(SAMPLE_DIR, show_all=True)

    assert any(isinstance(entry, dict) and ".hidden" in entry for entry in data["vendor"])
    assert ".env.example" in data


def test_write_directory_json_omits_ignored_folders():
    json_path = arbol.write_directory_json(
        SAMPLE_DIR, ignore_patterns=[".hidden", "datasets"]
    )

    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
        assert isinstance(data, dict)
        assert data["ROOT"] == "sample_tree"

        text = json_path.read_text(encoding="utf-8")

        # Ignored folders are gone, and so is everything beneath them.
        assert ".hidden" not in text
        assert "Thumbs.db" not in text
        assert "session.lock" not in text
        assert "datasets" not in text
        assert "2024.csv" not in text

        # Siblings of the ignored folders survive.
        assert "vendor" in text
        assert "legacy.js" in text
        assert "bundle.min.css" in text
        assert "guide.md" in text
    finally:
        shutil.rmtree(json_path.parent, ignore_errors=True)
