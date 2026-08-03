"""Build the tree data the view draws.

Everything about *what* appears in a tree is decided here — walking a
directory, skipping entries, and serializing the result to JSON. The view
in :mod:`arbol.arbol_terminal_view` draws whatever this module produces, without
second-guessing it.
"""

from __future__ import annotations

import fnmatch
import json
import tempfile
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

from arbol.arbol_terminal_view import ROOT_KEY


def _matches(name: str, is_dir: bool, pattern: str) -> bool:
    """Whether ``name`` matches a ``tree``-style ``-I`` pattern.

    The pattern is matched against the entry's own name, never its path, which
    is what ``tree`` does — ``tree -I 'src/__pycache__'`` matches nothing.

    Two spellings differ from :mod:`fnmatch` and are translated here:

    - a trailing ``/`` restricts an alternate to directories
    - ``tree`` negates a character class with ``[^...]``, fnmatch with ``[!...]``

    ``|`` separates alternates, so one pattern can do the work of several.
    """
    for alternate in pattern.split("|"):
        directories_only = alternate.endswith("/")
        if directories_only:
            alternate = alternate[:-1]
            if not is_dir:
                continue
        if not alternate:
            continue
        # fnmatchcase, not fnmatch: the latter folds case on platforms whose
        # filesystem does, which would make matching depend on the OS.
        if fnmatch.fnmatchcase(name, alternate.replace("[^", "[!")):
            return True
    return False


class JsonBuilder:
    """Builds tree data from a directory and writes it out as JSON.

    Filtering rules are configured once on the instance and apply to every
    walk. ``ignore_patterns`` holds ``tree``-style ``-I`` globs, matched against
    each entry's name at any depth; ignoring a directory ignores everything
    beneath it too. See :func:`_matches` for the pattern syntax.

    Hidden entries are skipped by default, as in ``tree``: any name starting
    with a dot, file or directory alike. Arbol adds one rule ``tree`` does not
    have — dunder *folders* like ``__pycache__`` are skipped too, being build
    residue rather than content. Dunder *files* such as ``__init__.py`` are
    source and are kept. ``show_all`` mirrors ``tree -a`` and reveals all of it.

    ``level`` is the maximum display depth, mirroring ``tree -L``. It counts
    levels below the root, so ``level=1`` is the root's own entries. ``None``
    descends without limit. As in ``tree``, a directory cut off at the limit
    simply stops — it is written as an empty list, the same shape a file gets,
    with no marker distinguishing the two.
    """

    def __init__(
        self,
        ignore_patterns: Iterable[str] | None = None,
        indent: int = 2,
        level: int | None = None,
        root_key: str = ROOT_KEY,
        show_all: bool = False,
    ) -> None:
        if level is not None and level < 1:
            raise ValueError(f"invalid level, must be greater than 0: {level}")

        self.ignore_patterns = tuple(ignore_patterns or ())
        self.indent = indent
        self.level = level
        self.root_key = root_key
        self.show_all = show_all

    def from_directory(self, directory: str | Path) -> dict[str, Any]:
        """Walk ``directory`` into the dict shape the view understands.

        Entries sort directories before files, then case-insensitively by name.
        """
        root = Path(directory)
        if not root.is_dir():
            raise NotADirectoryError(f"not a directory: {root}")

        # Path(".").name is empty, so fall back to the resolved directory name.
        data: dict[str, Any] = {self.root_key: root.name or root.resolve().name}
        for entry in self._entries(root):
            # At the top level every entry is a key; a file has no children, and
            # an empty list renders it as a leaf. The root's entries are level 1,
            # so anything inside them sits at level 2.
            data[entry.name] = self._walk(entry, 2) if self._is_walkable(entry) else []
        return data

    def write(
        self,
        data: dict[str, Any],
        name: str = "tree",
        output_path: str | Path | None = None,
    ) -> Path:
        """Write ``data`` as JSON and return the path written to.

        By default the file goes into a fresh temporary folder, which is
        deliberately left in place so the JSON can be inspected or re-read;
        deleting it is the caller's responsibility.

        Pass ``output_path`` to save to a chosen file instead. Missing parent
        directories are created, an existing file is overwritten, and ``name``
        is ignored since the path already names the file.
        """
        if output_path is not None:
            json_path = Path(output_path)
            json_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            json_path = Path(tempfile.mkdtemp(prefix="arbol-")) / f"{name}.json"

        json_path.write_text(
            json.dumps(data, indent=self.indent) + "\n", encoding="utf-8"
        )
        return json_path

    def write_directory(
        self,
        directory: str | Path,
        output_path: str | Path | None = None,
    ) -> Path:
        """Walk ``directory`` and write the result as JSON.

        Goes to a temporary file unless ``output_path`` names one.
        """
        root = Path(directory)
        return self.write(
            self.from_directory(root),
            name=root.name or root.resolve().name or "tree",
            output_path=output_path,
        )

    @staticmethod
    def load(path: str | Path) -> dict[str, Any]:
        """Read tree data back from a JSON file.

        The document must be a JSON object. Key order is preserved, so the
        rendered tree follows the order the keys are written in the file.
        """
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise TypeError(
                f"expected a JSON object at the top level, got {type(data).__name__}"
            )
        return data

    def _walk(self, directory: Path, depth: int) -> list[Any]:
        """Return the entries of ``directory``: files as strings, subdirs as dicts.

        ``depth`` is the level the returned entries sit at. Past ``level`` the
        walk stops and the directory is reported as having no entries.
        """
        if self.level is not None and depth > self.level:
            return []

        contents: list[Any] = []
        for entry in self._entries(directory):
            if self._is_walkable(entry):
                contents.append({entry.name: self._walk(entry, depth + 1)})
            else:
                contents.append(entry.name)
        return contents

    def _is_ignored(self, path: Path) -> bool:
        """Whether ``path`` is skipped, by the default rule or by a pattern."""
        is_dir = path.is_dir()

        if not self.show_all and self._is_hidden(path.name, is_dir):
            return True

        return any(
            _matches(path.name, is_dir, pattern) for pattern in self.ignore_patterns
        )

    @staticmethod
    def _is_hidden(name: str, is_dir: bool) -> bool:
        """Whether ``name`` is hidden under the default rule.

        A leading dot hides anything, file or directory, which is what ``tree``
        does without ``-a``. Being wrapped in double underscores hides only
        directories — ``__pycache__`` is residue, ``__init__.py`` is source. A
        bare ``__`` has nothing between the wrappers and is not a dunder name.
        """
        if name.startswith("."):
            return True
        return is_dir and name.startswith("__") and name.endswith("__") and len(name) > 4

    def _entries(self, directory: Path) -> Iterator[Path]:
        """Yield the entries of ``directory`` in render order, minus ignored folders.

        A directory that cannot be listed — no read permission, or it vanished
        mid-walk — yields nothing rather than raising, so one unreadable corner
        does not abort the whole tree.
        """
        try:
            children = list(directory.iterdir())
        except OSError:
            return

        kept = [path for path in children if not self._is_ignored(path)]
        yield from sorted(kept, key=lambda path: (path.is_file(), path.name.lower()))

    @staticmethod
    def _is_walkable(path: Path) -> bool:
        """Whether to descend into ``path``.

        Symlinked directories are listed but never followed, as ``tree`` does
        without ``-l``. Following them turns a symlink loop into a tree that
        repeats until the OS refuses to resolve any further.
        """
        return path.is_dir() and not path.is_symlink()


# Convenience facade over a default builder. JsonBuilder holds the logic; these
# exist so simple calls stay one-liners.


def load_json(path: str | Path) -> dict[str, Any]:
    """Read tree data from a JSON file."""
    return JsonBuilder.load(path)


def walk_directory(
    directory: str | Path,
    ignore_patterns: Iterable[str] | None = None,
    level: int | None = None,
    show_all: bool = False,
) -> dict[str, Any]:
    """Walk a directory into the dict shape."""
    return JsonBuilder(
        ignore_patterns=ignore_patterns,
        level=level,
        show_all=show_all,
    ).from_directory(directory)


def write_directory_json(
    directory: str | Path,
    ignore_patterns: Iterable[str] | None = None,
    indent: int = 2,
    level: int | None = None,
    output_path: str | Path | None = None,
    show_all: bool = False,
) -> Path:
    """Walk a directory and write it as JSON, to a temp file unless told otherwise."""
    builder = JsonBuilder(
        ignore_patterns=ignore_patterns,
        indent=indent,
        level=level,
        show_all=show_all,
    )
    return builder.write_directory(directory, output_path=output_path)
