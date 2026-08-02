from rich.tree import Tree

from arbol import ArbolTerminalView


def test_build_returns_a_rich_tree():
    assert isinstance(ArbolTerminalView().build({"ROOT": "r"}), Tree)


def test_render_returns_a_string_without_trailing_newline():
    output = ArbolTerminalView().render({"ROOT": "r", "a": ["x"]})

    assert output.splitlines()[0] == "r"
    assert not output.endswith("\n")


def test_label_overrides_the_root_key():
    assert ArbolTerminalView().render({"ROOT": "r"}, label="custom") == "custom"


def test_view_draws_exactly_what_it_is_given():
    """The view never filters, hides, truncates, or reorders."""
    data = {
        "ROOT": "r",
        "zebra": ["visible.txt"],
        ".hidden": [".DS_Store", {"deep": [{"deeper": ["buried.txt"]}]}],
        "apple": ["late.txt"],
    }

    output = ArbolTerminalView().render(data)

    # Nothing hidden is dropped.
    assert ".hidden" in output
    assert ".DS_Store" in output

    # No depth limit is applied.
    assert "buried.txt" in output

    # Insertion order is preserved, not sorted.
    assert output.index("zebra") < output.index("apple")


def test_rejects_a_non_dict_top_level():
    import pytest

    with pytest.raises(TypeError, match="expected a dict"):
        ArbolTerminalView().build(["not", "a", "dict"])
