# Ignore patterns

`-I` takes the same wildcard patterns as `tree -I`, matched against each
entry's **name** — never its path, so `-I 'src/*.pyc'` matches nothing, exactly
as in `tree`.

| Operator | Matches |
| --- | --- |
| `*` | Zero or more characters |
| `?` | Any single character |
| `[abc]`, `[a-z]` | One character from the set |
| `[^abc]` | One character not in the set |
| <code>&#124;</code> | Either alternate |
| trailing `/` | Restricts the pattern to directories |

## The trailing slash

This is the one worth internalising: it is the difference between hiding a
folder and hiding everything that shares its naming convention.

```bash
arbol . -I '__*__/' -I '*.pyc'
```

That drops every `__pycache__` folder and every stray `.pyc`, while keeping
`__init__.py` — the slash confined the first pattern to directories, and the
second names files. Ignoring a directory ignores everything beneath it.

Without the slash, a pattern matches both kinds of entry:

| Pattern | Effect |
| --- | --- |
| `.*` | Drops dot **entries** — `.git/` **and** `.gitignore` |
| `.*/` | Drops dot **folders** only — `.gitignore` survives |

## Repeating and combining

`-I` is repeatable, and `|` does the same job inside a single pattern. These
are equivalent:

```bash
arbol . -I '.*/' -I '__*__/' -I node_modules
```

```bash
arbol . -I '.*/|__*__/|node_modules'
```

## Details that surprise people

Each of these is `tree`'s behavior, verified against GNU `tree` v2.2.1 rather
than assumed:

- **Names, not paths.** `-I 'src/__pycache__'` matches nothing at all. There is
  no way to scope a pattern to one subtree.
- **Case-sensitive.** `-I 'upper'` leaves `UPPER/` alone. `tree` needs
  `--ignore-case` to change that; arbol has no such flag yet.
- **Negation uses a caret.** `[^abc]`, in `tree`'s spelling, not the `[!abc]`
  that Python's `fnmatch` uses. Arbol accepts the `tree` form.

## No `-a` equivalent

Arbol shows every entry by default, so its baseline is `tree -a`. There is no
flag to hide hidden entries, because `-I '.*'` already says it — and `-I '.*/'`
says the narrower version.
