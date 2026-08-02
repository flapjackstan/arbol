import json
import os
import shutil
import tempfile
from pathlib import Path

import pytest

from arbol import JsonBuilder

SAMPLE_DIR = Path(__file__).parent / "data" / "sample_tree"


def test_from_directory_returns_the_dict_shape():
    data = JsonBuilder().from_directory(SAMPLE_DIR)

    assert data["ROOT"] == "sample_tree"
    assert isinstance(data["docs"], list)
    # A top-level file is a key with no children; a nested file is a string.
    assert data["README.md"] == []
    assert "guide.md" in data["docs"]


def test_ignore_patterns_are_configured_on_the_instance():
    builder = JsonBuilder(ignore_patterns=[".hidden", "datasets"])

    text = json.dumps(builder.from_directory(SAMPLE_DIR))

    assert ".hidden" not in text
    assert "Thumbs.db" not in text
    assert "datasets" not in text
    assert "legacy.js" in text


def test_write_directory_writes_valid_json_to_a_temp_file():
    json_path = JsonBuilder().write_directory(SAMPLE_DIR)

    try:
        assert json_path.is_file()
        assert Path(tempfile.gettempdir()) in json_path.parents
        assert json.loads(json_path.read_text(encoding="utf-8"))["ROOT"] == "sample_tree"
    finally:
        shutil.rmtree(json_path.parent, ignore_errors=True)


def test_write_directory_defaults_to_a_generated_temp_folder():
    """Without output_path the file lands in a fresh arbol- prefixed temp dir."""
    json_path = JsonBuilder().write_directory(SAMPLE_DIR)

    try:
        assert json_path.parent.name.startswith("arbol-")
        assert json_path.name == "sample_tree.json"
    finally:
        shutil.rmtree(json_path.parent, ignore_errors=True)


def test_write_directory_saves_to_an_explicit_path(tmp_path):
    destination = tmp_path / "saved.json"

    result = JsonBuilder().write_directory(SAMPLE_DIR, output_path=destination)

    assert result == destination
    assert destination.is_file()
    # No temp folder was involved.
    assert not result.parent.name.startswith("arbol-")
    assert json.loads(destination.read_text(encoding="utf-8"))["ROOT"] == "sample_tree"


def test_write_saves_data_to_an_explicit_path(tmp_path):
    destination = tmp_path / "custom.json"

    result = JsonBuilder().write({"ROOT": "r", "a": []}, output_path=destination)

    assert result == destination
    assert json.loads(destination.read_text(encoding="utf-8")) == {"ROOT": "r", "a": []}


def test_write_creates_missing_parent_directories(tmp_path):
    destination = tmp_path / "nested" / "deeper" / "tree.json"

    JsonBuilder().write({"ROOT": "r"}, output_path=destination)

    assert destination.is_file()


def test_write_overwrites_an_existing_file(tmp_path):
    destination = tmp_path / "existing.json"
    destination.write_text("stale contents", encoding="utf-8")

    JsonBuilder().write({"ROOT": "fresh"}, output_path=destination)

    assert json.loads(destination.read_text(encoding="utf-8")) == {"ROOT": "fresh"}


def test_load_reads_a_json_object_back():
    json_path = JsonBuilder().write_directory(SAMPLE_DIR)

    try:
        assert JsonBuilder.load(json_path) == JsonBuilder().from_directory(SAMPLE_DIR)
    finally:
        shutil.rmtree(json_path.parent, ignore_errors=True)


def test_load_rejects_a_non_object_document(tmp_path):
    not_an_object = tmp_path / "list.json"
    not_an_object.write_text('["a"]', encoding="utf-8")

    with pytest.raises(TypeError, match="expected a JSON object"):
        JsonBuilder.load(not_an_object)


def test_from_directory_names_the_root_when_given_a_dot(tmp_path, monkeypatch):
    """``Path(".").name`` is empty, so the real directory name has to be resolved."""
    monkeypatch.chdir(tmp_path)

    data = JsonBuilder().from_directory(".")

    assert data["ROOT"] == tmp_path.name


def test_symlinked_directories_are_not_followed(tmp_path):
    """`tree` does not follow symlinked directories, and a loop must not explode."""
    (tmp_path / "real").mkdir()
    (tmp_path / "real" / "f.txt").write_text("x", encoding="utf-8")
    (tmp_path / "loop").symlink_to(tmp_path)

    data = JsonBuilder().from_directory(tmp_path)

    assert data["loop"] == []
    assert data["real"] == ["f.txt"]


def test_nested_symlinked_directory_is_a_leaf(tmp_path):
    (tmp_path / "inner").mkdir()
    (tmp_path / "inner" / "link").symlink_to(tmp_path)

    data = JsonBuilder().from_directory(tmp_path)

    assert data["inner"] == ["link"]


@pytest.mark.skipif(os.geteuid() == 0, reason="root bypasses permission checks")
def test_unreadable_directory_is_reported_as_empty(tmp_path):
    locked = tmp_path / "locked"
    locked.mkdir()
    (locked / "secret.txt").write_text("x", encoding="utf-8")
    locked.chmod(0o000)

    try:
        data = JsonBuilder().from_directory(tmp_path)
        assert data["locked"] == []
    finally:
        locked.chmod(0o755)


def test_from_directory_rejects_a_path_that_is_not_a_directory():
    with pytest.raises(NotADirectoryError):
        JsonBuilder().from_directory(SAMPLE_DIR / "README.md")
