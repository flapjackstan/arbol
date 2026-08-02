# Command line

```
arbol [OPTIONS] [PATH]
```

`PATH` is a directory to walk or a JSON file to read, and defaults to the
current directory. Arbol works out which it is; there is no mode flag.

| Option | Description |
| --- | --- |
| `-L`, `--level` | Maximum display depth, counting levels below the root |
| `-I`, `--ignore` | Wildcard pattern to skip, at any depth. Repeatable |
| `-o`, `--output` | Save the intermediate JSON here instead of a temporary file |
| `-V`, `--version` | Show the version and exit |

Walking a directory includes **everything** by default — hidden entries and all
depths. That differs from `tree`, which hides dotfiles unless given `-a`. In a
repository, expect `.git` to show up.

```bash
arbol . -I '__*__/' -I '.*/'
```

See [Ignore patterns](patterns.md) for the full `-I` syntax.

## Depth

`-L` counts levels below the root, so `-L 1` is the root's own entries. A
directory cut off at the limit simply stops, with no marker distinguishing it
from a file — the same thing `tree -L` does. `-L 0` is an error, again as in
`tree`.

## Drawing a JSON file

A JSON document needs no filesystem structure. Any nesting of objects, arrays
and strings draws:

```json
{
  "ROOT": "Acme Corp",
  "Engineering": {"Backend": ["api", "workers"], "Frontend": ["web", "mobile"]},
  "Operations": {"Support": "tier-1"}
}
```

```
Acme Corp
├── Engineering
│   ├── Backend
│   │   ├── api
│   │   └── workers
│   └── Frontend
│       ├── web
│       └── mobile
└── Operations
    └── Support
        └── tier-1
```

The `ROOT` key names the root node and is not drawn as a branch. Everything
else follows three rules: an object contributes one branch per key, an array
contributes one child per item, and anything else becomes a leaf.

Saving the JSON from a directory walk and drawing it back round-trips:

```bash
arbol . -o tree.json && arbol tree.json
```

!!! warning "Walk options do not apply to JSON input"

    `-L`, `-I` and `-o` describe a walk, and reading a JSON file involves no
    walk. Passing them with a JSON file is an error rather than a silent
    no-op, which would be a trap.

For JSON input the root is labelled by the document's own `ROOT`, not by the
file path.
