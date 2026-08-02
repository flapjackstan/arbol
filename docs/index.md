# Arbol

Draw tree structures in the terminal, in the style of the Linux `tree` command.

Arbol has three input sources, all drawn by the same renderer:

1. A Python dictionary passed in directly
2. A JSON file read from disk — filesystem-shaped or not
3. A filesystem directory walked recursively

```console
$ arbol tests/data/sample_tree -I 'datasets|assets|suite|scripts' -L 3
tests/data/sample_tree
├── docs
│   ├── images
│   │   ├── diagram.svg
│   │   └── logo.png
│   ├── api.md
│   ├── changelog.md
│   └── guide.md
├── src
│   ├── core
│   │   ├── utils
│   │   ├── engine.py
│   │   └── parser.py
│   ├── plugins
│   │   ├── export.py
│   │   └── importer.py
│   └── __init__.py
├── vendor
│   ├── .hidden
│   │   ├── .DS_Store
│   │   ├── .swp
│   │   ├── build.log
│   │   ├── cache.tmp
│   │   ├── notes.txt.bak
│   │   ├── session.lock
│   │   └── Thumbs.db
│   ├── bundle.min.css
│   └── legacy.js
├── .env.example
├── config.yaml
└── README.md
```

Hidden entries show by default — `.hidden/` and `.env.example` are there without
asking. Directories sort before files, then case-insensitively.

## Install

The distribution is named **`arbol-tree`**, since `arbol` on PyPI is an
unrelated package. The import name and the command are both `arbol`.

```bash
pip install arbol-tree
```

!!! note "Not published yet"

    Until the first release, install from a local path instead:

    ```bash
    uvx --from /path/to/arbol arbol .
    ```

## Where to go next

- [Command line](cli.md) — every option, and how directory and JSON input differ
- [Ignore patterns](patterns.md) — the `-I` glob syntax, which mirrors `tree`
- [Python API](api.md) — using `JsonBuilder` and `ArbolTerminalView` directly
