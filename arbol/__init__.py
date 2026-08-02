"""Arbol draws tree structures in the terminal.

Two responsibilities, deliberately kept apart:

- :class:`~arbol.arbol_terminal_view.ArbolTerminalView` draws exactly the data
  it is given.
- :class:`~arbol.json_builder.JsonBuilder` decides what that data contains —
  walking directories, skipping folders, and writing JSON.
"""

from importlib.metadata import PackageNotFoundError, version

from arbol.arbol_terminal_view import (
    RENDER_WIDTH,
    ROOT_KEY,
    ArbolTerminalView,
    build_tree,
    print_tree,
    render,
)
from arbol.json_builder import (
    JsonBuilder,
    load_json,
    walk_directory,
    write_directory_json,
)

try:
    # The distribution is "arbol-tree"; only the import name is "arbol".
    __version__ = version("arbol-tree")
except PackageNotFoundError:  # pragma: no cover - running from a source tree
    __version__ = "0.0.0.dev0"

__all__ = [
    "RENDER_WIDTH",
    "ROOT_KEY",
    "ArbolTerminalView",
    "JsonBuilder",
    "__version__",
    "build_tree",
    "load_json",
    "print_tree",
    "render",
    "walk_directory",
    "write_directory_json",
]
