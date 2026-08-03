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

### As a uv tool

To get an `arbol` command on your PATH without putting it in any project's
environment:

```bash
uv tool install arbol-tree
```

```bash
arbol . -I '__*__/' -I '.*/'
```

Upgrade or remove it later with `uv tool upgrade arbol-tree` and
`uv tool uninstall arbol-tree`.

### Without installing anything

`uvx` fetches, runs, and discards in one step — handy for a one-off, or for
trying it before committing to an install:

```bash
uvx --from arbol-tree arbol .
```

!!! warning "The `--from` is required"

    A bare `uvx arbol` resolves the **unrelated** `arbol` package on PyPI and
    fails with `Package 'arbol' does not provide any executables`. `uvx`
    assumes the package name matches the command name; here it does not, which
    is the whole reason `--from` exists.

Pin a version the same way:

```bash
uvx --from arbol-tree==0.1.0 arbol .
```

## Where to go next

- [Command line](cli.md) — every option, and how directory and JSON input differ
- [Ignore patterns](patterns.md) — the `-I` glob syntax, which mirrors `tree`
- [Python API](api.md) — using `JsonBuilder` and `ArbolTerminalView` directly
