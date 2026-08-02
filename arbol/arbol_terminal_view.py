"""Draw tree structures in the terminal.

This module draws and nothing else. It never filters, hides, truncates, or
reorders — whatever it is handed is what it renders. Deciding *what* belongs in
a tree is the data producer's job; see :mod:`arbol.json_builder`.
"""

from __future__ import annotations

import io
from typing import Any

from rich.console import Console
from rich.tree import Tree

ROOT_KEY = "ROOT"
"""Key whose value labels the root node instead of becoming a branch."""

RENDER_WIDTH = 200
"""Console width used by :meth:`ArbolTerminalView.render`, wide enough to avoid
wrapping."""


class ArbolTerminalView:
    """Renders the dict shape as a tree.

    Built on :class:`rich.tree.Tree`, whose default guide glyphs (``├── ``,
    ``└── ``, ``│   ``) already match the target output, so there is no
    hand-rolled connector logic here.

    The mapping from data to tree is:

    - **dict** — one branch per key, recursing into each value
    - **list/tuple** — one child per item, flattened into the parent rather
      than adding a level for the sequence itself
    - **anything else** — a single leaf via ``str(value)``
    """

    def __init__(self, width: int = RENDER_WIDTH, root_key: str = ROOT_KEY) -> None:
        self.width = width
        self.root_key = root_key

    def build(self, data: dict[str, Any], label: str | None = None) -> Tree:
        """Build a :class:`rich.tree.Tree` from ``data``.

        The value of ``root_key``, when present, labels the root node and is not
        rendered as a branch. ``label`` overrides it.
        """
        if not isinstance(data, dict):
            raise TypeError(
                f"expected a dict at the top level, got {type(data).__name__}"
            )

        root_label = (
            label if label is not None else str(data.get(self.root_key, self.root_key))
        )
        tree = Tree(root_label)
        self._attach(tree, {k: v for k, v in data.items() if k != self.root_key})
        return tree

    def render(self, data: dict[str, Any], label: str | None = None) -> str:
        """Return the rendered tree as a string, without a trailing newline.

        Uses a fixed-width, non-terminal console and strips trailing whitespace
        from each line, so the result is deterministic and comparable against a
        literal.
        """
        console = Console(file=io.StringIO(), width=self.width, force_terminal=False)
        console.print(self.build(data, label))
        output = console.file.getvalue()  # type: ignore[union-attr]
        return "\n".join(line.rstrip() for line in output.splitlines())

    def print_tree(
        self,
        data: dict[str, Any],
        label: str | None = None,
        console: Console | None = None,
    ) -> None:
        """Print the tree to the terminal."""
        (console or Console()).print(self.build(data, label))

    def _attach(self, node: Tree, value: Any) -> None:
        """Attach ``value`` beneath ``node``."""
        if isinstance(value, dict):
            for key, child in value.items():
                self._attach(node.add(str(key)), child)
        elif isinstance(value, (list, tuple)):
            for item in value:
                self._attach(node, item)
        else:
            node.add(str(value))


# Convenience facade over a default view. ArbolTerminalView holds the logic;
# these exist so simple calls stay one-liners.


def build_tree(data: dict[str, Any], label: str | None = None) -> Tree:
    """Build a tree using a default :class:`ArbolTerminalView`."""
    return ArbolTerminalView().build(data, label)


def render(data: dict[str, Any], label: str | None = None) -> str:
    """Render a tree to a string using a default :class:`ArbolTerminalView`."""
    return ArbolTerminalView().render(data, label)


def print_tree(
    data: dict[str, Any],
    label: str | None = None,
    console: Console | None = None,
) -> None:
    """Print a tree using a default :class:`ArbolTerminalView`."""
    ArbolTerminalView().print_tree(data, label, console)
