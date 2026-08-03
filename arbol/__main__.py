"""Entry point for ``python -m arbol``.

The console script is the usual way in, but it is not always usable. On Windows
the installed ``arbol.exe`` expands wildcards in its arguments before Python
runs, so ``-I '.*/'`` reaches the CLI already turned into a list of matching
directory names and the command fails. ``python -m arbol`` goes straight to the
interpreter, which does no such expansion, and is the reliable way to pass a
glob there.
"""

from arbol.cli import app

if __name__ == "__main__":
    app()
